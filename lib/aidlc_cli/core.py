"""Shared model, helpers and shell access. No provider-specific code here."""

from __future__ import annotations

import html
import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

STAGES = ["Inbox", "Shaping", "Todo", "In Progress", "In Review", "Done"]
TYPES = ["request", "epic", "story", "task", "bug"]
CLAIMABLE_TYPES = {"story", "task", "bug"}
FLAGS = ("needs-po", "blocked", "ai-draft")

LABELS = {
    "type:request": ("0e8a16", "Raw input from the PO or a stakeholder"),
    "type:epic": ("5319e7", "A larger outcome, split into stories"),
    "type:story": ("1d76db", "A user-visible slice with acceptance criteria"),
    "type:task": ("c5def5", "Technical work inside a story, one PR"),
    "type:bug": ("d73a4a", "Something that does not work as agreed"),
    "needs-po": ("fbca04", "Waiting for a Product Owner answer"),
    "blocked": ("b60205", "Cannot move until something else happens"),
    "ai-draft": ("ededed", "Drafted by AI, not yet reviewed by a human"),
}

CONFIG_PATH = Path(".aidlc/config.json")
AGENTS_START = "<!-- aidlc:start -->"
AGENTS_END = "<!-- aidlc:end -->"


class AidlcError(Exception):
    """A user-facing error: printed without a traceback."""


@dataclass
class Item:
    """A backlog item, the same shape on every provider."""

    number: int
    title: str
    body: str = ""
    state: str = "open"                      # open | closed
    labels: set[str] = field(default_factory=set)
    assignees: list[str] = field(default_factory=list)
    stage: str | None = None
    url: str = ""
    comments: list[dict] = field(default_factory=list)

    @property
    def type(self) -> str | None:
        return next((lbl[5:] for lbl in sorted(self.labels) if lbl.startswith("type:")), None)

    @property
    def areas(self) -> set[str]:
        return {lbl for lbl in self.labels if lbl.startswith("area:")}

    def to_dict(self) -> dict:
        return {
            "number": self.number, "title": self.title, "type": self.type, "stage": self.stage,
            "state": self.state, "labels": sorted(self.labels), "assignees": self.assignees,
            "url": self.url, "body": self.body, "comments": self.comments,
        }


@dataclass
class PullRequest:
    id: int
    title: str
    url: str = ""
    state: str = ""
    body: str = ""
    source_branch: str = ""
    target_branch: str = ""
    comments: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return self.__dict__.copy()


# --------------------------------------------------------------------------- #
# Shell (tests replace `run`)
# --------------------------------------------------------------------------- #

def run(cmd: list[str], cwd: Path | None = None) -> str:
    try:
        proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    except FileNotFoundError as exc:
        raise AidlcError(f"`{cmd[0]}` is not installed or not on PATH") from exc
    if proc.returncode != 0:
        msg = (proc.stderr or proc.stdout).strip()
        raise AidlcError(f"`{' '.join(cmd[:3])} ...` failed: {msg}")
    return proc.stdout


def run_json(cmd: list[str]):
    out = run(cmd)
    return json.loads(out) if out.strip() else None


def git(*args: str) -> str:
    return run(["git", *args])


# --------------------------------------------------------------------------- #
# Pure helpers
# --------------------------------------------------------------------------- #

def _key(value: str) -> str:
    return re.sub(r"[^a-z]", "", value.lower())


def normalize_stage(value: str) -> str:
    for stage in STAGES:
        if _key(stage) == _key(value):
            return stage
    raise AidlcError(f"unknown stage '{value}'. Stages: {', '.join(STAGES)}")


def normalize_type(value: str) -> str:
    value = value.lower().removeprefix("type:")
    if value not in TYPES:
        raise AidlcError(f"unknown type '{value}'. Types: {', '.join(TYPES)}")
    return value


def slugify(title: str, max_len: int = 40) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug[:max_len].rstrip("-") or "work"


def branch_name(number: int, title: str) -> str:
    return f"{number}-{slugify(title)}"


def upsert_block(text: str, block: str) -> str:
    """Insert or replace the aidlc-managed block in a Markdown file."""
    managed = f"{AGENTS_START}\n{block.strip()}\n{AGENTS_END}"
    pattern = re.compile(re.escape(AGENTS_START) + r".*?" + re.escape(AGENTS_END), re.S)
    if pattern.search(text):
        return pattern.sub(lambda _: managed, text)
    if not text.strip():
        return managed + "\n"
    return text.rstrip("\n") + "\n\n" + managed + "\n"


