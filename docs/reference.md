# Reference

The details behind [setup.md](setup.md): installer options, what aidlc puts in
your repo, how Docker is used, the CLI, and how each host stores the board.

## How it fits together

![The developer's AI agent follows the workflows, reads and writes knowledge/, and runs the aidlc CLI, which talks to GitHub, GitLab or Azure DevOps; the PO uses the host's web UI](img/aidlc-hosts.svg)

## Installer options

```bash
curl -fsSL https://raw.githubusercontent.com/sajonaro/simple-aidlc/main/install.sh | sh -s -- [path] [--provider P] [--force]
```

| Option | Effect |
|---|---|
| `path` | install into another folder (default: the current one) |
| `--provider github\|gitlab\|azure` | override the host detected from the `origin` remote |
| `--force` | also overwrite team-owned files (templates, `knowledge/`, `inbox/`) |
| `AIDLC_REF=v0.5.0` | install a tag or branch (default: `main`) |
| `GH_TOKEN=…` | needed while the aidlc repo is private |

From a clone of aidlc: `bin/aidlc install ../my-product`.

Logging in with a token instead of `auth login`: set `GH_TOKEN`,
`GITLAB_TOKEN` or `AZURE_DEVOPS_EXT_PAT`. aidlc passes it into the container.

## What lands in the product repo

| Path | What | Owned by |
|---|---|---|
| `docs/aidlc/` | the process and the guides, for people | aidlc (refreshed on upgrade) |
| `AGENTS.md`, `CLAUDE.md` | instructions for AI assistants (Claude Code, Codex, Cursor read them from the root) | the aidlc block is refreshed, the rest is yours |
| `knowledge/` | product, glossary, domain, architecture, `decisions/` | your team |
| `inbox/` | drop zone for PRDs and notes | your team |
| `.github/` · `.gitlab/` · `.azuredevops/` | request, bug and story forms, PR template | your team |
| `.aidlc/` | machinery: launcher, code, Dockerfile, skills, `config.json` | aidlc (config: yours) |
| `.claude/skills/aidlc-*`, `.cursor/commands/aidlc-*` | the workflows for Claude Code and Cursor | aidlc |
| `.mcp.json`, `.cursor/mcp.json` | the `aidlc` MCP server (other servers in them are kept) | the `aidlc` entry is aidlc's |

Upgrading refreshes aidlc's files and never overwrites your team's files unless
you pass `--force`.

## How Docker is used

`.aidlc/bin/aidlc` is a small `sh` script. It builds a toolbox image from
`.aidlc/docker/Dockerfile` (Python, git and your host's CLI) on first use, in
under a minute (a few minutes for Azure DevOps), and runs each command in a
throwaway container:

- the repo is mounted at its own path, and the container runs as your user, so
  the files and branches it creates are yours;
- your host login (`~/.config/gh`, `~/.config/glab-cli` or `~/.azure`),
  `~/.gitconfig` and host tokens from the environment are passed in;
- aidlc's code is mounted, not baked in, so upgrades don't need a rebuild.

| Setting | Effect |
|---|---|
| `AIDLC_HOSTS="github gitlab"` | put several host CLIs in the image |
| `AIDLC_NATIVE=1` | skip Docker, use local Python 3.9+ |

Works on Linux and macOS, and on Windows inside WSL or Git Bash. Paths with
spaces are not supported yet.

## CLI

`.aidlc/bin/aidlc <command>`. Every command takes `--help`. Assistants get the
same commands as `aidlc_*` MCP tools.

| Command | Does |
|---|---|
| `guide [topic]` | how to use aidlc here: overview with this repo's state, or `process`, `setup`, `reference`, `po`, `developer`, `workflows` |
| `install <path> [--provider P] [--force]` | install or upgrade aidlc in a repo |
| `setup` · `doctor` | connect to the host · check login, config and access |
| `board [--all]` · `list [--type] [--stage] [--label] [--mine]` | see the board |
| `list --untracked` | open items on the host that aren't on the board yet |
| `show <n> [--comments]` | one item |
| `new --type T --title X` · `edit <n>` · `comment <n>` | create and change items |
| `move <n> <stage>` · `add <n>... [--stage S]` | move items between stages |
| `claim <n>` | take a Todo item: assign, In Progress, branch |
| `overlap <n>` | in-flight work in the same `area:*` |
| `pr create <n> --title X` | open the linked PR; item → In Review |
| `pr find <n>` · `pr view <id>` · `pr diff <id>` · `pr comment <id>` | review helpers |
| `mcp` | serve these commands as MCP tools over stdio (not `install`/`setup`) |
| `exec <cmd>` · `image` | run a tool from the image · build the image now |

Stages: `Inbox`, `Shaping`, `Todo`, `In Progress`, `In Review`, `Done`.
Item types: `request`, `epic`, `story`, `task`, `bug`.

## How hosts store the board

| | GitHub | GitLab | Azure DevOps |
|---|---|---|---|
| Items | Issues | Issues | Work items |
| Stage | Project field `Stage` | Scoped label `stage::<Stage>` | Tag `stage:<Stage>` + mapped State |
| Labels | Labels | Labels | Tags |
| PO request form | Issue form | Issue template | New work item, tags `aidlc` + `stage:Inbox` |
| PR linked to item by | `Closes #n` | `Closes #n` | Linked work item |
| Host CLI in the image | `gh` | `glab` | `az` + azure-devops extension |
