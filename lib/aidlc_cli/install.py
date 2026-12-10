"""Install, upgrade and uninstall aidlc in a project repo.

Everything lives in .aidlc/. Outside it go only the files a tool reads at a fixed
path: Claude Code's skills and one import line in .claude/CLAUDE.md, Cursor's
commands and rule (each only for the assistants chosen), and the host's issue and
PR templates (only with --templates).
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from . import VERSION, core
from .core import AidlcError, remove_block, strip_frontmatter

FRAMEWORK_ROOT = Path(__file__).resolve().parents[2]
# The assistants and templates chosen (kept for upgrades), and the team-owned files
# install created with their hash then (uninstall removes them while unchanged).
MANIFEST = ".aidlc/installed.json"
ASSISTANTS = ("claude", "cursor")
HOSTS = ("github", "gitlab", "azure")
TEAM_DIRS = ("knowledge", "inbox")          # under .aidlc/: the team's; the rest is aidlc's
CLAUDE_MEMORY = ".claude/CLAUDE.md"          # Claude Code reads it like ./CLAUDE.md
CLAUDE_IMPORT = "@../.aidlc/AGENTS.md"       # imports resolve from the importing file
CLAUDE_SETTINGS = ".claude/settings.json"     # shared with the team: committed
# Claude Code runs the CLI without asking, except the commands that run anything (exec)
# or change aidlc itself. "ask" wins over "allow".
CLAUDE_PERMISSIONS = {
    "allow": ["Bash(.aidlc/bin/aidlc:*)"],
    "ask": [f"Bash(.aidlc/bin/aidlc {c}:*)" for c in ("exec", "setup", "install", "uninstall")],
}
CURSOR_RULE = ".cursor/rules/aidlc.mdc"
CURSOR_RULE_HEAD = "---\ndescription: how work happens in this repo (aidlc)\nalwaysApply: true\n---\n\n"
SKILL_HOMES = {"claude": ".claude/skills/{}", "cursor": ".cursor/commands/{}.md"}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_manifest(target: Path) -> dict:
    path = target / MANIFEST
    try:
        return json.loads(path.read_text()) if path.exists() else {}
    except json.JSONDecodeError:
        return {}


def _detect_provider(target: Path) -> str:
    try:
        url = core.run(["git", "-C", str(target), "remote", "get-url", "origin"]).strip()
        return core.parse_remote(url).get("provider") or "github"
    except AidlcError:
        return "github"


def _remove(path: Path) -> bool:
    if path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()
    else:
        return False
    return True


def _prune_empty_dirs(target: Path, rels: list[str]) -> None:
    """Remove the folders that held these paths, upwards, while they are empty."""
    for rel in rels:
        d = (target / rel).parent
        while d != target and d.is_dir() and not any(d.iterdir()):
            d.rmdir()
            d = d.parent


def _set_import(path: Path, line: str, present: bool) -> str | None:
    """Put `line` first in a memory file, or take it out (deleting a file left empty)."""
    text = path.read_text() if path.exists() else ""
    lines = text.splitlines(keepends=True)
    has = any(ln.strip() == line for ln in lines)
    if present and not has:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{line}\n\n{text}" if text.strip() else f"{line}\n")
        return "updated"
    if not present and has:
        rest = "".join(ln for ln in lines if ln.strip() != line).lstrip("\n")
        if rest.strip():
            path.write_text(rest)
            return "updated"
        path.unlink()
        return "removed"
    return None


def _set_permissions(path: Path, present: bool) -> str | None:
    """Add aidlc's permission rules to Claude Code's settings, or take them out (deleting
    what is left empty). Other settings and rules are kept."""
    try:
        data = json.loads(path.read_text()) if path.exists() else {}
    except json.JSONDecodeError as exc:
        if present:
            raise AidlcError(f"{path} is not valid JSON ({exc}); fix it and re-run install") from exc
        return None
    perms = data.setdefault("permissions", {})
    before = json.dumps(data, sort_keys=True)
    for kind, rules in CLAUDE_PERMISSIONS.items():
        current = perms.get(kind, [])
        if present:
            perms[kind] = current + [r for r in rules if r not in current]
        else:
            perms[kind] = [r for r in current if r not in rules]
        if not perms[kind]:
            del perms[kind]
    if not perms:
        del data["permissions"]
    if json.dumps(data, sort_keys=True) == before and path.exists():
        return None
    if data:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2) + "\n")
        return "updated"
    if path.exists():
        path.unlink()
        return "removed"
    return None


def _template_files(base: Path) -> dict[str, Path]:
    return {p.relative_to(base).as_posix(): p for p in sorted(base.rglob("*")) if p.is_file()}


def _remove_unchanged(target: Path, files: dict[str, Path | None], team_files: dict[str, str],
                      report: list[str]) -> list[str]:
    """Remove each file (rel → its template, if any) still unchanged: same hash as at
    install, or identical to the template. Returns what was removed."""
    removed = []
    for rel, template in sorted(files.items()):
        d = target / rel
        if not d.is_file():
            team_files.pop(rel, None)
            continue
        same = team_files.get(rel) == _sha(d) or (template is not None and d.read_bytes() == template.read_bytes())
        if same:
            d.unlink()
            team_files.pop(rel, None)
            removed.append(rel)
            report.append(f"  removed  {rel}")
        else:
            report.append(f"  kept     {rel} (changed by your team)")
    _prune_empty_dirs(target, removed)
    return removed


# --------------------------------------------------------------------------- #
# assistants
# --------------------------------------------------------------------------- #

def _add_assistant(target: Path, assistant: str, skills: list[Path], report: list[str]) -> None:
    for skill in skills:
        text = (skill / "SKILL.md").read_text()
        if assistant == "claude":
            d = target / SKILL_HOMES["claude"].format(skill.name) / "SKILL.md"
        else:
            d = target / SKILL_HOMES["cursor"].format(skill.name)
            text = strip_frontmatter(text)
        d.parent.mkdir(parents=True, exist_ok=True)
        d.write_text(text)
    if assistant == "claude":
        _set_import(target / CLAUDE_MEMORY, CLAUDE_IMPORT, present=True)
        _set_permissions(target / CLAUDE_SETTINGS, present=True)
        report.append(f"  updated  .claude/ (skills/aidlc-*, {CLAUDE_MEMORY} imports .aidlc/AGENTS.md,"
                      f" {CLAUDE_SETTINGS} lets Claude run .aidlc/bin/aidlc)")
    else:
        rule = target / CURSOR_RULE
        rule.parent.mkdir(parents=True, exist_ok=True)
        rule.write_text(CURSOR_RULE_HEAD + (FRAMEWORK_ROOT / "templates/AGENTS.md").read_text())
        report.append(f"  updated  .cursor/ (commands/aidlc-*, {CURSOR_RULE})")


def _drop_assistant(target: Path, assistant: str, skill_names: list[str], report: list[str]) -> None:
    gone = [SKILL_HOMES[assistant].format(n) for n in skill_names if _remove(target / SKILL_HOMES[assistant].format(n))]
    if assistant == "claude":
        if _set_import(target / CLAUDE_MEMORY, CLAUDE_IMPORT, present=False):
            gone.append(CLAUDE_MEMORY)
        if _set_permissions(target / CLAUDE_SETTINGS, present=False):
            gone.append(CLAUDE_SETTINGS)
    elif _remove(target / CURSOR_RULE):
        gone.append(CURSOR_RULE)
    if gone:
        report.append(f"  removed  aidlc's {assistant} files ({len(gone)})")
    _prune_empty_dirs(target, gone)


# --------------------------------------------------------------------------- #
# repos installed before 0.8 (files at the repo root)
# --------------------------------------------------------------------------- #

def _is_legacy(target: Path) -> bool:
    return (target / ".aidlc/VERSION").exists() and not (target / ".aidlc/AGENTS.md").exists()


def _unregister_mcp(path: Path) -> str | None:
    """Drop aidlc's server; delete the file if nothing is left. Says which it did."""
    try:
        data = json.loads(path.read_text()) if path.exists() else {}
    except json.JSONDecodeError:
        return None
    if "aidlc" not in data.get("mcpServers", {}):
        return None
    del data["mcpServers"]["aidlc"]
    if not data["mcpServers"]:
        del data["mcpServers"]
    if data:
        path.write_text(json.dumps(data, indent=2) + "\n")
        return "updated"
    path.unlink()
    return "removed"


