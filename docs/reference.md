# Reference

Lookup tables. To get started, see [setup.md](setup.md).

![The developer's AI agent follows the workflows, reads and writes .aidlc/knowledge/, and runs the aidlc CLI, which talks to GitHub, GitLab or Azure DevOps; the PO uses the host's web UI](img/aidlc-hosts.svg)

## Commands

`.aidlc/bin/aidlc <command>`; every command takes `--help`. Assistants run it
from the shell; Claude Code is allowed to without asking (`.claude/settings.json`). To get the same commands as `aidlc_*` MCP tools instead, add the
server for yourself (it is kept outside the repo):
`claude mcp add aidlc -- sh .aidlc/bin/aidlc mcp`.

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

| Setting | Effect |
|---|---|
| `install.sh` / `uninstall.sh` argument `path` | install into, or remove from, another folder (default: current) |
| `--github` · `--gitlab` · `--azure` (or `--provider X`) | override the host detected from `origin` |
| `--claude` · `--cursor` | which assistants get aidlc's workflows (default: Claude Code only). Naming one removes the other's aidlc files |
| `--templates` · `--no-templates` | add the host's issue and PR templates (`.github/`, `.gitlab/` or `.azuredevops/`, the only files a host reads at the repo root), or remove the unchanged ones again (default: none). Without them the PO adds the request labels by hand ([po-guide.md](po-guide.md)) |
| `--force` | on install, also overwrite your team's files |
| `AIDLC_REF=v0.8.1` | install a given tag or branch (default: `main`) |
| `GH_TOKEN` · `GITLAB_TOKEN` · `AZURE_DEVOPS_EXT_PAT` | log in with a token instead of `auth login` (`GH_TOKEN` is also needed to install while aidlc's repo is private) |
| `AIDLC_HOSTS="github gitlab"` | put several host CLIs in the image |
| `AIDLC_NATIVE=1` | skip Docker, use local Python 3.9+ |

Installer options go after `sh -s --`, e.g. `sh -s -- --cursor --templates`.
An upgrade without them keeps the last choice. From a clone of aidlc:
`bin/aidlc install ../my-product`.

## What's in your repo

Everything is in `.aidlc/`. Outside it go only the files a tool reads at a fixed
path, and only for what you chose:

| Path | What | When |
|---|---|---|
| `.aidlc/` | launcher, code, Dockerfile, workflows (`skills/`), these docs (`docs/`), `AGENTS.md` (the rules for assistants) | always; replaced on every upgrade |
| `.aidlc/knowledge/`, `.aidlc/inbox/` | the product's memory, material to digest | created once, then yours |
| `.aidlc/config.json` | the board's settings | written by `aidlc setup` |
| `.claude/skills/aidlc-*`, `.claude/CLAUDE.md`, `.claude/settings.json` | the workflows as `/commands`; one line importing `.aidlc/AGENTS.md`; permission for Claude to run `.aidlc/bin/aidlc` without asking, except `exec`, `setup`, `install` and `uninstall` (the rest of both files is yours) | Claude Code |
| `.cursor/commands/aidlc-*`, `.cursor/rules/aidlc.mdc` | the workflows as commands; the rules | `--cursor` |
| `.github/`, `.gitlab/` or `.azuredevops/` | issue and PR templates | `--templates` |

**Upgrading from before 0.8**, when aidlc lived at the repo root: the install
moves `knowledge/` and `inbox/` into `.aidlc/` as they are, and removes
`docs/aidlc/`, the aidlc block in `AGENTS.md` (and the file, if nothing else is
in it, with its import in `CLAUDE.md`) and aidlc's entries in `.mcp.json` and
`.cursor/mcp.json`. Commit the move.

**On uninstall:** aidlc's files go, including `.aidlc/config.json`. The team's
files (`.aidlc/knowledge/`, `.aidlc/inbox/`, the templates) go only while
unchanged since install, or identical to aidlc's template; the rest stay.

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
