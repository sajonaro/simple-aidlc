# aidlc

A small delivery process for teams that build with AI agents. It keeps several
people (each with their own agent) working as **one project**, and lets the
Product Owner take full part without ever touching git.

- **Board:** the issue board of your host: GitHub, GitLab or Azure DevOps.
- **Product knowledge:** `knowledge/` in the repo, plain Markdown.
- **Workflows:** eight skills any AI assistant can follow (Claude Code, Cursor,
  Codex, …).
- **Mechanics:** one CLI, `aidlc`, running in Docker (nothing else to
  install), with the same commands on every host and as MCP tools.

![How work moves: the PO and the team hand work across six board stages, with Definition of Ready and Definition of Done as gates](docs/img/aidlc-flow.svg)

## Documentation

Everything for people is in [`docs/`](docs/). It's installed into each product
repo as `docs/aidlc/`.

| Read | If you are… |
|---|---|
| [process.md](docs/process.md) | anyone: stages, roles, Definition of Ready and Done, team rules |
| [setup.md](docs/setup.md) | adopting aidlc in a product repo (two steps) |
| [po-guide.md](docs/po-guide.md) | the Product Owner: browser only, with a picture of the board |
| [developer-guide.md](docs/developer-guide.md) | a developer or reviewer, with or without an AI assistant |
| [reference.md](docs/reference.md) | looking up installer options, files, Docker, the CLI |

## Workflows

Each one is a Markdown file an AI assistant follows: a `/command` in Claude
Code, a command in Cursor, or "follow `.aidlc/skills/<name>/SKILL.md`" for any
other assistant.

| Workflow | When |
|---|---|
| `aidlc-guide` | "teach me aidlc": learn your part, hands-on |
| `aidlc-adopt` | once, when aidlc arrives in a project that already has code and issues |
| `aidlc-intake` | a request, PRD or notes arrive: draft stories |
| `aidlc-refine` | make a story ready for Todo, apply the PO's answers |
| `aidlc-plan` | plan a story and pick the minimal context for the build |
| `aidlc-build` | build a Todo item test-first and open the PR |
| `aidlc-review` | review a PR against its acceptance criteria |
| `aidlc-status` | the weekly plain-language status for the PO |

## Quick start

Needs Docker. In the root of your product repo:

```bash
curl -fsSL https://raw.githubusercontent.com/sajonaro/simple-aidlc/main/install.sh | sh
```

Then ask your AI assistant **"teach me aidlc"** (or run `/aidlc-guide` in
Claude Code). It checks what's set up, walks you through the rest for your
role, and gets you to a first real step. Doing it by hand:
[setup.md](docs/setup.md). Run the same line again to upgrade.

## This repository

| Path | What |
|---|---|
| `docs/` | the process and guides, for people |
| `AGENTS.md`, `CLAUDE.md` | instructions for AI assistants working **on aidlc itself** |
| `install.sh` | the one-line installer (downloads aidlc, runs `bin/aidlc install`) |
| `bin/aidlc`, `docker/` | the launcher and the toolbox image |
| `lib/aidlc_cli/` | the CLI, host adapters and MCP server (Python, standard library only) |
| `skills/` | the eight workflows assistants follow |
| `templates/` | files copied into product repos (`knowledge/`, `inbox/`, host forms, the `AGENTS.md` block) |
| `tests/` | `bin/aidlc exec python3 -m unittest discover -s tests -t .` (runs offline) |
