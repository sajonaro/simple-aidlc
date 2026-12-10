"""`aidlc guide`: explain aidlc to a person or an AI assistant, from the installed docs.

The text comes from .aidlc/docs/ (product repo) or docs/ (the aidlc repo itself), so
the guide never drifts from the documentation. Exposed to assistants as the
`aidlc_guide` MCP tool.
"""

from __future__ import annotations

from pathlib import Path

from . import core
from .core import STAGES, AidlcError, strip_frontmatter

TOPICS = {
    "process": ("process.md", "stages, roles, Definition of Ready and Done, team rules"),
    "setup": ("setup.md", "add aidlc to a project (the first person), and the install knobs"),
    "reference": ("reference.md", "installer options, what lands where, Docker, the CLI, how hosts store the board"),
    "po": ("po-guide.md", "the Product Owner's guide: browser only"),
    "developer": ("developer-guide.md", "shape, build and review work, with or without an assistant"),
}
FRAMEWORK = Path(__file__).resolve().parents[2]      # aidlc repo root, or a product's .aidlc/


def _root() -> Path | None:
    try:
        return core.repo_root()
    except AidlcError:
        return None


def docs_dir() -> Path:
    root = _root()
    for d in ([root / ".aidlc/docs"] if root else []) + [FRAMEWORK / "docs"]:
        if (d / "process.md").is_file():
            return d
    raise AidlcError("aidlc's docs are missing: re-run the installer to restore .aidlc/docs/")


def skills_dir() -> Path | None:
    root = _root()
    for d in ([root / ".aidlc/skills"] if root else []) + [FRAMEWORK / "skills"]:
        if d.is_dir():
            return d
    return None


def workflows() -> list[tuple[str, str]]:
    """(name, description) for every installed workflow, from the SKILL.md frontmatter."""
    out = []
    d = skills_dir()
    for skill in sorted(d.iterdir()) if d else []:
        f = skill / "SKILL.md"
        if not f.is_file():
            continue
        desc = ""
        for line in f.read_text().splitlines()[1:]:
            if line.strip() == "---":
                break
            if line.startswith("description:"):
                desc = line.split(":", 1)[1].strip()
        out.append((skill.name, desc))
    return out


def _state() -> list[str]:
    """What this repo has set up so far: hints for 'what should I do next'."""
    root = _root()
    if not root:
        return ["- not inside a git repo"]
    lines = []
    if (root / ".aidlc/config.json").is_file():
        lines.append("- board connected in this clone (`.aidlc/config.json`). Check your own login: "
                     "`.aidlc/bin/aidlc doctor` prints the fix if it is missing")
    else:
        lines.append("- board NOT connected in this clone: run `.aidlc/bin/aidlc setup` (it finds the team's "
                     "board, or creates it the first time; topic `setup`)")
    arch = root / "docs/knowledge/architecture.md"
    if arch.is_file():
        text = arch.read_text()
        if "Surveyed:" in text and "<commit sha>" not in text:
            lines.append("- docs/knowledge/ was drafted from the code (aidlc-adopt ran)")
        elif "<Main components" in text:
            lines.append("- docs/knowledge/ is still the empty template: for an existing codebase run the "
                         "aidlc-adopt workflow, for a new one fill in product.md and glossary.md")
        else:
            lines.append("- docs/knowledge/ has content")
    return lines


def overview() -> str:
    flows = "\n".join(f"- `{name}`: {desc}" for name, desc in workflows()) or "- (none found)"
    topics = "\n".join(f"- `{t}`: {desc}" for t, (_, desc) in TOPICS.items())
    return f"""# aidlc in this repo

aidlc keeps a team (each person with their own AI assistant) working as one
project. Work items live on the host's board and move through six stages:
**{' → '.join(STAGES)}**. Product knowledge lives in `docs/knowledge/` (start
from `docs/knowledge/README.md`). The PO works only in the browser.

## Who does what
- **Product Owner:** brings requests, answers `needs-po` questions, orders
  Todo, accepts finished work. Topic `po`.
- **Developer:** shapes requests into stories, builds them on their own
  branch, opens a PR. Topic `developer`.
- **Reviewer:** reviews PRs against the acceptance criteria. Topic `developer`.
- **Every developer, once per clone:** install, then `aidlc setup`, which
  finds the team's board (aidlc's files aren't in git). Topic `developer`.
- **Whoever adds aidlc to the project first:** topic `setup`. The PO
  installs nothing.

## Workflows (an assistant follows these; in Claude Code they are /commands)
{flows}

## The CLI (also available as aidlc_* MCP tools)
`.aidlc/bin/aidlc board` shows the board; `claim <n>` takes a Todo item;
`pr create <n>` opens the PR. `.aidlc/bin/aidlc --help` lists everything.

## This repo right now
{chr(10).join(_state())}

## More: `aidlc guide <topic>`
{topics}
- `workflows`: the full text of every workflow
"""


def text(topic: str | None) -> str:
    topic = (topic or "overview").lower()
    if topic == "overview":
        return overview()
    if topic == "workflows":
        d = skills_dir()
        if not d:
            raise AidlcError("no workflows installed")
        parts = [strip_frontmatter((s / "SKILL.md").read_text()).strip()
                 for s in sorted(d.iterdir()) if (s / "SKILL.md").is_file()]
        return "\n\n---\n\n".join(parts) + "\n"
    if topic not in TOPICS:
        raise AidlcError(f"unknown topic '{topic}'. Topics: overview, {', '.join(TOPICS)}, workflows")
    return (docs_dir() / TOPICS[topic][0]).read_text()