def _migrate_legacy(target: Path, team_files: dict[str, str], report: list[str]) -> None:
    """Move an old install's files from the repo root into .aidlc/; the team's content moves intact."""
    for name in TEAM_DIRS:
        old, new = target / name, target / ".aidlc" / name
        if old.is_dir() and not new.exists():
            shutil.move(str(old), str(new))
            report.append(f"  moved    {name}/ → .aidlc/{name}/")
        elif old.is_dir():
            report.append(f"  kept     {name}/ (.aidlc/{name}/ exists too: merge by hand)")
    for rel in list(team_files):
        if rel.split("/", 1)[0] in TEAM_DIRS:
            team_files[f".aidlc/{rel}"] = team_files.pop(rel)
    gone = []
    for rel in ("docs/aidlc", ".aidlc/PROCESS.md", ".aidlc/img"):
        if _remove(target / rel):
            gone.append(rel)
    agents = target / "AGENTS.md"
    if agents.exists():
        rest = remove_block(agents.read_text())
        if rest.strip():
            agents.write_text(rest)
            report.append("  updated  AGENTS.md (aidlc block removed; the rest is yours)")
        else:
            agents.unlink()
            report.append("  removed  AGENTS.md")
            done = _set_import(target / "CLAUDE.md", "@AGENTS.md", present=False)
            if done:
                report.append(f"  {done:<8} CLAUDE.md" + (" (AGENTS.md import removed)" if done == "updated" else ""))
    for rel in (".mcp.json", ".cursor/mcp.json"):
        done = _unregister_mcp(target / rel)
        if done:
            gone.append(rel)
            report.append(f"  {done:<8} {rel}" + (" (aidlc MCP server removed)" if done == "updated" else ""))
    for name in ("claude", "cursor"):                    # their workflows are re-added below
        gone += [SKILL_HOMES[name].format(n) for n in _skill_names(target)
                 if _remove(target / SKILL_HOMES[name].format(n))]
    _prune_empty_dirs(target, gone)


