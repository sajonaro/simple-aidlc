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

## Start here

**Your repo doesn't have aidlc yet?** One person does this, once per project.
You need Docker. In the root of the repo:

```bash
curl -fsSL https://raw.githubusercontent.com/sajonaro/simple-aidlc/main/install.sh | sh
```

Then open the repo in your AI assistant and say **"teach me aidlc"**. It
connects the board and fills in `knowledge/` with you. By hand:
[setup.md](docs/setup.md).

**Your repo already has aidlc** (you joined a team)? There's nothing to
install apart from Docker. Open the repo in your AI assistant and say
**"teach me aidlc"**, or read your guide:

- Product Owner: [po-guide.md](docs/po-guide.md), browser only
- Developer or reviewer: [developer-guide.md](docs/developer-guide.md)

The rules everyone shares are in [process.md](docs/process.md). Every option
and command is in [reference.md](docs/reference.md). In a product repo, these
docs are in `docs/aidlc/`.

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
