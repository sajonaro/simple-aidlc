"""GitHub: Issues + one GitHub Project (v2) whose single-select field 'Stage' is the board."""

from __future__ import annotations

import re

from .. import core
from ..core import LABELS, STAGES, AidlcError, Item, PullRequest, normalize_stage
from . import Provider

STAGE_FIELD = "Stage"


def _names(values) -> list[str]:
    out = []
    for v in values or []:
        out.append(v.get("name") or v.get("login") if isinstance(v, dict) else str(v))
    return [x for x in out if x]


def _field(item: dict, name: str):
    """gh flattens custom project fields to lower-case keys; match defensively."""
    wanted = name.lower().replace(" ", "")
    for key, value in item.items():
        if key.lower().replace(" ", "") == wanted:
            return value
    return None


class GitHub(Provider):
    name = "github"
    cli = "gh"
    login_hint = ".aidlc/bin/aidlc exec gh auth login, then .aidlc/bin/aidlc exec gh auth refresh -s project"

    def __init__(self, cfg: dict):
        super().__init__(cfg)
        self.repo = cfg["repo"]
        self.owner = cfg.get("owner") or self.repo.split("/")[0]
        self.project = str(cfg.get("project", ""))
        self._meta = None
        self._items = None

    def gh(self, *args: str) -> str:
        return core.run(["gh", *args])

    def gh_json(self, *args: str):
        return core.run_json(["gh", *args])

    # identity ------------------------------------------------------------- #
    def me(self) -> str:
        return self.gh("api", "user", "--jq", ".login").strip()

    def closes_ref(self, number: int) -> str:
        return f"Closes #{number}"

    def check(self) -> None:
        self.check_login()
        self._board_meta()

    def check_login(self) -> None:
        self.gh("auth", "status")

    # board ---------------------------------------------------------------- #
    def _board_meta(self):
        if self._meta is None:
            if not self.project:
                raise AidlcError("no project number in .aidlc/config.json. Run `aidlc setup`.")
            proj = self.gh_json("project", "view", self.project, "--owner", self.owner, "--format", "json")
            fields = self.gh_json("project", "field-list", self.project, "--owner", self.owner,
                                  "--format", "json", "--limit", "100")
            stage = next((f for f in fields.get("fields", []) if f.get("name") == STAGE_FIELD), None)
            if not stage:
                raise AidlcError(f"project {self.project} has no '{STAGE_FIELD}' field. Run `aidlc setup`.")
            self._meta = (proj["id"], stage["id"], {o["name"]: o["id"] for o in stage.get("options", [])})
        return self._meta

    def _board_items(self) -> list[dict]:
        if self._items is None:
            data = self.gh_json("project", "item-list", self.project, "--owner", self.owner,
                                "--format", "json", "--limit", "1000")
            self._items = []
            for it in data.get("items", []):
                content = it.get("content") or {}
                if content.get("type") not in (None, "Issue"):
                    continue
                if content.get("repository") and content["repository"] != self.repo:
                    continue
                self._items.append(it)
        return self._items

    def _item_id(self, number: int) -> str:
        for it in self._board_items():
            if (it.get("content") or {}).get("number") == number:
                return it["id"]
        url = f"https://github.com/{self.repo}/issues/{number}"
        added = self.gh_json("project", "item-add", self.project, "--owner", self.owner,
                             "--url", url, "--format", "json")
        self._items = None
        return added["id"]

    def _stage_of(self, number: int):
        for it in self._board_items():
            if (it.get("content") or {}).get("number") == number:
                return _field(it, STAGE_FIELD) or "Inbox"   # auto-added, not yet triaged
        return None

    # backlog -------------------------------------------------------------- #
    def get(self, number: int, comments: bool = False) -> Item:
        fields = "number,title,body,state,labels,assignees,url" + (",comments" if comments else "")
        d = self.gh_json("issue", "view", str(number), "--repo", self.repo, "--json", fields)
        return Item(
            number=d["number"], title=d["title"], body=d.get("body") or "",
            state="open" if d.get("state") == "OPEN" else "closed",
            labels=set(_names(d.get("labels"))), assignees=_names(d.get("assignees")),
            stage=self._stage_of(number), url=d.get("url", ""),
            comments=[{"author": (c.get("author") or {}).get("login", ""), "body": c.get("body", ""),
                       "created": c.get("createdAt", "")} for c in d.get("comments", [])],
        )

    def list(self, include_closed: bool = False) -> list[Item]:
        items = []
        for it in self._board_items():
            c = it.get("content") or {}
            stage = _field(it, STAGE_FIELD) or "Inbox"
            if not include_closed and stage == "Done":
                continue
            items.append(Item(number=c.get("number"), title=c.get("title") or it.get("title", ""),
                              labels=set(_names(it.get("labels"))), assignees=_names(it.get("assignees")),
                              stage=stage, url=c.get("url", "")))
        return items

    def untracked(self) -> list[Item]:
        on_board = {(it.get("content") or {}).get("number") for it in self._board_items()}
        rows = self.gh_json("issue", "list", "--repo", self.repo, "--state", "open", "--limit", "1000",
                            "--json", "number,title,labels,assignees,url") or []
        return [Item(number=d["number"], title=d["title"], labels=set(_names(d.get("labels"))),
                     assignees=_names(d.get("assignees")), url=d.get("url", ""))
                for d in rows if d["number"] not in on_board]

    def _ensure_labels(self, labels) -> None:
        for lbl in labels:
            if lbl not in LABELS:
                self.gh("label", "create", lbl, "--color", "bfd4f2", "--force", "--repo", self.repo)

    def create(self, type_: str, title: str, body: str, labels: list[str]) -> Item:
        labels = [f"type:{type_}", *labels]
        self._ensure_labels(labels)
        url = self.gh("issue", "create", "--repo", self.repo, "--title", title, "--body", body,
                      "--label", ",".join(labels)).strip().splitlines()[-1]
        m = re.search(r"/issues/(\d+)", url)
        if not m:
            raise AidlcError(f"could not read the new issue number from: {url}")
        return Item(number=int(m.group(1)), title=title, body=body, labels=set(labels), url=url)

    def update(self, number, *, title=None, body=None, add_labels=(), remove_labels=(),
               assign_me=False, close=False) -> None:
        args = ["issue", "edit", str(number), "--repo", self.repo]
        if title:
            args += ["--title", title]
        if body is not None:
            args += ["--body", body]
        if add_labels:
            self._ensure_labels(add_labels)
            args += ["--add-label", ",".join(add_labels)]
        if remove_labels:
            args += ["--remove-label", ",".join(remove_labels)]
        if assign_me:
            args += ["--add-assignee", "@me"]
        if len(args) > 5:
            self.gh(*args)
        if close:
            self.gh("issue", "close", str(number), "--repo", self.repo)

    def comment(self, number: int, body: str) -> None:
        self.gh("issue", "comment", str(number), "--repo", self.repo, "--body", body)

    def set_stage(self, number: int, stage: str) -> None:
        stage = normalize_stage(stage)
        project_id, field_id, options = self._board_meta()
        if stage not in options:
            raise AidlcError(f"'{stage}' is not an option of the {STAGE_FIELD} field. Run `aidlc setup`.")
        self.gh("project", "item-edit", "--id", self._item_id(number), "--project-id", project_id,
                "--field-id", field_id, "--single-select-option-id", options[stage])

    # pull requests -------------------------------------------------------- #
    def pr_create(self, number, title, body, branch, base) -> PullRequest:
        args = ["pr", "create", "--repo", self.repo, "--title", title, "--body", body, "--head", branch]
        if base:
            args += ["--base", base]
        url = self.gh(*args).strip().splitlines()[-1]
        m = re.search(r"/pull/(\d+)", url)
        return PullRequest(id=int(m.group(1)) if m else 0, title=title, url=url, state="open")

    def pr_find(self, number: int) -> list[PullRequest]:
        rows = self.gh_json("pr", "list", "--repo", self.repo, "--state", "all", "--search",
                            f"{number} in:body", "--json", "number,title,url,state,body")
        pat = re.compile(rf"#{number}\b")
        return [PullRequest(id=r["number"], title=r["title"], url=r["url"], state=r["state"].lower())
                for r in rows or [] if pat.search(r.get("body") or "")]

    def pr_view(self, pr_id: int, comments: bool = False) -> PullRequest:
        fields = "number,title,url,state,body,headRefName,baseRefName" + (",comments" if comments else "")
        d = self.gh_json("pr", "view", str(pr_id), "--repo", self.repo, "--json", fields)
        return PullRequest(id=d["number"], title=d["title"], url=d["url"], state=d["state"].lower(),
                           body=d.get("body") or "", source_branch=d["headRefName"],
                           target_branch=d["baseRefName"],
                           comments=[{"author": (c.get("author") or {}).get("login", ""),
                                      "body": c.get("body", "")} for c in d.get("comments", [])])

    def pr_comment(self, pr_id: int, body: str) -> None:
        self.gh("pr", "comment", str(pr_id), "--repo", self.repo, "--body", body)

    # setup ---------------------------------------------------------------- #
    def setup(self, args) -> list[str]:
        for name, (color, desc) in LABELS.items():
            self.gh("label", "create", name, "--color", color, "--description", desc,
                    "--force", "--repo", self.repo)
        print(f"labels: {len(LABELS)} ensured on {self.repo}")
        if not self.project:
            # Each developer runs setup (the config isn't committed): reuse the team's project.
            title = getattr(args, "title", None) or f"{self.repo.split('/')[1]} delivery"
            listed = self.gh_json("project", "list", "--owner", self.owner, "--format", "json", "--limit", "200")
            same = [p for p in listed.get("projects", []) if p.get("title") == title]
            if same:
                self.project = str(same[0]["number"])
                print(f"project: found #{self.project} '{title}'")
            else:
                created = self.gh_json("project", "create", "--owner", self.owner, "--title", title,
                                       "--format", "json")
                self.project = str(created["number"])
                print(f"project: created #{self.project} '{title}'")
            try:
                self.gh("project", "link", self.project, "--owner", self.owner, "--repo", self.repo)
            except AidlcError as exc:
                print(f"project: could not link it to {self.repo} ({exc}); link it in project settings")
        fields = self.gh_json("project", "field-list", self.project, "--owner", self.owner,
                              "--format", "json", "--limit", "100")
        if not any(f.get("name") == STAGE_FIELD for f in fields.get("fields", [])):
            self.gh("project", "field-create", self.project, "--owner", self.owner, "--name", STAGE_FIELD,
                    "--data-type", "SINGLE_SELECT", "--single-select-options", ",".join(STAGES))
            print(f"field: created '{STAGE_FIELD}'")
        self.cfg.update({"owner": self.owner, "project": int(self.project)})
        return [
            f"In the project, add a Board view and set 'Column by' to '{STAGE_FIELD}'.",
            "In the project's Workflows, enable 'Auto-add to project' for this repo "
            "(so the PO's Request issues land on the board).",
        ]
