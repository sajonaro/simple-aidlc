"""Install or upgrade the process inside a project repo."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from . import VERSION, core
from .core import AidlcError, remove_block, strip_frontmatter, upsert_block

FRAMEWORK_ROOT = Path(__file__).resolve().parents[2]
# What install did: the assistants and templates chosen (kept for upgrades), and the
# team-owned files it created with their hash then (uninstall removes the unchanged ones).
MANIFEST = ".aidlc/installed.json"
ASSISTANTS = ("claude", "cursor")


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


# Per assistant: where its copy of each workflow goes, and its MCP config. Claude Code starts
# project servers in the project root; Cursor needs the folder spelled out.
WORKFLOW_PATHS = {"claude": ".claude/skills/{}/SKILL.md", "cursor": ".cursor/commands/{}.md"}
MCP_CONFIGS = {
    "claude": (".mcp.json", {"command": "sh", "args": [".aidlc/bin/aidlc", "mcp"]}),
    "cursor": (".cursor/mcp.json", {"command": "sh", "args": ["${workspaceFolder}/.aidlc/bin/aidlc", "mcp"]}),
}


def _register_mcp(path: Path, server: dict) -> None:
    """Add or refresh the aidlc entry in an MCP config file; other servers are kept."""
    try:
        data = json.loads(path.read_text()) if path.exists() else {}
    except json.JSONDecodeError as exc:
        raise AidlcError(f"{path} is not valid JSON ({exc}); fix it and re-run install") from exc
    data.setdefault("mcpServers", {})["aidlc"] = server
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


def install(target: Path, provider: str | None = None, force: bool = False,
            assistants: list[str] | None = None, templates: bool | None = None) -> list[str]:
    """assistants and templates default to the previous install's choice, else everything."""
    target = target.resolve()
    if not target.is_dir():
        raise AidlcError(f"{target} is not a directory")
    provider = provider or _detect_provider(target)
    src = FRAMEWORK_ROOT
    report: list[str] = []
    state = _read_manifest(target)
    team_files = state.get("team_files", {})
    assistants = [a for a in ASSISTANTS if a in (assistants or state.get("assistants") or ASSISTANTS)]
    templates = state.get("templates", True) if templates is None else templates

    def put(s: Path, rel_dst: str, managed: bool, transform=None) -> None:
        d = target / rel_dst
        if d.exists() and not managed and not force:
            report.append(f"  kept     {rel_dst} (yours; --force to replace)")
            return
        d.parent.mkdir(parents=True, exist_ok=True)
        if transform:
            d.write_text(transform(s.read_text()))
        else:
            shutil.copyfile(s, d)
        if not managed:
            team_files[rel_dst] = _sha(d)
        report.append(f"  {'updated' if managed else 'created'}  {rel_dst}")

    # Framework-owned: always refreshed.
    lib_dst = target / ".aidlc/lib/aidlc_cli"
    if lib_dst.exists():
        shutil.rmtree(lib_dst)
    shutil.copytree(src / "lib/aidlc_cli", lib_dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    report.append("  updated  .aidlc/lib/aidlc_cli/")
    put(src / "bin/aidlc", ".aidlc/bin/aidlc", managed=True)
    (target / ".aidlc/bin/aidlc").chmod(0o755)
    put(src / "docker/Dockerfile", ".aidlc/docker/Dockerfile", managed=True)
    # Docs for people: visible in docs/aidlc/, with the same relative links as in aidlc's docs/.
    for doc in sorted((src / "docs").glob("*.md")):
        put(doc, f"docs/aidlc/{doc.name}", managed=True)
    for img in sorted((src / "docs/img").glob("*.svg")):
        put(img, f"docs/aidlc/img/{img.name}", managed=True)
    for old in (".aidlc/PROCESS.md", ".aidlc/img", ".aidlc/docs"):  # layout before 0.3
        old_path = target / old
        if old_path.is_dir():
            shutil.rmtree(old_path)
        elif old_path.exists():
            old_path.unlink()
    (target / ".aidlc/VERSION").write_text(VERSION + "\n")
    for skill in sorted((src / "skills").iterdir()):
        s = skill / "SKILL.md"
        if not s.exists():
            continue
        put(s, f".aidlc/skills/{skill.name}/SKILL.md", managed=True)
        if "claude" in assistants:
            put(s, WORKFLOW_PATHS["claude"].format(skill.name), managed=True)
        if "cursor" in assistants:
            put(s, WORKFLOW_PATHS["cursor"].format(skill.name), managed=True, transform=strip_frontmatter)
    report += _remove_assistants(target, [a for a in ASSISTANTS if a not in assistants])

    # Team-owned: created once, kept afterwards unless --force.
    bases = [src / "templates/common"] + ([src / "templates" / provider] if templates else [])
    for base in bases:
        for path in sorted(base.rglob("*")):
            if path.is_file():
                put(path, path.relative_to(base).as_posix(), managed=False)
    if not templates:
        report += _remove_unchanged(target, src / "templates" / provider, team_files)
    (target / MANIFEST).write_text(json.dumps(
        {"assistants": assistants, "templates": templates, "team_files": team_files},
        indent=2, sort_keys=True) + "\n")

    agents = target / "AGENTS.md"
    block = (src / "templates/AGENTS.block.md").read_text()
    agents.write_text(upsert_block(agents.read_text() if agents.exists() else "", block))
    report.append("  updated  AGENTS.md (aidlc block)")

    for assistant in assistants:
        rel, server = MCP_CONFIGS[assistant]
        _register_mcp(target / rel, server)
        report.append(f"  updated  {rel} (aidlc MCP server)")

    claude = target / "CLAUDE.md"
    current = claude.read_text() if claude.exists() else ""
    if "claude" in assistants and "@AGENTS.md" not in current:
        claude.write_text(("@AGENTS.md\n\n" + current) if current else "@AGENTS.md\n")
        report.append("  updated  CLAUDE.md (imports AGENTS.md)")

    extras = ", ".join(assistants) or "no assistant files"
    print(f"aidlc {VERSION} installed into {target} (host: {provider}; {extras}"
          f"{'' if templates else '; no host templates'})")
    print("\n".join(report))
    print(
        f"\nNext: open {target} in your AI assistant and say \"teach me aidlc\""
        " (or by hand: docs/aidlc/setup.md)"
    )
    return report


def _remove(path: Path) -> bool:
    if path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()
    else:
        return False
    return True


def _unregister_mcp(path: Path) -> str | None:
    """Drop the aidlc entry; delete the file if nothing else is left in it. Says which it did."""
    try:
        data = json.loads(path.read_text()) if path.exists() else {}
    except json.JSONDecodeError:
        return None
    servers = data.get("mcpServers", {})
    if "aidlc" not in servers:
        return None
    del servers["aidlc"]
    if not servers:
        del data["mcpServers"]
    if data:
        path.write_text(json.dumps(data, indent=2) + "\n")
        return "updated"
    path.unlink()
    return "removed"


def _prune_empty_dirs(target: Path, rels: list[str]) -> None:
    for rel in rels:
        d = (target / rel).parent
        while d != target and d.is_dir() and not any(d.iterdir()):
            d.rmdir()
            d = d.parent


def _remove_unchanged(target: Path, base: Path, team_files: dict[str, str]) -> list[str]:
    """Remove the files copied from base that are still identical to it."""
    report: list[str] = []
    removed: list[str] = []
    for path in sorted(base.rglob("*")):
        rel = path.relative_to(base).as_posix()
        d = target / rel
        if path.is_file() and d.is_file() and d.read_bytes() == path.read_bytes():
            d.unlink()
            team_files.pop(rel, None)
            removed.append(rel)
            report.append(f"  removed  {rel} (unchanged template)")
    _prune_empty_dirs(target, removed)
    return report


def _remove_assistants(target: Path, assistants: list[str]) -> list[str]:
    """Remove the aidlc workflows and MCP entry of each assistant; their other files stay."""
    report: list[str] = []
    touched: list[str] = []
    skills = sorted(p.name for p in (target / ".aidlc/skills").glob("*") if p.is_dir())
    for assistant in assistants:
        for skill in skills:
            rel = WORKFLOW_PATHS[assistant].format(skill)
            if rel.endswith("/SKILL.md"):
                rel = rel.rsplit("/", 1)[0]          # the skill's folder
            if _remove(target / rel):
                touched.append(rel)
                report.append(f"  removed  {rel}")
        rel = MCP_CONFIGS[assistant][0]
        done = _unregister_mcp(target / rel)
        if done == "updated":
            report.append(f"  updated  {rel} (aidlc MCP server removed)")
        elif done == "removed":
            touched.append(rel)
            report.append(f"  removed  {rel}")
    _prune_empty_dirs(target, touched)
    return report


def uninstall(target: Path) -> list[str]:
    """Undo install. Team-owned files go only if unchanged since install; the board is not touched."""
    target = target.resolve()
    if not (target / ".aidlc").is_dir():
        raise AidlcError(f"no aidlc in {target} (no .aidlc/ folder)")
    report: list[str] = []
    touched: list[str] = []

    for rel, sha in sorted(_read_manifest(target).get("team_files", {}).items()):
        path = target / rel
        if not path.is_file():
            continue
        if _sha(path) == sha:
            path.unlink()
            touched.append(rel)
            report.append(f"  removed  {rel}")
        else:
            report.append(f"  kept     {rel} (changed since install)")
    # Installs before 0.6.1 recorded nothing: also remove whatever is still identical to a template.
    for base in sorted(p for p in (FRAMEWORK_ROOT / "templates").glob("*") if p.is_dir()):
        report += _remove_unchanged(target, base, {})

    report += _remove_assistants(target, list(ASSISTANTS))
    for rel in ("docs/aidlc", ".aidlc"):
        if _remove(target / rel):
            touched.append(rel)
            report.append(f"  removed  {rel}/")

    agents_gone = False
    agents = target / "AGENTS.md"
    if agents.exists():
        rest = remove_block(agents.read_text())
        if rest.strip():
            agents.write_text(rest)
            report.append("  updated  AGENTS.md (aidlc block removed)")
        else:
            agents.unlink()
            agents_gone = True
            report.append("  removed  AGENTS.md")

    claude = target / "CLAUDE.md"
    if agents_gone and claude.exists():
        lines = claude.read_text().splitlines(keepends=True)
        if lines and lines[0].strip() == "@AGENTS.md":
            rest = "".join(lines[1:]).lstrip("\n")
            if rest.strip():
                claude.write_text(rest)
                report.append("  updated  CLAUDE.md (AGENTS.md import removed)")
            else:
                claude.unlink()
                report.append("  removed  CLAUDE.md")

    _prune_empty_dirs(target, touched)
    print(f"aidlc removed from {target}")
    print("\n".join(report))
    print("\nNot touched: the board, labels and issues on your host, and your logins."
          "\nThe toolbox image can go with: docker image rm $(docker images -q aidlc-tools)")
    return report
