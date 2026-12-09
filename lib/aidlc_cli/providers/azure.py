"""Azure DevOps: Boards work items + Azure Repos pull requests, via `az` (azure-devops extension).

Mapping:
- type:*    -> work item type (configurable, default: Agile process names)
- labels    -> tags; every aidlc item also carries the tag `aidlc`
- stage     -> tag `stage:<Stage>` (the truth) + the work item State it maps to,
               so the stock board columns stay meaningful
- optional  -> if `kanban_column_field` is set in config, the Kanban column is
               set to the stage name too (for boards with one column per stage)
"""

from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path

from .. import core
from ..core import AidlcError, Item, PullRequest, html_to_text, md_to_html, normalize_stage
from . import Provider

MARKER_TAG = "aidlc"
STAGE_TAG = "stage:"

DEFAULT_TYPES = {"request": "Issue", "epic": "Epic", "story": "User Story", "task": "Task", "bug": "Bug"}
DEFAULT_STATES = {
    "default": {"Inbox": "New", "Shaping": "New", "Todo": "New",
                "In Progress": "Active", "In Review": "Resolved", "Done": "Closed"},
    "Task": {"In Review": "Active"},
    "Issue": {"In Review": "Active"},
}


def _tags(value: str | None) -> list[str]:
    return [t.strip() for t in (value or "").split(";") if t.strip()]


def _person(value) -> str:
    if isinstance(value, dict):
        return value.get("uniqueName") or value.get("displayName") or ""
    return value or ""


