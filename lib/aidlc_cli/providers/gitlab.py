"""GitLab: Issues + an issue Board whose lists are scoped labels `stage::<Stage>`.

Done and closed go together. `aidlc move <n> Done` closes the issue; a move to any
other stage reopens it. An issue closed some other way (GitLab's auto-close on merge,
the board's Closed list) is Done whatever its label says, and aidlc fixes the stale
label the next time it reads the issue. So GitLab's "Auto-close referenced issues"
setting can be on or off.

A stage move adds the new `stage::` label and removes the others in one request.
Paid plans would drop the old one anyway (scoped labels); GitLab Free does not,
so aidlc does it itself and works the same on every plan. Uses `glab api` only.
"""

from __future__ import annotations

import json
import re
from urllib.parse import quote

from .. import core
from ..core import LABELS, STAGES, AidlcError, Item, PullRequest, normalize_stage
from . import Provider

STAGE_PREFIX = "stage::"
STAGE_COLORS = {"Inbox": "#9e9e9e", "Shaping": "#fbca04", "Todo": "#0e8a16",
                "In Progress": "#1d76db", "In Review": "#5319e7", "Done": "#333333"}


def _split_labels(labels) -> tuple[set[str], str | None]:
    plain, stage = set(), None
    for lbl in labels or []:
        name = lbl.get("name") if isinstance(lbl, dict) else str(lbl)
        if name.startswith(STAGE_PREFIX):
            stage = name[len(STAGE_PREFIX):]
        else:
            plain.add(name)
    return plain, stage


REQUEST_FORM = ".gitlab/issue_templates/Request.md"     # installed by --templates
ERROR_KEYS = {"message", "error", "error_description"}


def _checked(endpoint: str, reply):
    """Raise on a GitLab error body. Some glab versions exit 0 on 4xx (e.g. 401 when not logged in)."""
    if isinstance(reply, dict) and reply and set(reply) <= ERROR_KEYS:
        detail = reply.get("message") or reply.get("error_description") or reply.get("error")
        raise AidlcError(f"GitLab {endpoint}: {detail}")
    return reply