def remove_block(text: str) -> str:
    """Take the aidlc-managed block out of a Markdown file, with the blank lines around it."""
    pattern = re.compile(r"\n*" + re.escape(AGENTS_START) + r".*?" + re.escape(AGENTS_END) + r"\n*", re.S)
    out = pattern.sub("\n\n", text).strip("\n")
    return out + "\n" if out else ""


def strip_frontmatter(text: str) -> str:
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return text[end + 5:].lstrip("\n")
    return text


def _inline(text: str) -> str:
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)


def md_to_html(md: str) -> str:
    """Small Markdown subset to HTML, for Azure DevOps rich-text fields."""
    out: list[str] = []
    in_list = in_code = False
    for line in md.splitlines():
        if line.startswith("```"):
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append("</pre>" if in_code else "<pre>")
            in_code = not in_code
            continue
        if in_code:
            out.append(html.escape(line, quote=False))
            continue
        bullet = re.match(r"\s*[-*] (\[[ xX]\] )?(.*)", line)
        if bullet:
            if not in_list:
                out.append("<ul>")
                in_list = True
            box = {"[ ] ": "☐ ", "[x] ": "☑ ", "[X] ": "☑ "}.get(bullet.group(1) or "", "")
            out.append(f"<li>{box}{_inline(bullet.group(2))}</li>")
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        heading = re.match(r"(#{1,6}) (.*)", line)
        if heading:
            level = len(heading.group(1))
            out.append(f"<h{level}>{_inline(heading.group(2))}</h{level}>")
        elif line.strip():
            out.append(f"<p>{_inline(line)}</p>")
    if in_list:
        out.append("</ul>")
    if in_code:
        out.append("</pre>")
    return "\n".join(out)


def html_to_text(value: str | None) -> str:
    if not value:
        return ""
    text = re.sub(r"(?i)<br\s*/?>|</p>|</h\d>|</li>|</div>|</tr>", "\n", value)
    text = re.sub(r"(?i)<li[^>]*>", "- ", text)
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"\n{3,}", "\n\n", html.unescape(text)).strip()


# --------------------------------------------------------------------------- #
# Remotes, config
# --------------------------------------------------------------------------- #

def parse_remote(url: str) -> dict:
    """Identify provider and coordinates from a git remote URL."""
    url = url.strip()
    m = re.match(r"git@ssh\.dev\.azure\.com:v3/([^/]+)/([^/]+)/([^/]+?)(?:\.git)?$", url)
    if m:
        org, project, repo = m.groups()
        return {"provider": "azure", "org": f"https://dev.azure.com/{org}",
                "project": project, "repo": repo}
    m = re.match(r"git@([^:]+):(.+?)(?:\.git)?$", url)
    if m:
        host, path = m.groups()
    else:
        parsed = urlparse(url)
        host, path = parsed.hostname or "", parsed.path.strip("/").removesuffix(".git")
    if host == "dev.azure.com" or host.endswith(".visualstudio.com"):
        parts = path.split("/")
        if "_git" not in parts:
            raise AidlcError(f"cannot read Azure DevOps project from remote {url}")
        i = parts.index("_git")
        if host == "dev.azure.com":
            org, project = f"https://dev.azure.com/{parts[0]}", parts[i - 1]
        else:
            org, project = f"https://{host}", parts[i - 1]
        return {"provider": "azure", "org": org, "project": project, "repo": parts[i + 1]}
    if host == "github.com":
        return {"provider": "github", "host": host, "repo": path}
    if "gitlab" in host:
        return {"provider": "gitlab", "host": host, "repo": path}
    return {"provider": None, "host": host, "repo": path}


def repo_root() -> Path:
    return Path(git("rev-parse", "--show-toplevel").strip())


def origin_url() -> str:
    return git("remote", "get-url", "origin").strip()


def load_config() -> dict:
    path = repo_root() / CONFIG_PATH
    if not path.exists():
        raise AidlcError("no .aidlc/config.json here. Run `aidlc setup` first.")
    cfg = json.loads(path.read_text())
    if "provider" not in cfg:
        cfg["provider"] = "github"           # configs written by aidlc 0.1
    return cfg


def save_config(cfg: dict) -> Path:
    path = repo_root() / CONFIG_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cfg, indent=2) + "\n")
    return path


def overlapping(items: list[Item], number: int, areas: set[str]) -> list[Item]:
    """In-flight items, other than `number`, that share an area:* label."""
    if not areas:
        return []
    return [i for i in items
            if i.number != number and i.stage in ("In Progress", "In Review") and i.areas & areas]