def _skill_names(target: Path) -> list[str]:
    return sorted(p.name for p in (target / ".aidlc/skills").glob("*") if p.is_dir())


# --------------------------------------------------------------------------- #
# install / uninstall
# --------------------------------------------------------------------------- #

def install(target: Path, provider: str | None = None, force: bool = False,
            assistants: list[str] | None = None, templates: bool | None = None) -> list[str]:
    """assistants and templates default to the previous install's choice, else Claude Code only
    and no host templates."""
    target = target.resolve()
    if not target.is_dir():
        raise AidlcError(f"{target} is not a directory")
    provider = provider or _detect_provider(target)
    src = FRAMEWORK_ROOT
    report: list[str] = []
    state = _read_manifest(target)
    team_files: dict[str, str] = state.get("team_files", {})
    if _is_legacy(target):
        state = {}                       # its choices were the old everything-by-default
        _migrate_legacy(target, team_files, report)
    assistants = [a for a in ASSISTANTS if a in (assistants or state.get("assistants") or ["claude"])]
    templates = state.get("templates", False) if templates is None else templates
    old_names = _skill_names(target)

    # aidlc's own files: replaced on every install.
    aidlc = target / ".aidlc"
    for sub in ("lib", "bin", "docker", "docs", "skills"):
        _remove(aidlc / sub)
    shutil.copytree(src / "lib/aidlc_cli", aidlc / "lib/aidlc_cli",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    (aidlc / "bin").mkdir()
    shutil.copyfile(src / "bin/aidlc", aidlc / "bin/aidlc")
    (aidlc / "bin/aidlc").chmod(0o755)
    (aidlc / "docker").mkdir()
    shutil.copyfile(src / "docker/Dockerfile", aidlc / "docker/Dockerfile")
    for doc in [*(src / "docs").glob("*.md"), *(src / "docs").glob("img/*.svg")]:
        d = aidlc / "docs" / doc.relative_to(src / "docs")
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(doc, d)
    skills = sorted(p for p in (src / "skills").iterdir() if (p / "SKILL.md").exists())
    for skill in skills:
        (aidlc / "skills" / skill.name).mkdir(parents=True)
        shutil.copyfile(skill / "SKILL.md", aidlc / "skills" / skill.name / "SKILL.md")
    shutil.copyfile(src / "templates/AGENTS.md", aidlc / "AGENTS.md")
    (aidlc / "VERSION").write_text(VERSION + "\n")
    report.append("  updated  .aidlc/ (code, docs, workflows, AGENTS.md)")

    # The team's files: created once, kept afterwards unless --force.
    def put(template: Path, rel: str) -> None:
        d = target / rel
        if d.exists() and not force:
            return
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(template, d)
        team_files[rel] = _sha(d)
        report.append(f"  created  {rel}")

    for rel, path in _template_files(src / "templates/common").items():
        put(path, f".aidlc/{rel}")
    host_templates = _template_files(src / "templates" / provider)
    if templates:
        for rel, path in host_templates.items():
            put(path, rel)
    else:
        _remove_unchanged(target, {r: p for r, p in host_templates.items() if (target / r).exists()},
                          team_files, report)

    for assistant in ASSISTANTS:
        if assistant in assistants:
            _drop_assistant(target, assistant, old_names, [])   # no stale workflows
            _add_assistant(target, assistant, skills, report)
        else:
            _drop_assistant(target, assistant, old_names, report)

    (target / MANIFEST).write_text(json.dumps(
        {"assistants": assistants, "templates": templates, "team_files": team_files},
        indent=2, sort_keys=True) + "\n")

    chosen = " + ".join(assistants) + ("; host templates" if templates else "")
    print(f"aidlc {VERSION} installed into {target} (host: {provider}; {chosen})")
    print("\n".join(report))
    print(f"\nNext: open {target} in your AI assistant and say \"teach me aidlc\""
          " (or by hand: .aidlc/docs/setup.md)")
    return report


def uninstall(target: Path) -> list[str]:
    """Undo install. The team's files go only while unchanged; the board is not touched."""
    target = target.resolve()
    if not (target / ".aidlc").is_dir():
        raise AidlcError(f"no aidlc in {target} (no .aidlc/ folder)")
    report: list[str] = []
    team_files: dict[str, str] = _read_manifest(target).get("team_files", {})
    if _is_legacy(target):
        _migrate_legacy(target, team_files, report)
        report.clear()

    for assistant in ASSISTANTS:
        _drop_assistant(target, assistant, _skill_names(target), report)

    # The team's files: from the manifest, plus anything identical to a template
    # (installs before 0.6.1 recorded nothing).
    templates = FRAMEWORK_ROOT / "templates"
    candidates: dict[str, Path | None] = {rel: None for rel in team_files}
    candidates.update({f".aidlc/{r}": p for r, p in _template_files(templates / "common").items()})
    for host in HOSTS:
        candidates.update(_template_files(templates / host))
    _remove_unchanged(target, {r: p for r, p in candidates.items() if (target / r).exists()},
                      team_files, report)

    aidlc = target / ".aidlc"
    for child in sorted(aidlc.iterdir()):
        if child.name not in TEAM_DIRS:
            _remove(child)
    report.append("  removed  .aidlc/ (aidlc's files)")
    if not any(aidlc.iterdir()):
        aidlc.rmdir()
    else:
        report.append("  kept     .aidlc/ (only your team's changed files are left in it)")

    print(f"aidlc removed from {target}")
    print("\n".join(report))
    print("\nNot touched: the board, labels and issues on your host, and your logins."
          "\nThe toolbox image can go with: docker image rm $(docker images -q aidlc-tools)")
    return report