class GitLab(Provider):
    name = "gitlab"
    cli = "glab"
    login_hint = ".aidlc/bin/aidlc exec glab auth login"

    def __init__(self, cfg: dict):
        super().__init__(cfg)
        self.repo = cfg["repo"]
        self.host = cfg.get("host", "gitlab.com")
        self.base = f"projects/{quote(self.repo, safe='')}"
        self._me = None

    def api(self, endpoint: str, method: str = "GET", **fields) -> object:
        cmd = ["glab", "api", endpoint, "--hostname", self.host, "-X", method]
        for key, value in fields.items():
            if value is None:
                continue
            cmd += ["-f", f"{key}={value}"]
        return _checked(endpoint, core.run_json(cmd))

    def _pages(self, endpoint: str, limit: int = 2000) -> list[dict]:
        rows, page = [], 1
        sep = "&" if "?" in endpoint else "?"
        while len(rows) < limit:
            batch = self.api(f"{endpoint}{sep}per_page=100&page={page}") or []
            if not isinstance(batch, list):
                raise AidlcError(f"GitLab {endpoint}: expected a list, got {json.dumps(batch)[:200]}")
            rows += batch
            if len(batch) < 100:
                break
            page += 1
        return rows

    # identity ------------------------------------------------------------- #
    def _user(self) -> dict:
        if self._me is None:
            self._me = self.api("user")
        return self._me

    def me(self) -> str:
        return self._user()["username"]

    def closes_ref(self, number: int) -> str:
        return f"Closes #{number}"

    def check(self) -> None:
        self.check_login()
        self.api(self.base)

    def check_login(self) -> None:
        self._user()

    # backlog -------------------------------------------------------------- #
    def _item(self, d: dict) -> Item:
        labels, stage = _split_labels(d.get("labels"))
        closed = d.get("state") != "opened"
        if closed and stage not in (None, "Done"):
            self.set_stage(d["iid"], "Done")     # closed by a merged MR: the label didn't follow
        if closed and stage is not None:
            stage = "Done"
        return Item(number=d["iid"], title=d["title"], body=d.get("description") or "",
                    state="closed" if closed else "open",
                    labels=labels, assignees=[a["username"] for a in d.get("assignees") or []],
                    stage=stage, url=d.get("web_url", ""))

    def get(self, number: int, comments: bool = False) -> Item:
        item = self._item(self.api(f"{self.base}/issues/{number}"))
        if comments:
            notes = self._pages(f"{self.base}/issues/{number}/notes?sort=asc")
            item.comments = [{"author": n["author"]["username"], "body": n["body"],
                              "created": n.get("created_at", "")} for n in notes if not n.get("system")]
        return item

    def list(self, include_closed: bool = False) -> list[Item]:
        state = "all" if include_closed else "opened"
        return [self._item(d) for d in self._pages(f"{self.base}/issues?state={state}")]

    def untracked(self) -> list[Item]:
        return [i for i in self.list() if i.stage is None]   # on the board = has a stage:: label

    def create(self, type_: str, title: str, body: str, labels: list[str]) -> Item:
        d = self.api(f"{self.base}/issues", "POST", title=title, description=body,
                     labels=",".join([f"type:{type_}", *labels]))
        return self._item(d)

    def update(self, number, *, title=None, body=None, add_labels=(), remove_labels=(),
               assign_me=False, close=False) -> None:
        fields = {"title": title, "description": body}
        if add_labels:
            fields["add_labels"] = ",".join(add_labels)
        if remove_labels:
            fields["remove_labels"] = ",".join(remove_labels)
        if close:
            fields["state_event"] = "close"
            others = [f"{STAGE_PREFIX}{s}" for s in STAGES if s != "Done"]
            fields["add_labels"] = ",".join([*add_labels, f"{STAGE_PREFIX}Done"])
            fields["remove_labels"] = ",".join([*remove_labels, *others])
        cmd_fields = {k: v for k, v in fields.items() if v is not None}
        if assign_me:
            current = self.api(f"{self.base}/issues/{number}")
            ids = {a["id"] for a in current.get("assignees") or []} | {self._user()["id"]}
            cmd_fields["assignee_ids"] = ",".join(str(i) for i in sorted(ids))
        if cmd_fields:
            self.api(f"{self.base}/issues/{number}", "PUT", **cmd_fields)

    def comment(self, number: int, body: str) -> None:
        self.api(f"{self.base}/issues/{number}/notes", "POST", body=body)

    def set_stage(self, number: int, stage: str) -> None:
        stage = normalize_stage(stage)
        others = [f"{STAGE_PREFIX}{s}" for s in STAGES if s != stage]
        self.api(f"{self.base}/issues/{number}", "PUT", add_labels=f"{STAGE_PREFIX}{stage}",
                 remove_labels=",".join(others),
                 state_event="close" if stage == "Done" else "reopen")   # a no-op when already so

    # merge requests ------------------------------------------------------- #
    def _mr(self, d: dict) -> PullRequest:
        return PullRequest(id=d["iid"], title=d["title"], url=d.get("web_url", ""),
                           state=d.get("state", ""), body=d.get("description") or "",
                           source_branch=d.get("source_branch", ""), target_branch=d.get("target_branch", ""))

    def pr_create(self, number, title, body, branch, base) -> PullRequest:
        if not base:
            base = self.api(self.base)["default_branch"]
        d = self.api(f"{self.base}/merge_requests", "POST", source_branch=branch, target_branch=base,
                     title=title, description=body, remove_source_branch="true")
        return self._mr(d)

    def pr_find(self, number: int) -> list[PullRequest]:
        rows = self.api(f"{self.base}/merge_requests?state=all&in=description&search={quote('#' + str(number))}")
        pat = re.compile(rf"#{number}\b")
        return [self._mr(d) for d in rows or [] if pat.search(d.get("description") or "")]

    def pr_view(self, pr_id: int, comments: bool = False) -> PullRequest:
        mr = self._mr(self.api(f"{self.base}/merge_requests/{pr_id}"))
        if comments:
            notes = self._pages(f"{self.base}/merge_requests/{pr_id}/notes?sort=asc")
            mr.comments = [{"author": n["author"]["username"], "body": n["body"]}
                           for n in notes if not n.get("system")]
        return mr

    def pr_comment(self, pr_id: int, body: str) -> None:
        self.api(f"{self.base}/merge_requests/{pr_id}/notes", "POST", body=body)

    # setup ---------------------------------------------------------------- #
    def _ensure_label(self, name: str, color: str, desc: str = "") -> None:
        try:
            self.api(f"{self.base}/labels", "POST", name=name, color=color, description=desc or None)
        except AidlcError as exc:
            if "already exists" not in str(exc).lower() and "409" not in str(exc):
                raise

    def setup(self, args) -> list[str]:
        for name, (color, desc) in LABELS.items():
            self._ensure_label(name, f"#{color}", desc)
        for stage in STAGES:
            self._ensure_label(f"{STAGE_PREFIX}{stage}", STAGE_COLORS[stage], f"aidlc stage: {stage}")
        print(f"labels: {len(LABELS) + len(STAGES)} ensured on {self.repo}")

        labels = {lbl["name"]: lbl["id"] for lbl in self._pages(f"{self.base}/labels")}
        boards = self.api(f"{self.base}/boards") or []
        board = next((b for b in boards if b.get("name") == "aidlc"), None)
        if board is None:
            try:
                board = self.api(f"{self.base}/boards", "POST", name="aidlc")
            except AidlcError:
                if not boards:
                    raise
                board = boards[0]            # GitLab Free allows only one board
        have = {(lst.get("label") or {}).get("name") for lst in board.get("lists", [])}
        for stage in STAGES[:-1]:            # Done = the board's built-in Closed list
            name = f"{STAGE_PREFIX}{stage}"
            if name not in have:
                self.api(f"{self.base}/boards/{board['id']}/lists", "POST", label_id=labels[name])
        print(f"board: '{board.get('name', 'default')}' has lists {' -> '.join(STAGES[:-1])} + Closed")
        self.cfg["board"] = board["id"]
        if (core.repo_root() / REQUEST_FORM).exists():
            inbox = "The Request form labels new issues `type:request` + `stage::Inbox`."
        else:
            inbox = ("No Request form in this repo: put new work in Inbox by adding the labels "
                     "`type:request` and `stage::Inbox` (or reinstall with --templates for the form).")
        return [inbox, "Optional: hide the board's 'Open' list so only staged issues show."]
