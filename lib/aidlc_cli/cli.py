"""Command-line interface. Every command is host-neutral and goes through a Provider."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import VERSION, core
from .core import CLAIMABLE_TYPES, FLAGS, STAGES, TYPES, AidlcError, Item
from .install import install, uninstall
from .providers import get_provider


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #

def _provider():
    return get_provider(core.load_config())


def _body(args, required: bool = False) -> str | None:
    if getattr(args, "body_file", None):
        return sys.stdin.read() if args.body_file == "-" else Path(args.body_file).read_text()
    if getattr(args, "body", None) is not None:
        return args.body
    if required:
        raise AidlcError("give the text with --body-file <file> (or - for stdin) or --body")
    return None


def _line(item: Item) -> str:
    who = " ".join("@" + a for a in item.assignees)
    flags = [f for f in FLAGS if f in item.labels]
    parts = [f"#{item.number}", f"[{item.type}]" if item.type else "", item.title]
    if who:
        parts.append(who)
    if flags:
        parts.append("{" + ", ".join(flags) + "}")
    return " ".join(p for p in parts if p)


def _print_item(item: Item) -> None:
    print(f"#{item.number} {item.title}")
    print(f"type: {item.type or '-'} · stage: {item.stage or '-'} · state: {item.state} · "
          f"assignees: {', '.join(item.assignees) or '-'}")
    print(f"labels: {', '.join(sorted(item.labels)) or '-'}")
    print(f"url: {item.url}\n")
    print(item.body.strip() or "(no description)")
    for c in item.comments:
        print(f"\n--- {c.get('author', '?')} {c.get('created', '')}\n{c.get('body', '').strip()}")


# --------------------------------------------------------------------------- #
# commands
# --------------------------------------------------------------------------- #

SOURCE_CONTROL = {"github": "github", "gitlab": "gitlab", "ado": "azure", "azure": "azure"}


def _source_control(value: str) -> str:
    try:
        return SOURCE_CONTROL[value.lower()]
    except KeyError:
        raise argparse.ArgumentTypeError(f"'{value}': choose github, gitlab or ado") from None


HARNESSES = ("claude", "cursor")


def _harnesses(value: str) -> list[str]:
    names = [v.strip().lower() for v in value.split(",") if v.strip()]
    bad = [n for n in names if n not in HARNESSES]
    if bad or not names:
        raise argparse.ArgumentTypeError(f"'{value}': choose claude, cursor or claude,cursor")
    return names


def cmd_install(args) -> int:
    assistants = [a for group in (args.assistants or []) for a in (group if isinstance(group, list) else [group])]
    install(Path(args.target), provider=args.provider, force=args.force,
            assistants=assistants or None, templates=args.templates)
    return 0


def cmd_uninstall(args) -> int:
    uninstall(Path(args.target))
    return 0


def cmd_setup(args) -> int:
    root = core.repo_root()
    path = root / core.CONFIG_PATH
    cfg = json.loads(path.read_text()) if path.exists() else {}
    if not cfg.get("provider") or args.provider:
        try:
            detected = core.parse_remote(core.origin_url())
        except AidlcError:
            detected = {"provider": None}
        provider = args.provider or detected.get("provider")
        if not provider:
            raise AidlcError("cannot tell the host from the 'origin' remote; pass --source-control github|gitlab|ado")
        cfg = {**{k: v for k, v in detected.items() if v}, **cfg, "provider": provider}
    for key in ("owner", "host", "org", "project", "repo"):
        value = getattr(args, key, None)
        if value:
            cfg[key] = value
    if cfg["provider"] == "github" and args.project:
        cfg["project"] = int(args.project)
    needed = {"github": ["repo"], "gitlab": ["repo"], "azure": ["org", "project", "repo"]}[cfg["provider"]]
    missing = [k for k in needed if not cfg.get(k)]
    if missing:
        raise AidlcError(f"missing {', '.join(missing)}: pass --{' --'.join(missing)}")

    provider = get_provider(cfg)
    try:
        provider.check_login()
    except AidlcError as exc:
        reason = " ".join(str(exc).split())
        raise AidlcError(f"not logged in to {provider.name}, nothing was changed ({reason}).\n"
                         f"  fix: {provider.login_hint}, then run setup again") from exc
    manual = provider.setup(args)
    cfg = provider.cfg
    print(f"config: wrote {core.save_config(cfg).relative_to(root)} (this clone only: each developer runs setup once)")
    if manual:
        print("\nLeft for a human (no API for these):")
        for step in manual:
            print(f"  - {step}")
    return 0


def cmd_doctor(args) -> int:
    ok = True
    checks = [("git repo", core.repo_root), ("config", core.load_config)]
    for name, check in checks:
        try:
            check()
            print(f"  ok    {name}")
        except AidlcError as exc:
            ok = False
            print(f"  FAIL  {name}: {exc}")
    if ok:
        provider = _provider()
        try:
            provider.check()
            print(f"  ok    {provider.name} reachable as {provider.me()}")
        except AidlcError as exc:
            ok = False
            print(f"  FAIL  {provider.name} via `{provider.cli}`: {exc}")
            if provider.login_hint:
                print(f"  fix   if you are not logged in yet: {provider.login_hint}")
    return 0 if ok else 1


def cmd_guide(args) -> int:
    from .guide import text
    sys.stdout.write(text(args.topic))
    return 0


def cmd_show(args) -> int:
    item = _provider().get(args.number, comments=args.comments)
    if args.json:
        print(json.dumps(item.to_dict(), indent=2))
    else:
        _print_item(item)
    return 0


def cmd_list(args) -> int:
    provider = _provider()
    items = provider.untracked() if args.untracked else provider.list(include_closed=args.all)
    if args.type:
        items = [i for i in items if i.type == core.normalize_type(args.type)]
    if args.stage:
        items = [i for i in items if i.stage == core.normalize_stage(args.stage)]
    for lbl in args.label or []:
        items = [i for i in items if lbl in i.labels]
    if args.mine:
        login = provider.me()
        items = [i for i in items if login in i.assignees]
    if args.json:
        print(json.dumps([i.to_dict() for i in items], indent=2))
    else:
        for item in items:
            print(f"{_line(item)}  ({item.stage or 'no stage'})")
    return 0


def cmd_new(args) -> int:
    provider = _provider()
    type_ = core.normalize_type(args.type)
    stage = core.normalize_stage(args.stage or ("Inbox" if type_ == "request" else "Shaping"))
    labels = [lbl for lbl in (args.label or []) if not lbl.startswith("type:")]
    item = provider.create(type_, args.title, _body(args) or "", labels)
    provider.set_stage(item.number, stage)
    print(f"#{item.number} created ({type_}, {stage}) {item.url}")
    return 0


def cmd_edit(args) -> int:
    provider = _provider()
    provider.update(args.number, title=args.title, body=_body(args),
                    add_labels=tuple(args.add_label or ()), remove_labels=tuple(args.remove_label or ()))
    print(f"#{args.number} updated")
    return 0


def cmd_comment(args) -> int:
    _provider().comment(args.number, _body(args, required=True))
    print(f"#{args.number} commented")
    return 0


def cmd_add(args) -> int:
    provider = _provider()
    for n in args.numbers:
        provider.set_stage(n, args.stage)
        print(f"#{n} -> {core.normalize_stage(args.stage)}")
    return 0


def cmd_move(args) -> int:
    _provider().set_stage(args.number, args.stage)
    print(f"#{args.number} -> {core.normalize_stage(args.stage)}")
    return 0


def cmd_claim(args) -> int:
    provider = _provider()
    item = provider.get(args.number)
    login = provider.me()
    others = [a for a in item.assignees if a != login]
    problems = []
    if item.state != "open":
        problems.append("it is closed")
    if others:
        problems.append(f"it is already claimed by {', '.join('@' + o for o in others)}")
    if item.type not in CLAIMABLE_TYPES:
        problems.append("only stories, tasks and bugs can be claimed (epics are split first)")
    if item.stage not in ("Todo", "In Progress"):
        problems.append(f"it is in '{item.stage or 'no stage'}', not 'Todo' (refine it first)")
    if "blocked" in item.labels:
        problems.append("it is labelled 'blocked'")
    if problems and not args.force:
        raise AidlcError(f"cannot claim #{args.number}: " + "; ".join(problems) + ". Use --force to override.")

    clashes = core.overlapping(provider.list(), args.number, item.areas)
    provider.update(args.number, assign_me=True)
    provider.set_stage(args.number, "In Progress")
    print(f"#{args.number} claimed by @{login} -> In Progress")
    if clashes:
        print("\nHeads-up: same area is already in flight, talk before you touch shared code:")
        for other in clashes:
            print(f"  {_line(other)}")
    if not args.no_branch:
        name = core.branch_name(args.number, item.title)
        if core.git("branch", "--list", name).strip():
            core.git("switch", name)
        else:
            core.git("switch", "-c", name)
        print(f"\nbranch: {name}  (the PR must contain '{provider.closes_ref(args.number)}')")
    return 0


def _merged_prs(provider, items: list[Item]) -> dict[int, object]:
    """In Review items whose PR is already merged: they wait for acceptance, then Done."""
    found = {}
    for item in items:
        if item.stage == "In Review" and item.state == "open":
            merged = [pr for pr in provider.pr_find(item.number) if pr.merged]
            if merged:
                found[item.number] = merged[0]
    return found


def _pr_ref(provider, pr) -> str:
    return f"MR !{pr.id}" if provider.name == "gitlab" else f"PR #{pr.id}"


def cmd_board(args) -> int:
    provider = _provider()
    items = provider.list(include_closed=args.all)
    merged = _merged_prs(provider, items)
    if args.json:
        rows = [{**i.to_dict(), "merged_pr": merged[i.number].id if i.number in merged else None}
                for i in items]
        print(json.dumps(rows, indent=2))
        return 0
    needs_po = [i for i in items if "needs-po" in i.labels and i.stage != "Done"]
    if needs_po:
        print("WAITING FOR PO")
        for item in needs_po:
            print("  " + _line(item))
        print()
    groups: dict[str, list[Item]] = {s: [] for s in [*STAGES, "(no stage)"]}
    for item in items:
        groups.setdefault(item.stage or "(no stage)", []).append(item)
    for stage, rows in groups.items():
        if not rows or (stage == "Done" and not args.all):
            continue
        print(f"{stage.upper()} ({len(rows)})")
        for item in rows:
            note = ""
            if item.number in merged:
                note = (f"  ← {_pr_ref(provider, merged[item.number])} merged: "
                        f"accept, then `aidlc move {item.number} Done`")
            print("  " + _line(item) + note)
        print()
    return 0


def cmd_overlap(args) -> int:
    provider = _provider()
    item = provider.get(args.number)
    if not item.areas:
        print(f"#{args.number} has no area:* label; add one so overlaps can be detected")
        return 0
    clashes = core.overlapping(provider.list(), args.number, item.areas)
    if not clashes:
        print(f"no other work in flight in {', '.join(sorted(item.areas))}")
    for other in clashes:
        print(_line(other))
    return 0


def cmd_ref(args) -> int:
    print(_provider().closes_ref(args.number))
    return 0


def cmd_pr_create(args) -> int:
    provider = _provider()
    branch = core.git("rev-parse", "--abbrev-ref", "HEAD").strip()
    if branch in ("main", "master", "HEAD"):
        raise AidlcError(f"you are on '{branch}'; open PRs from the item's branch")
    body = _body(args) or ""
    ref = provider.closes_ref(args.number)
    if ref not in body:
        body = f"{ref}\n\n{body}".rstrip() + "\n"
    pr = provider.pr_create(args.number, args.title, body, branch, args.base)
    provider.set_stage(args.number, "In Review")
    print(f"PR {pr.id} opened: {pr.url}\n#{args.number} -> In Review")
    return 0


def cmd_pr_find(args) -> int:
    for pr in _provider().pr_find(args.number):
        print(f"{pr.id}  {pr.state:8}  {pr.title}  {pr.url}")
    return 0


def cmd_pr_view(args) -> int:
    pr = _provider().pr_view(args.id, comments=args.comments)
    if args.json:
        print(json.dumps(pr.to_dict(), indent=2))
        return 0
    print(f"PR {pr.id} {pr.title} [{pr.state}]\n{pr.source_branch} -> {pr.target_branch}\n{pr.url}\n")
    print(pr.body.strip())
    for c in pr.comments:
        print(f"\n--- {c.get('author', '?')}\n{c.get('body', '').strip()}")
    return 0


def cmd_pr_diff(args) -> int:
    pr = _provider().pr_view(args.id)
    core.git("fetch", "origin", pr.target_branch, pr.source_branch)
    sys.stdout.write(core.git("diff", f"origin/{pr.target_branch}...origin/{pr.source_branch}"))
    return 0


def cmd_pr_comment(args) -> int:
    _provider().pr_comment(args.id, _body(args, required=True))
    print(f"PR {args.id} commented")
    return 0


def cmd_mcp(args) -> int:
    from .mcp import serve
    return serve(build_parser(), main)


# --------------------------------------------------------------------------- #
# parser
# --------------------------------------------------------------------------- #

def _text_args(p) -> None:
    p.add_argument("--body-file", help="file with Markdown text, or - for stdin")
    p.add_argument("--body", help="Markdown text inline")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="aidlc", description="AI-DLC mechanics for GitHub, GitLab and Azure DevOps.")
    p.add_argument("--version", action="version", version=f"aidlc {VERSION}")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("install", help="install or upgrade the process in a project repo")
    s.add_argument("target")
    s.add_argument("--ai-harness", dest="assistants", action="append", type=_harnesses,
                   metavar="claude|cursor|claude,cursor",
                   help="the AI assistant(s) to set up: claude, cursor, or claude,cursor (default: as last "
                        "time, else claude). Naming one removes the other's aidlc files")
    s.add_argument("--source-control", dest="provider", type=_source_control, metavar="{github,gitlab,ado}",
                   help="where the board lives (default: read from the repo's 'origin' remote)")
    # Older spellings, still accepted.
    for name in ("claude", "cursor"):
        s.add_argument(f"--{name}", dest="assistants", action="append_const", const=name, help=argparse.SUPPRESS)
    s.add_argument("--provider", type=_source_control, help=argparse.SUPPRESS)
    for name, value in (("github", "github"), ("gitlab", "gitlab"), ("azure", "azure"), ("ado", "azure")):
        s.add_argument(f"--{name}", dest="provider", action="store_const", const=value, help=argparse.SUPPRESS)
    t = s.add_mutually_exclusive_group()
    t.add_argument("--templates", dest="templates", action="store_const", const=True,
                   help="add the host's issue and PR templates (.github/, .gitlab/, .azuredevops/)")
    t.add_argument("--no-templates", dest="templates", action="store_const", const=False,
                   help="remove them again (unchanged ones). Neither: as last time, else none")
    s.add_argument("--force", action="store_true", help="also overwrite team-owned files")
    s.set_defaults(func=cmd_install)

    s = sub.add_parser("uninstall", help="remove the process from a project repo (keeps files your team changed)")
    s.add_argument("target", nargs="?", default=".")
    s.set_defaults(func=cmd_uninstall)

    s = sub.add_parser("setup", help="connect to the host: labels, board, config")
    s.add_argument("--source-control", dest="provider", type=_source_control, metavar="{github,gitlab,ado}",
                   help="where the board lives (default: read from the repo's 'origin' remote)")
    s.add_argument("--provider", type=_source_control, help=argparse.SUPPRESS)   # older spelling
    s.add_argument("--owner", help="GitHub: user or org that owns the project board")
    s.add_argument("--project", help="GitHub: existing project number · Azure: project name")
    s.add_argument("--title", help="GitHub: title for a new project board")
    s.add_argument("--host", help="GitLab: host for self-managed instances")
    s.add_argument("--org", help="Azure: organization URL, https://dev.azure.com/<org>")
    s.add_argument("--repo", help="GitHub owner/name · GitLab group/name · Azure repo name")
    s.add_argument("--user", help="Azure: your sign-in email, used for assignment")
    s.set_defaults(func=cmd_setup)

    s = sub.add_parser("doctor", help="check login, config and host access")
    s.set_defaults(func=cmd_doctor)

    s = sub.add_parser("guide", help="how to use aidlc here: an overview, or one topic. "
                                     "Start here when someone is new or asks how aidlc works")
    s.add_argument("topic", nargs="?", choices=["overview", "process", "setup", "reference", "po", "developer", "workflows"],
                   help="default: overview (roles, workflows, this repo's state, next steps)")
    s.set_defaults(func=cmd_guide)

    s = sub.add_parser("show", help="show an item")
    s.add_argument("number", type=int)
    s.add_argument("--comments", action="store_true")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_show)

    s = sub.add_parser("list", help="list items on the board")
    s.add_argument("--type", help=" | ".join(TYPES))
    s.add_argument("--stage")
    s.add_argument("--label", action="append")
    s.add_argument("--mine", action="store_true")
    s.add_argument("--all", action="store_true", help="include Done / closed")
    s.add_argument("--untracked", action="store_true",
                   help="open items on the host that are not on the board yet (put them there with `add`)")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_list)

    s = sub.add_parser("new", help="create an item and put it on the board")
    s.add_argument("--type", required=True, help=" | ".join(TYPES))
    s.add_argument("--title", required=True)
    _text_args(s)
    s.add_argument("--label", action="append", help="repeatable, e.g. area:billing, ai-draft, needs-po")
    s.add_argument("--stage", help="default: Inbox for requests, Shaping otherwise")
    s.set_defaults(func=cmd_new)

    s = sub.add_parser("edit", help="change title, description or labels")
    s.add_argument("number", type=int)
    s.add_argument("--title")
    _text_args(s)
    s.add_argument("--add-label", action="append")
    s.add_argument("--remove-label", action="append")
    s.set_defaults(func=cmd_edit)

    s = sub.add_parser("comment", help="comment on an item")
    s.add_argument("number", type=int)
    _text_args(s)
    s.set_defaults(func=cmd_comment)

    s = sub.add_parser("add", help="put existing items on the board at a stage")
    s.add_argument("numbers", type=int, nargs="+")
    s.add_argument("--stage", default="Inbox")
    s.set_defaults(func=cmd_add)

    s = sub.add_parser("move", help="move an item to another stage")
    s.add_argument("number", type=int)
    s.add_argument("stage", help=" | ".join(STAGES))
    s.set_defaults(func=cmd_move)

    s = sub.add_parser("claim", help="take a Todo item: assign you, In Progress, branch")
    s.add_argument("number", type=int)
    s.add_argument("--no-branch", action="store_true")
    s.add_argument("--force", action="store_true")
    s.set_defaults(func=cmd_claim)

    s = sub.add_parser("board", help="the board in the terminal, 'waiting for PO' first")
    s.add_argument("--all", action="store_true")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_board)

    s = sub.add_parser("overlap", help="in-flight work sharing an area:* label")
    s.add_argument("number", type=int)
    s.set_defaults(func=cmd_overlap)

    s = sub.add_parser("ref", help="print the text that links a PR to an item on this host")
    s.add_argument("number", type=int)
    s.set_defaults(func=cmd_ref)

    pr = sub.add_parser("pr", help="pull / merge requests").add_subparsers(dest="pr_cmd", required=True)
    s = pr.add_parser("create", help="open a PR from the current branch and move the item to In Review")
    s.add_argument("number", type=int)
    s.add_argument("--title", required=True)
    s.add_argument("--base", help="target branch (default: the repo default)")
    _text_args(s)
    s.set_defaults(func=cmd_pr_create)
    s = pr.add_parser("find", help="PRs that reference an item")
    s.add_argument("number", type=int)
    s.set_defaults(func=cmd_pr_find)
    s = pr.add_parser("view", help="show a PR")
    s.add_argument("id", type=int)
    s.add_argument("--comments", action="store_true")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_pr_view)
    s = pr.add_parser("diff", help="the PR's diff, via git")
    s.add_argument("id", type=int)
    s.set_defaults(func=cmd_pr_diff)
    s = pr.add_parser("comment", help="comment on a PR")
    s.add_argument("id", type=int)
    _text_args(s)
    s.set_defaults(func=cmd_pr_comment)

    s = sub.add_parser("mcp", help="serve these commands as MCP tools over stdio, for AI assistants")
    s.set_defaults(func=cmd_mcp)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except AidlcError as exc:
        print(f"aidlc: {exc}", file=sys.stderr)
        return 2
