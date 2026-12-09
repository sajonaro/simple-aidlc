# Reference

Lookup tables. To get started, see [setup.md](setup.md).

![The developer's AI agent follows the workflows, reads and writes knowledge/, and runs the aidlc CLI, which talks to GitHub, GitLab or Azure DevOps; the PO uses the host's web UI](img/aidlc-hosts.svg)

## Commands

`.aidlc/bin/aidlc <command>`; every command takes `--help`. Assistants get the
same commands as `aidlc_*` MCP tools.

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
| `--claude` · `--cursor` | install the workflows and MCP entry only for these assistants (default: both). Naming one removes the other's aidlc files; upgrades without these flags keep the last choice |
| `--no-templates` | skip the host's issue and PR templates (`.github/`, `.gitlab/`, `.azuredevops/`); on an upgrade, unchanged ones are removed. Remembered like `--claude` |
| `--force` | on install, also overwrite your team's files |
| `AIDLC_REF=v0.7.0` | install a given tag or branch (default: `main`) |
| `GH_TOKEN` · `GITLAB_TOKEN` · `AZURE_DEVOPS_EXT_PAT` | log in with a token instead of `auth login` (`GH_TOKEN` is also needed to install while aidlc's repo is private) |
| `AIDLC_HOSTS="github gitlab"` | put several host CLIs in the image |
| `AIDLC_NATIVE=1` | skip Docker, use local Python 3.9+ |

Installer options go after `sh -s --`, e.g. `sh -s -- --claude --gitlab`. From a clone of aidlc:
`bin/aidlc install ../my-product`.

## What's in your repo

**Refreshed by aidlc on every upgrade:** `docs/aidlc/` (these docs), `.aidlc/`
(launcher, code, Dockerfile, workflows), `.claude/skills/aidlc-*` and
`.cursor/commands/aidlc-*` (the workflows for Claude Code and Cursor, each only
if chosen), the aidlc block in `AGENTS.md`, and the `aidlc` entry in
`.mcp.json` (Claude Code) and `.cursor/mcp.json` (Cursor).

**Yours, never overwritten** (unless `--force`): `knowledge/`, `inbox/`, the
request and PR templates in `.github/`, `.gitlab/` or `.azuredevops/`,
`.aidlc/config.json`, and everything else in `AGENTS.md`, `CLAUDE.md` and the
MCP files.

**On uninstall:** everything in the first group goes. From the second, files
still unchanged go and the rest stay: unchanged since install (recorded in
`.aidlc/installed.json`) or identical to aidlc's current template.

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
