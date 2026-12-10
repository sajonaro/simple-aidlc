"""MCP server: the aidlc commands as tools, over stdio (JSON-RPC 2.0, one message per line).

Standard library only. The tools are generated from the CLI's argparse parser, and a call
runs the same `main()` the terminal uses, so the CLI and the tools cannot drift apart.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import sys

from . import VERSION

PROTOCOL_VERSION = "2025-06-18"

# Commands that are not tools: `install` runs from the framework repo, `setup` is a one-off
# admin step a human should run, and `mcp` is this server.
SKIP = {"install", "uninstall", "setup", "mcp"}
# Options that make no sense over MCP: `--body-file -` would read the server's own stdin.
SKIP_OPTIONS = {"body_file", "help", "version"}
READ_ONLY = {"guide", "doctor", "show", "list", "board", "overlap", "ref", "pr_find", "pr_view", "pr_diff"}

INSTRUCTIONS = (
    "aidlc moves work on the team's board (GitHub, GitLab or Azure DevOps) through the stages "
    "Inbox, Shaping, Todo, In Progress, In Review, Done. When someone is new, asks how aidlc works or "
    "what to do next, call aidlc_guide first (no topic gives an overview with this repo's state), then "
    "follow the aidlc-guide workflow to teach them. Read .aidlc/docs/process.md before shaping or "
    "building. Start coding only on a Todo item claimed with aidlc_claim. Use these tools rather than "
    "gh, glab or az. Text bodies are Markdown, given in the 'body' argument."
)

PROMPTS = [{
    "name": "teach",
    "description": "Teach me how to use aidlc in this repo, for my role, with a first hands-on step.",
    "arguments": [{"name": "role", "required": False,
                   "description": "po, developer, reviewer or setup (asked if left out)"}],
}]


def get_prompt(name: str, arguments: dict) -> dict:
    if name != "teach":
        raise KeyError(name)
    role = (arguments or {}).get("role")
    ask = f"My role: {role}." if role else "Ask me my role first (PO, developer, reviewer, or setting aidlc up)."
    return {
        "description": PROMPTS[0]["description"],
        "messages": [{"role": "user", "content": {"type": "text", "text": (
            "Teach me how to use aidlc in this repo. Call the aidlc_guide tool for the overview, then "
            "follow the aidlc-guide workflow (.aidlc/skills/aidlc-guide/SKILL.md): short steps, grounded "
            f"in the docs and this repo's real state, ending with one concrete thing for me to do. {ask}")}}],
    }


# --------------------------------------------------------------------------- #
# tools from the parser
# --------------------------------------------------------------------------- #

def _subcommands(parser: argparse.ArgumentParser, prefix: tuple[str, ...] = ()):
    """Yield (path, subparser, help) for every leaf command, e.g. (('pr', 'create'), ...)."""
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            helps = {a.dest: a.help for a in action._choices_actions}
            for name, sub in action.choices.items():
                path = prefix + (name,)
                if any(isinstance(a, argparse._SubParsersAction) for a in sub._actions):
                    yield from _subcommands(sub, path)
                else:
                    yield path, sub, helps.get(name) or ""


def _schema(action: argparse.Action) -> dict:
    if isinstance(action, (argparse._StoreTrueAction,)):
        s = {"type": "boolean"}
    elif isinstance(action, argparse._AppendAction) or action.nargs in ("+", "*"):
        item = {"type": "integer"} if action.type is int else {"type": "string"}
        s = {"type": "array", "items": item}
    elif action.type is int:
        s = {"type": "integer"}
    else:
        s = {"type": "string"}
    if action.choices:
        (s["items"] if s["type"] == "array" else s)["enum"] = list(action.choices)
    if action.help:
        s["description"] = action.help
    return s


def _tool(path, sub, help_text) -> dict:
    props, required = {}, []
    for a in sub._actions:
        if a.dest in SKIP_OPTIONS or isinstance(a, argparse._HelpAction):
            continue
        props[a.dest] = _schema(a)
        if not a.option_strings and a.nargs != "*":
            required.append(a.dest)
        elif getattr(a, "required", False):
            required.append(a.dest)
    name = "_".join(path)
    tool = {
        "name": "aidlc_" + name.replace("-", "_"),
        "description": help_text or name,
        "inputSchema": {"type": "object", "properties": props, "required": required,
                        "additionalProperties": False},
    }
    if name in READ_ONLY:
        tool["annotations"] = {"readOnlyHint": True}
    return tool


def tools(parser: argparse.ArgumentParser) -> tuple[list[dict], dict]:
    """The tool list, and a map from tool name to (command path, subparser)."""
    out, index = [], {}
    for path, sub, help_text in _subcommands(parser):
        if path[0] in SKIP:
            continue
        t = _tool(path, sub, help_text)
        out.append(t)
        index[t["name"]] = (path, sub)
    return out, index


def argv_for(path, sub, arguments: dict) -> list[str]:
    """Turn tool arguments back into the argv the CLI parses."""
    known = {a.dest: a for a in sub._actions if a.dest not in SKIP_OPTIONS}
    unknown = set(arguments) - set(known)
    if unknown:
        raise ValueError(f"unknown argument(s): {', '.join(sorted(unknown))}")
    argv, positionals = list(path), []
    for a in sub._actions:
        if a.dest not in arguments or a.dest in SKIP_OPTIONS:
            continue
        value = arguments[a.dest]
        values = value if isinstance(value, list) else [value]
        if not a.option_strings:
            positionals.extend(str(v) for v in values)
        elif isinstance(a, argparse._StoreTrueAction):
            if value:
                argv.append(a.option_strings[-1])
        else:
            for v in values:
                argv += [a.option_strings[-1], str(v)]
    return argv + ["--"] + positionals if positionals else argv


# --------------------------------------------------------------------------- #
# server
# --------------------------------------------------------------------------- #

def call_tool(main, index, name: str, arguments: dict) -> dict:
    if name not in index:
        return {"content": [{"type": "text", "text": f"unknown tool: {name}"}], "isError": True}
    path, sub = index[name]
    try:
        argv = argv_for(path, sub, arguments or {})
    except ValueError as exc:
        return {"content": [{"type": "text", "text": str(exc)}], "isError": True}
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(argv)
        except SystemExit as exc:  # argparse rejects bad arguments this way
            code = exc.code if isinstance(exc.code, int) else 2
        except Exception as exc:  # never let one call kill the server
            print(f"aidlc: {type(exc).__name__}: {exc}", file=sys.stderr)
            code = 1
    text = (out.getvalue() + err.getvalue()).strip() or ("done" if code == 0 else f"failed (exit {code})")
    return {"content": [{"type": "text", "text": text}], "isError": code != 0}


def handle(message: dict, main, tool_list, index) -> dict | None:
    """Answer one JSON-RPC message; None for notifications."""
    method, msg_id = message.get("method"), message.get("id")
    if msg_id is None:
        return None
    params = message.get("params") or {}
    if method == "initialize":
        result = {
            "protocolVersion": params.get("protocolVersion") or PROTOCOL_VERSION,
            "capabilities": {"tools": {"listChanged": False}, "prompts": {"listChanged": False}},
            "serverInfo": {"name": "aidlc", "version": VERSION},
            "instructions": INSTRUCTIONS,
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": tool_list}
    elif method == "tools/call":
        result = call_tool(main, index, params.get("name", ""), params.get("arguments") or {})
    elif method == "prompts/list":
        result = {"prompts": PROMPTS}
    elif method == "prompts/get":
        try:
            result = get_prompt(params.get("name", ""), params.get("arguments") or {})
        except KeyError:
            return {"jsonrpc": "2.0", "id": msg_id,
                    "error": {"code": -32602, "message": f"unknown prompt: {params.get('name')}"}}
    else:
        return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": f"method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": msg_id, "result": result}


def serve(parser: argparse.ArgumentParser, main, stdin=None, stdout=None) -> int:
    stdin, stdout = stdin or sys.stdin, stdout or sys.stdout
    tool_list, index = tools(parser)
    for line in stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        else:
            reply = handle(message, main, tool_list, index)
        if reply is not None:
            stdout.write(json.dumps(reply) + "\n")
            stdout.flush()
    return 0