class AzureDevOps(Provider):
    name = "azure"
    cli = "az"
    login_hint = ".aidlc/bin/aidlc exec az login --use-device-code"

    def __init__(self, cfg: dict):
        super().__init__(cfg)
        self.org = cfg["org"]
        self.project = cfg["project"]
        self.repo = cfg.get("repo", "")
        self.types = {**DEFAULT_TYPES, **cfg.get("work_item_types", {})}
        self.states = cfg.get("states") or DEFAULT_STATES
        self.column_field = cfg.get("kanban_column_field")

    def az(self, *args: str, project: bool = True):
        cmd = ["az", *args, "--org", self.org, "--output", "json"]
        if project:
            cmd += ["--project", self.project]
        return core.run_json(cmd)

    # identity ------------------------------------------------------------- #
    def me(self) -> str:
        if self.cfg.get("user"):
            return self.cfg["user"]
        return core.run(["az", "account", "show", "--query", "user.name", "--output", "tsv"]).strip()

    def closes_ref(self, number: int) -> str:
        return f"Work item #{number}"

    def check(self) -> None:
        self.az("devops", "project", "show", "--project", self.project, project=False)

    # mapping -------------------------------------------------------------- #
    def _type_label(self, wit: str) -> str | None:
        for key, name in self.types.items():
            if name == wit:
                return f"type:{key}"
        return None

    def _state_for(self, wit: str, stage: str) -> str:
        return {**self.states.get("default", {}), **self.states.get(wit, {})}[stage]

    def _item(self, wi: dict) -> Item:
        f = wi.get("fields", {})
        tags = _tags(f.get("System.Tags"))
        stage = next((t[len(STAGE_TAG):] for t in tags if t.startswith(STAGE_TAG)), None)
        labels = {t for t in tags if not t.startswith(STAGE_TAG) and t != MARKER_TAG}
        type_label = self._type_label(f.get("System.WorkItemType", ""))
        if type_label:
            labels.add(type_label)
        state = f.get("System.State", "")
        return Item(number=wi["id"], title=f.get("System.Title", ""),
                    body=html_to_text(f.get("System.Description")),
                    state="closed" if state in ("Closed", "Done", "Removed") else "open",
                    labels=labels, assignees=[a for a in [_person(f.get("System.AssignedTo"))] if a],
                    stage=stage, url=f"{self.org}/{self.project}/_workitems/edit/{wi['id']}")

    def _show(self, number: int) -> dict:
        return self.az("boards", "work-item", "show", "--id", str(number), project=False)

    # backlog -------------------------------------------------------------- #
    def get(self, number: int, comments: bool = False) -> Item:
        item = self._item(self._show(number))
        if comments:
            data = self.az("devops", "invoke", "--area", "wit", "--resource", "comments",
                           "--route-parameters", f"project={self.project}", f"workItemId={number}",
                           "--api-version", "7.1-preview.4", project=False) or {}
            item.comments = [{"author": _person(c.get("createdBy")), "body": html_to_text(c.get("text")),
                              "created": c.get("createdDate", "")} for c in data.get("comments", [])]
        return item

    def list(self, include_closed: bool = False) -> list[Item]:
        where = f"[System.TeamProject] = @project AND [System.Tags] CONTAINS '{MARKER_TAG}'"
        where += " AND [System.State] <> 'Removed'"
        if not include_closed:
            where += f" AND NOT [System.Tags] CONTAINS '{STAGE_TAG}Done'"
        wiql = ("SELECT [System.Id], [System.Title], [System.State], [System.Tags], "
                "[System.AssignedTo], [System.WorkItemType] FROM workitems WHERE "
                f"{where} ORDER BY [System.ChangedDate] DESC")
        rows = self.az("boards", "query", "--wiql", wiql) or []
        return [self._item(r) for r in rows]

    def untracked(self) -> list[Item]:
        types = ", ".join(f"'{t}'" for t in sorted(set(self.types.values())))
        wiql = ("SELECT [System.Id], [System.Title], [System.State], [System.Tags], "
                "[System.AssignedTo], [System.WorkItemType] FROM workitems WHERE "
                "[System.TeamProject] = @project "
                f"AND [System.WorkItemType] IN ({types}) "
                "AND [System.State] NOT IN ('Closed', 'Done', 'Removed', 'Resolved') "
                f"AND NOT [System.Tags] CONTAINS '{MARKER_TAG}' ORDER BY [System.ChangedDate] DESC")
        return [self._item(r) for r in self.az("boards", "query", "--wiql", wiql) or []]

    def create(self, type_: str, title: str, body: str, labels: list[str]) -> Item:
        wit = self.types[type_]
        tags = "; ".join([MARKER_TAG, *labels])
        wi = self.az("boards", "work-item", "create", "--type", wit, "--title", title,
                     "--description", md_to_html(body), "--fields", f"System.Tags={tags}")
        return self._item(wi)

    def update(self, number, *, title=None, body=None, add_labels=(), remove_labels=(),
               assign_me=False, close=False) -> None:
        args = ["boards", "work-item", "update", "--id", str(number)]
        if title:
            args += ["--title", title]
        if body is not None:
            args += ["--description", md_to_html(body)]
        type_changes = [lbl for lbl in (*add_labels, *remove_labels) if lbl.startswith("type:")]
        if type_changes:
            raise AidlcError("on Azure DevOps the type is the work item type; change it in the UI")
        fields = []
        if add_labels or remove_labels:
            tags = _tags(self._show(number)["fields"].get("System.Tags"))
            tags = [t for t in tags if t not in remove_labels]
            tags += [t for t in add_labels if t not in tags]
            fields.append(f"System.Tags={'; '.join(tags)}")
        if fields:
            args += ["--fields", *fields]
        if assign_me:
            args += ["--assigned-to", self.me()]
        if close:
            wit = self._show(number)["fields"]["System.WorkItemType"]
            args += ["--state", self._state_for(wit, "Done")]
        if len(args) > 5:
            self.az(*args, project=False)

    def comment(self, number: int, body: str) -> None:
        self.az("boards", "work-item", "update", "--id", str(number),
                "--discussion", md_to_html(body), project=False)

    def set_stage(self, number: int, stage: str) -> None:
        stage = normalize_stage(stage)
        f = self._show(number)["fields"]
        tags = [t for t in _tags(f.get("System.Tags")) if not t.startswith(STAGE_TAG)]
        if MARKER_TAG not in tags:
            tags.insert(0, MARKER_TAG)
        tags.append(f"{STAGE_TAG}{stage}")
        fields = [f"System.Tags={'; '.join(tags)}"]
        if self.column_field:
            fields.append(f"{self.column_field}={stage}")
        args = ["boards", "work-item", "update", "--id", str(number), "--fields", *fields]
        wanted = self._state_for(f.get("System.WorkItemType", ""), stage)
        if f.get("System.State") != wanted:
            args += ["--state", wanted]
        self.az(*args, project=False)

    # pull requests -------------------------------------------------------- #
    def _pr(self, d: dict) -> PullRequest:
        pid = d["pullRequestId"]
        repo = (d.get("repository") or {}).get("name") or self.repo
        return PullRequest(id=pid, title=d.get("title", ""), state=d.get("status", ""),
                           body=d.get("description") or "",
                           url=f"{self.org}/{self.project}/_git/{repo}/pullrequest/{pid}",
                           source_branch=(d.get("sourceRefName") or "").removeprefix("refs/heads/"),
                           target_branch=(d.get("targetRefName") or "").removeprefix("refs/heads/"))

    def pr_create(self, number, title, body, branch, base) -> PullRequest:
        if len(body) > 4000:
            body = body[:3990] + "\n..."     # Azure Repos limit
        args = ["repos", "pr", "create", "--repository", self.repo, "--source-branch", branch,
                "--title", title, "--description", body, "--work-items", str(number)]
        if base:
            args += ["--target-branch", base]
        return self._pr(self.az(*args))

    def pr_find(self, number: int) -> list[PullRequest]:
        rows = self.az("repos", "pr", "list", "--repository", self.repo, "--status", "all", "--top", "200")
        pat = re.compile(rf"#{number}\b")
        return [self._pr(r) for r in rows or [] if pat.search(r.get("description") or "")]

    def pr_view(self, pr_id: int, comments: bool = False) -> PullRequest:
        pr = self._pr(self.az("repos", "pr", "show", "--id", str(pr_id), project=False))
        if comments:
            data = self.az("devops", "invoke", "--area", "git", "--resource", "pullRequestThreads",
                           "--route-parameters", f"project={self.project}", f"repositoryId={self.repo}",
                           f"pullRequestId={pr_id}", "--api-version", "7.1", project=False) or {}
            pr.comments = [{"author": _person(c.get("author")), "body": c.get("content", "")}
                           for t in data.get("value", []) for c in t.get("comments", [])
                           if c.get("commentType") == "text"]
        return pr

    def pr_comment(self, pr_id: int, body: str) -> None:
        payload = {"comments": [{"parentCommentId": 0, "content": body, "commentType": 1}], "status": 1}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "thread.json"
            path.write_text(json.dumps(payload))
            self.az("devops", "invoke", "--area", "git", "--resource", "pullRequestThreads",
                    "--route-parameters", f"project={self.project}", f"repositoryId={self.repo}",
                    f"pullRequestId={pr_id}", "--http-method", "POST", "--in-file", str(path),
                    "--api-version", "7.1", project=False)

    # setup ---------------------------------------------------------------- #
    def setup(self, args) -> list[str]:
        self.check()
        if getattr(args, "user", None):
            self.cfg["user"] = args.user
        self.cfg.setdefault("work_item_types", DEFAULT_TYPES)
        self.cfg.setdefault("states", DEFAULT_STATES)
        print(f"project: {self.org}/{self.project} reachable; repo '{self.repo}'")
        print("types: " + ", ".join(f"{k} -> {v}" for k, v in self.cfg["work_item_types"].items()))
        return [
            "If your process is not Agile (e.g. Scrum or Basic), edit work_item_types and states in "
            ".aidlc/config.json (Scrum: story -> 'Product Backlog Item', states New/Approved/Committed/Done).",
            "Board: add a query 'aidlc board' (Tags contains 'aidlc', grouped by Tags) or, for one column "
            "per stage, split the Kanban columns into Inbox/Shaping/Todo/In Progress/In Review/Done and set "
            "kanban_column_field in config (find it as WEF_..._Kanban.Column in `az boards work-item show --id <n>`).",
            "Tell the PO to create requests as work items of type "
            f"'{self.cfg['work_item_types']['request']}' with the tags 'aidlc; stage:Inbox'.",
        ]
