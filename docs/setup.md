# Setup guide

For whoever adopts aidlc in a product repo, and the reference for what it
installs and how it runs.

## Requirements

**Docker**, nothing else. aidlc runs in a container that brings its own Python,
git and host CLI (`gh`, `glab` or `az`). The image is built on first use, in
under a minute (a few minutes for Azure DevOps).

## Install into a product repo

1. **Install.** In the root of the product repo:
   ```bash
   curl -fsSL https://raw.githubusercontent.com/sajonaro/simple-aidlc/main/install.sh | sh
   ```
   The host is detected from the repo's `origin` remote. Options go after
   `sh -s --` (`--provider gitlab`, `--force`, or a path). Pin a version with
   `AIDLC_REF=v0.3.0`. While the aidlc repo is private, set `GH_TOKEN` to a
   token that can read it.

   From a clone of aidlc instead: `bin/aidlc install ../my-product`.

   **The easy way from here:** open the repo in your AI assistant and ask
   "teach me aidlc" (`/aidlc-guide` in Claude Code). It checks what's done and
   walks you through the steps below.
2. **Log in to your host** through the container. If you already use `gh`,
   `glab` or `az` on this machine, that login is reused, so skip this step.

   | Host | Login |
   |---|---|
   | GitHub | `.aidlc/bin/aidlc exec gh auth login`, then `.aidlc/bin/aidlc exec gh auth refresh -s project` |
   | GitLab | `.aidlc/bin/aidlc exec glab auth login` (add `--hostname` for self-managed) |
   | Azure DevOps | `.aidlc/bin/aidlc exec az login --use-device-code` |

   A token in `GH_TOKEN`, `GITLAB_TOKEN` or `AZURE_DEVOPS_EXT_PAT` works too.
3. **Connect to the board.** This creates the labels, the board and the stage
   field, and writes `.aidlc/config.json`.
   ```bash
   .aidlc/bin/aidlc setup                         # GitLab
   .aidlc/bin/aidlc setup --owner <user-or-org>   # GitHub
   .aidlc/bin/aidlc setup --user <your-email>     # Azure DevOps
   ```
4. **Check it works:** `.aidlc/bin/aidlc doctor`
5. **Finish on the host:**
   - GitHub: set the board view to **Column by → Stage**, and turn on the
     **Auto-add to project** workflow.
   - Azure DevOps: check that `work_item_types` and `states` in
     `.aidlc/config.json` match your process (the default is Agile).
   - GitLab: nothing to do.
6. **Fill in `knowledge/`.** Agents read it before they write anything.
   - **New project:** at least `product.md` (who the users are) and
     `glossary.md`, by hand.
   - **Existing project** (code, issues, work in flight): run the
     `aidlc-adopt` workflow with an AI assistant (`/aidlc-adopt` in Claude
     Code). It drafts `knowledge/` from the code, defines `area:*` labels
     mapped to folders, puts the open issues on the board, and attaches
     in-flight branches and PRs, all in one PR for the team to review. See
     [developer-guide.md](developer-guide.md#adopting-an-existing-project).
7. **Commit:** `git add -A && git commit -m "Adopt aidlc"`
8. **Share the guides** in `docs/aidlc/`: [po-guide.md](po-guide.md) with the
   PO, [developer-guide.md](developer-guide.md) with developers.

**Upgrade:** run the install line again. It refreshes aidlc's own files and never
overwrites your team's files (`knowledge/`, `inbox/`, host templates) unless
you pass `--force`.

## What lands in the product repo

| Path | What | Owned by |
|---|---|---|
| `docs/aidlc/` | the process and these guides, for people | aidlc (refreshed on upgrade) |
| `AGENTS.md`, `CLAUDE.md` | instructions for AI assistants (Claude Code, Codex, Cursor read them from the root) | the aidlc block is refreshed, the rest is yours |
| `knowledge/` | product, glossary, domain, architecture, `decisions/` | your team |
| `inbox/` | drop zone for PRDs and notes | your team |
| `.github/` · `.gitlab/` · `.azuredevops/` | request, bug and story forms, PR template | your team |
| `.aidlc/` | machinery: launcher, code, Dockerfile, skills, `config.json` | aidlc (config: yours) |
| `.claude/skills/aidlc-*`, `.cursor/commands/aidlc-*` | the workflows for Claude Code and Cursor | aidlc |
| `.mcp.json`, `.cursor/mcp.json` | the `aidlc` MCP server (other servers in them are kept) | the `aidlc` entry is aidlc's |

## How Docker is used

`.aidlc/bin/aidlc` is a small `sh` script. It builds a toolbox image from
`.aidlc/docker/Dockerfile` (Python, git and your host's CLI) and runs each
command in a throwaway container:

- the repo is mounted at its own path, and the container runs as your user, so
  the files and branches it creates are yours;
- your host login (`~/.config/gh`, `~/.config/glab-cli` or `~/.azure`),
  `~/.gitconfig` and host tokens from the environment are passed in;
- aidlc's code is mounted, not baked in, so upgrades don't need a rebuild. The
  image is rebuilt only when the Dockerfile changes.

| Setting | Effect |
|---|---|
| `AIDLC_HOSTS="github gitlab"` | put several host CLIs in the image |
| `AIDLC_NATIVE=1` | skip Docker, use local Python 3.9+ |

It works on Linux and macOS, and on Windows inside WSL or Git Bash. Paths with
spaces are not supported yet.

## CLI reference

`.aidlc/bin/aidlc <command>`. Every command takes `--help`.

| Command | Does |
|---|---|
| `install <path> [--provider P] [--force]` | install or upgrade aidlc in a repo |
| `guide [topic]` | how to use aidlc here: overview with this repo's state, or `process`, `setup`, `po`, `developer`, `workflows` |
| `setup` · `doctor` | connect to the host · check login, config and access |
| `board [--all]` · `list [--type] [--stage] [--label] [--mine]` | see the board |
| `list --untracked` | open items on the host that aren't on the board yet (an existing backlog) |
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

## How hosts map

| | GitHub | GitLab | Azure DevOps |
|---|---|---|---|
| Items | Issues | Issues | Work items |
| Stage | Project field `Stage` | Scoped label `stage::<Stage>` | Tag `stage:<Stage>` + mapped State |
| Labels | Labels | Labels | Tags |
| Host CLI in the image | `gh` | `glab` | `az` + azure-devops extension |
