"""Install or upgrade the process inside a project repo."""

from __future__ import annotations

import shutil
from pathlib import Path

from . import VERSION, core
from .core import AidlcError, strip_frontmatter, upsert_block

FRAMEWORK_ROOT = Path(__file__).resolve().parents[2]


def _detect_provider(target: Path) -> str:
    try:
        url = core.run(["git", "-C", str(target), "remote", "get-url", "origin"]).strip()
        return core.parse_remote(url).get("provider") or "github"
    except AidlcError:
        return "github"


def install(target: Path, provider: str | None = None, force: bool = False) -> list[str]:
    target = target.resolve()
    if not target.is_dir():
        raise AidlcError(f"{target} is not a directory")
    provider = provider or _detect_provider(target)
    src = FRAMEWORK_ROOT
    report: list[str] = []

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
        report.append(f"  {'updated' if managed else 'created'}  {rel_dst}")

    # Framework-owned: always refreshed.
    lib_dst = target / ".aidlc/lib/aidlc_cli"
    if lib_dst.exists():
        shutil.rmtree(lib_dst)
    shutil.copytree(src / "lib/aidlc_cli", lib_dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    report.append("  updated  .aidlc/lib/aidlc_cli/")
    put(src / "bin/aidlc", ".aidlc/bin/aidlc", managed=True)
    (target / ".aidlc/bin/aidlc").chmod(0o755)
    put(src / "PROCESS.md", ".aidlc/PROCESS.md", managed=True)
    for img in sorted((src / "img").glob("*.svg")):
        put(img, f".aidlc/img/{img.name}", managed=True)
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

    agents = target / "AGENTS.md"
    block = (src / "templates/AGENTS.block.md").read_text()
    agents.write_text(upsert_block(agents.read_text() if agents.exists() else "", block))
    report.append("  updated  AGENTS.md (aidlc block)")

    claude = target / "CLAUDE.md"
    current = claude.read_text() if claude.exists() else ""
    if "@AGENTS.md" not in current:
        claude.write_text(("@AGENTS.md\n\n" + current) if current else "@AGENTS.md\n")
        report.append("  updated  CLAUDE.md (imports AGENTS.md)")

    print(f"aidlc {VERSION} installed into {target} (host: {provider})")
    print("\n".join(report))
    print("\nNext, inside that repo: `.aidlc/bin/aidlc setup` (see README for per-host options)")
    return report
