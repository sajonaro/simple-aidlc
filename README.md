# aidlc

A small, AI-native delivery process for teams who build with AI agents and
want it to feel like **one project**, not a group of vibe-coders stepping on
each other's toes. The Product Owner takes part fully, without touching git.

- **Backlog and dashboard:** the board of whichever host the project lives on:
  **GitHub**, **GitLab** or **Azure DevOps**. Nothing extra to host.
- **Product knowledge:** `knowledge/` in the product repo, plain Markdown.
- **Workflows:** six assistant-neutral skills. Claude Code is the default;
  Cursor, Codex and any agent that reads `AGENTS.md` work too.
- **Mechanics:** one CLI, `aidlc` (Python standard library), the same commands
  on every host.

Read [PROCESS.md](PROCESS.md) for the process itself: stages, gates, roles and
the rules that keep people from colliding.

![How work moves: the PO and the team hand work across six board stages, with Definition of Ready and Definition of Done as gates](img/aidlc-flow.svg)

## How it fits together

![The developer's AI agent follows the workflows, reads and writes knowledge/, and runs the aidlc CLI, which talks to GitHub, GitLab or Azure DevOps; the PO uses the host's web UI](img/aidlc-hosts.svg)

Agents never call `gh`, `glab` or `az` themselves. Every skill goes through
`aidlc`, so one set of skills behaves the same on all three hosts.

| | GitHub | GitLab | Azure DevOps |
|---|---|---|---|
| Items | Issues | Issues | Work items |
| Board column = stage | Project field `Stage` | Scoped label `stage::<Stage>` | Tag `stage:<Stage>` + mapped State |
| Labels | Labels | Labels | Tags (type = work item type) |
| Needs | [`gh`](https://cli.github.com) | [`glab`](https://gitlab.com/gitlab-org/cli) | [`az`](https://learn.microsoft.com/cli/azure/) + `az extension add -n azure-devops` |

## Install into a project

Requirements: Python 3.9+, git, and the host's CLI, logged in.

```bash
# from this repo, once per project repo (host is detected from its 'origin' remote)
bin/aidlc install ../my-product

cd ../my-product
.aidlc/bin/aidlc setup         # labels / board / stage field, writes .aidlc/config.json
.aidlc/bin/aidlc doctor        # checks login, config and access
git add -A && git commit -m "Adopt aidlc"
```

Per host:

| Host | Login | Setup | Manual steps afterwards |
|---|---|---|---|
| GitHub | `gh auth login` then `gh auth refresh -s project` | `aidlc setup --owner <user-or-org>` | Board view: **Column by → Stage**. Workflows: **Auto-add to project**. |
| GitLab | `glab auth login` (add `--hostname` for self-managed) | `aidlc setup` | None. Board **aidlc** gets one list per stage; Done is the Closed list. |
| Azure DevOps | `az login` (or `az devops login` with a PAT) | `aidlc setup --user <your-email>` | Check `work_item_types` / `states` in `.aidlc/config.json` match your process (defaults: Agile). |

`install` is safe to re-run to upgrade. It refreshes framework files
(`.aidlc/`, `.claude/skills/aidlc-*`, `.cursor/commands/aidlc-*`, the aidlc
block in `AGENTS.md`) and never overwrites team files (`knowledge/`, host
templates, `inbox/`) unless you pass `--force`.

## What lands in the project

| Path | What | Owned by |
|---|---|---|
| `AGENTS.md` | aidlc block: rules and workflow index, for any agent | framework block, rest is yours |
| `CLAUDE.md` | imports `AGENTS.md` | yours |
| `.aidlc/` | `PROCESS.md`, `img/`, `skills/`, the CLI (`bin/`, `lib/`), `config.json` | framework (config: yours) |
| `.claude/skills/aidlc-*/` | the workflows as Claude Code skills | framework |
| `.cursor/commands/aidlc-*.md` | the workflows as Cursor commands | framework |
| `.github/` · `.gitlab/` · `.azuredevops/` | request/bug/story forms and the PR template, for the detected host | yours |
| `knowledge/` | product, glossary, domain, architecture, `decisions/` | yours |
| `inbox/` | drop zone for PRDs and notes | yours |

## CLI

| Command | Does |
|---|---|
| `install <path> [--provider P] [--force]` | install or upgrade the process in a repo |
| `setup [--provider P] ...` | labels, board, stage field, `.aidlc/config.json` |
| `doctor` | login, config, host access |
| `board [--all] [--json]` | the board in the terminal, "waiting for PO" first |
| `list [--type T] [--stage S] [--label L] [--mine]` | filtered list |
| `show <n> [--comments]` | one item |
| `new --type T --title X [--body-file F] [--label L]... [--stage S]` | create an item on the board |
| `edit <n> [--title] [--body-file] [--add-label] [--remove-label]` | change an item |
| `comment <n> --body-file F` | comment on an item |
| `move <n> <stage>` · `add <n>... [--stage S]` | stage moves |
| `claim <n>` | checks Ready and unowned, assigns you, In Progress, creates the branch |
| `overlap <n>` | in-flight work sharing an `area:*` label |
| `pr create <n> --title X` | open a PR/MR from the current branch, linked; item → In Review |
| `pr find <n>` · `pr view <id>` · `pr diff <id>` · `pr comment <id>` | review helpers |

Stages: `Inbox`, `Shaping`, `Ready`, `In Progress`, `In Review`, `Done`.
Types: `request`, `epic`, `story`, `task`, `bug`.

## Develop

```bash
python3 -m unittest discover -s tests -t .
```

The host adapters live in `lib/aidlc_cli/providers/`. Tests stub the shell, so
they run offline; check a real host with `aidlc doctor` in a test repo.
