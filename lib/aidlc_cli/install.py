"""Install or upgrade the process inside a project repo."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from . import VERSION, core
from .core import AidlcError, remove_block, strip_frontmatter, upsert_block

FRAMEWORK_ROOT = Path(__file__).resolve().parents[2]
# Team-owned files install created, with their hash then: uninstall removes the unchanged ones.
MANIFEST = ".aidlc/installed.json"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_manifest(target: Path) -> dict[str, str]:
    path = target / MANIFEST
    try:
        return json.loads(path.read_text()).get("team_files", {}) if path.exists() else {}
    except json.JSONDecodeError:
        return {}


def _detect_provider(target: Path) -> str:
    try:
        url = core.run(["git", "-C", str(target), "remote", "get-url", "origin"]).strip()
        return core.parse_remote(url).get("provider") or "github"
    except AidlcError:
        return "github"


# Claude Code starts project servers in the project root; Cursor needs the folder spelled out.
MCP_CONFIGS = {
    ".mcp.json": {"command": "sh", "args": [".aidlc/bin/aidlc", "mcp"]},
    ".cursor/mcp.json": {"command": "sh", "args": ["${workspaceFolder}/.aidlc/bin/aidlc", "mcp"]},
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


def install(target: Path, provider: str | None = None, force: bool = False) -> list[str]:
    target = target.resolve()
    if not target.is_dir():
        raise AidlcError(f"{target} is not a directory")
    provider = provider or _detect_provider(target)
    src = FRAMEWORK_ROOT
    report: list[str] = []
    team_files = _read_manifest(target)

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
        put(s, f".claude/skills/{skill.name}/SKILL.md", managed=True)
        put(s, f".cursor/commands/{skill.name}.md", managed=True, transform=strip_frontmatter)

    # Team-owned: created once, kept afterwards unless --force.
    for base in (src / "templates/common", src / "templates" / provider):
        for path in sorted(base.rglob("*")):
            if path.is_file():
                put(path, path.relative_to(base).as_posix(), managed=False)
    (target / MANIFEST).write_text(json.dumps({"team_files": team_files}, indent=2, sort_keys=True) + "\n")

    agents = target / "AGENTS.md"
    block = (src / "templates/AGENTS.block.md").read_text()
    agents.write_text(upsert_block(agents.read_text() if agents.exists() else "", block))
    report.append("  updated  AGENTS.md (aidlc block)")

    for rel, server in MCP_CONFIGS.items():
        _register_mcp(target / rel, server)
        report.append(f"  updated  {rel} (aidlc MCP server)")

    claude = target / "CLAUDE.md"
    current = claude.read_text() if claude.exists() else ""
    if "@AGENTS.md" not in current:
        claude.write_text(("@AGENTS.md\n\n" + current) if current else "@AGENTS.md\n")
        report.append("  updated  CLAUDE.md (imports AGENTS.md)")

    print(f"aidlc {VERSION} installed into {target} (host: {provider})")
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


def uninstall(target: Path) -> list[str]:
    """Undo install. Team-owned files go only if unchanged since install; the board is not touched."""
    target = target.resolve()
    if not (target / ".aidlc").is_dir():
        raise AidlcError(f"no aidlc in {target} (no .aidlc/ folder)")
    report: list[str] = []
    touched: list[str] = []

    for rel, sha in sorted(_read_manifest(target).items()):
        path = target / rel
        if not path.is_file():
            continue
        if _sha(path) == sha:
            path.unlink()
            touched.append(rel)
            report.append(f"  removed  {rel}")
        else:
            report.append(f"  kept     {rel} (changed since install)")

    skills = sorted(p.name for p in (target / ".aidlc/skills").glob("*") if p.is_dir())
    for skill in skills:
        for rel in (f".claude/skills/{skill}", f".cursor/commands/{skill}.md"):
            if _remove(target / rel):
                touched.append(rel)
                report.append(f"  removed  {rel}")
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

    for rel in MCP_CONFIGS:
        done = _unregister_mcp(target / rel)
        if done == "updated":
            report.append(f"  updated  {rel} (aidlc MCP server removed)")
        elif done == "removed":
            touched.append(rel)
            report.append(f"  removed  {rel}")

    _prune_empty_dirs(target, touched)
    print(f"aidlc removed from {target}")
    print("\n".join(report))
    print("\nNot touched: the board, labels and issues on your host, and your logins."
          "\nThe toolbox image can go with: docker image rm $(docker images -q aidlc-tools)")
    return report
