# Reference

Lookup tables. To get started, see [setup.md](setup.md).

![The developer's AI agent follows the workflows, reads and writes docs/knowledge/, and runs the aidlc CLI, which talks to GitHub, GitLab or Azure DevOps; the PO uses the host's web UI](img/aidlc-hosts.svg)

## Commands

`.aidlc/bin/aidlc <command>`; every command takes `--help`. Assistants run it
from the shell; Claude Code may without asking (`.claude/settings.local.json`).
For the same commands as `aidlc_*` MCP tools instead, add the server for
yourself (kept outside the repo): `claude mcp add aidlc -- sh .aidlc/bin/aidlc mcp`.

| To | Command |
|---|---|
| learn, check | `guide [topic]` · `doctor` |
| see the board | `board` · `list [--mine] [--stage S] [--label L] [--type T]` · `show <n> --comments` |
| find work not on the board | `list --untracked` |
| create and change items | `new --type T --title X` · `edit <n>` · `comment <n>` |
| move items | `move <n> <stage>` · `add <n>... --stage S` |
| build | `claim <n>` · `overlap <n>` · `pr create <n> --title X` |
| review | `pr find <n>` · `pr view <id>` · `pr diff <id>` · `pr comment <id>` |
| set up, upgrade, remove | `install <path>` · `setup` · `uninstall [path]` |
| tools | `exec <cmd>` (run `gh`, `glab`, `az`, `git` from the image) · `image` · `mcp` |

Stages: `Inbox`, `Shaping`, `Todo`, `In Progress`, `In Review`, `Done`.
Types: `request`, `epic`, `story`, `task`, `bug`. Guide topics: `process`,
`setup`, `reference`, `po`, `developer`, `workflows`.

## Settings

`sh install.sh --help` prints the two knobs with examples.

| Setting | Effect |
|---|---|
| `--ai-harness claude\|cursor\|claude,cursor` | which AI assistant gets aidlc's workflows (default: `claude`). Naming one removes the other's aidlc files. Each developer picks their own |
| `--source-control github\|gitlab\|ado` | where the board lives; `ado` is Azure DevOps (default: read from the `origin` remote) |
| `install.sh` / `uninstall.sh` argument `path` | install into, or remove from, another folder (default: current) |
| `--templates` · `--no-templates` | add the host's issue and PR templates (`.github/`, `.gitlab/` or `.azuredevops/`, the only files a host reads at the repo root), or remove the unchanged ones again (default: none). Without them the PO adds the request labels by hand ([po-guide.md](po-guide.md)) |
| `--force` | on install, also overwrite your team's files |
| `AIDLC_REF=v0.11.10` | install a given tag or branch (default: `main`) |
| `GH_TOKEN` · `GITLAB_TOKEN` · `AZURE_DEVOPS_EXT_PAT` | log in with a token instead of `auth login` (`GH_TOKEN` is also needed to install while aidlc's repo is private) |
| `AIDLC_HOSTS="github gitlab"` | put several host CLIs in the image |
| `AIDLC_NATIVE=1` | skip Docker, use local Python 3.9+ |

Options go after the script: `sh install.sh --ai-harness cursor --templates`.
An upgrade without them keeps this clone's last choice. The script deletes
itself after a successful run. From a clone of aidlc:
`bin/aidlc install ../my-product`.

## What's in your repo

Only your project's content is committed: `docs/knowledge/` and `docs/inbox/`.
Everything else aidlc writes is a dot-file that stays out of git. The install
lists them in `.git/info/exclude`, git's ignore list for your clone alone, so no
committed file (not even `.gitignore`) changes. So each developer, once after
cloning, runs the install line and `aidlc setup`, which finds the team's board
(the first run creates it). The PO needs nothing.

| Path | What | In git | When |
|---|---|---|---|
| `docs/knowledge/`, `docs/inbox/` | the product's memory, material to digest | yes | created once, then yours (files nobody edited follow aidlc's template on upgrade) |
| `.github/`, `.gitlab/` or `.azuredevops/` | issue and PR templates (hosts only read them from git) | yes | `--templates` |
| `.aidlc/` | launcher, code, Dockerfile, workflows (`skills/`), these docs (`docs/`), `AGENTS.md` (the rules for assistants), `config.json` (the board, from `setup`), `installed.json` (your install choices) | no | always; replaced on every install |
| `.claude/skills/aidlc-*` | the workflows as `/commands` | no | `--ai-harness claude` (default) |
| `.claude/CLAUDE.md` | one line importing `.aidlc/AGENTS.md` | no | `--ai-harness claude` (default) |
| `.claude/settings.local.json` | permission to run `.aidlc/bin/aidlc` without asking, except `exec`, `setup`, `install` and `uninstall` | no | `--ai-harness claude` (default) |
| `.cursor/commands/aidlc-*`, `.cursor/rules/aidlc.mdc` | the workflows as commands; the rules | no | `--ai-harness cursor` |

A file in these places that git already tracks stays tracked: ignore rules only
apply to new files. Azure DevOps: a change to `work_item_types` or `states` in
`.aidlc/config.json` is per clone, so each developer makes it.

**Upgrading from an older layout:** the install moves `knowledge/` and `inbox/`
to `docs/` as they are, from `.aidlc/` (0.8) or the repo root (before 0.8).
From before 0.8 it also removes `docs/aidlc/`, the aidlc block in `AGENTS.md`
(and the file, if nothing else is in it, with its import in `CLAUDE.md`) and
aidlc's entries in `.mcp.json` and `.cursor/mcp.json`. It also takes out the
ignore rules earlier versions wrote (in `.gitignore`, `.aidlc/` and
`.claude/skills/`) and moves the permission rules from `.claude/settings.json`
to `.claude/settings.local.json`. If aidlc's files were committed, it prints
the command to stop tracking them. Commit the result.

**On uninstall** (`sh uninstall.sh`, downloaded like `install.sh`): `.aidlc/`
goes, including `config.json`, and so do aidlc's files in `.claude/` and
`.cursor/` and its section in `.git/info/exclude`. The team's files
(`docs/knowledge/`, `docs/inbox/`, the templates) go only while unchanged since
install, or identical to aidlc's template; the rest stay.

## Docker

The first command builds a small image (Python, git, your host's CLI) and every
command then runs in a throwaway container: as your user, on your repo, with
your existing host login and `~/.gitconfig`. Rebuilt only when
`.aidlc/docker/Dockerfile` changes. Linux, macOS, and Windows via WSL or Git
Bash; paths with spaces aren't supported yet.

## How each host stores the board

| | GitHub | GitLab | Azure DevOps |
|---|---|---|---|
| Items | Issues | Issues | Work items |
| Stage | Project field `Stage` | Scoped label `stage::<Stage>` | Tag `stage:<Stage>` + mapped State |
| Labels | Labels | Labels | Tags |
| PO request form | Issue form | Issue template | New work item, tags `aidlc` + `stage:Inbox` |
| PR linked to item by | `Closes #n` | `Closes #n` | Linked work item |
| CLI in the image | `gh` | `glab` | `az` + azure-devops extension |

GitLab works on every plan, Free included: when aidlc moves an issue it removes
the other `stage::` labels itself, so an issue is never in two columns. `aidlc move <n>
Done` closes the issue, and a move to another stage reopens it. An issue closed
another way (GitLab's "Auto-close referenced issues" on merge, the board's Closed
list) counts as Done, and aidlc sets `stage::Done` the next time it reads it. So the
auto-close setting can be on (merge = Done) or off (Done when you say so).
