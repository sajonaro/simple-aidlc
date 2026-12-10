# Add aidlc to a project

For the person who brings aidlc to a project. Joining a repo that already uses
it? Read [developer-guide.md](developer-guide.md) (three lines to get going) or
[po-guide.md](po-guide.md) (nothing to install).

You need **Docker**. Nothing else.

## 1. Install

In the root of your product repo:

```bash
curl -fsSLO https://raw.githubusercontent.com/sajonaro/simple-aidlc/main/install.sh
sh install.sh
```

Two knobs, both optional:

| Knob | Values | Default |
|---|---|---|
| `--ai-harness` | `claude`, `cursor`, `claude,cursor` | `claude` |
| `--source-control` | `github`, `gitlab`, `ado` (Azure DevOps) | read from your git remote |

```bash
sh install.sh --ai-harness cursor                            # Cursor
sh install.sh --ai-harness claude,cursor                     # both
sh install.sh --source-control ado                           # Azure DevOps
sh install.sh --ai-harness cursor --source-control github    # both knobs
```

`sh install.sh --help` shows the same. The script deletes itself when done.

**The PO's Request form:** add `--templates` to also install the host's issue
and PR templates (`.gitlab/`, `.github/` or `.azuredevops/`; committed, as
hosts only read them from git). Without them the PO adds two labels by hand
([po-guide.md](po-guide.md)). Every other option: [reference.md](reference.md#settings).

**What you get:** your project's content in `docs/knowledge/` and `docs/inbox/`
(commit these). Everything else is a dot-file that never enters git: aidlc's
tooling in `.aidlc/`, and for Claude Code the workflows in `.claude/` with
permission to run aidlc's commands without asking. No committed file changes,
not even `.gitignore`. That's why every developer installs once per clone
([developer-guide.md](developer-guide.md)).

## 2. Let your assistant do the rest

Open the repo in Claude Code (or any AI assistant) and say:

> **teach me aidlc**

It checks what's done, connects the board with you, fills in or drafts
`docs/knowledge/`, and shows you your first step.

---

## Or by hand

First run `alias aidlc=.aidlc/bin/aidlc` so the commands below work as
written. If you're already logged in to your host on this machine, aidlc
reuses that and you can skip the login line.

1. **Connect the board.** Pick your host:

   <details><summary><b>GitHub</b></summary>

   ```bash
   aidlc exec gh auth login                 # log in to GitHub (once)
   aidlc exec gh auth refresh -s project    # allow access to project boards
   aidlc setup --owner <your-user-or-org>   # create the board and labels (or find them)
   ```
   Then on the board: set the view to **Column by → Stage**, and turn on
   **Workflows → Auto-add to project**.
   </details>

   <details><summary><b>GitLab</b></summary>

   ```bash
   aidlc exec glab auth login               # log in to GitLab (once)
   aidlc setup                              # create the board and labels (or find them)
   ```
   Logging in with a token? It needs the `api` scope.
   </details>

   <details><summary><b>Azure DevOps</b></summary>

   ```bash
   aidlc exec az login --use-device-code    # log in to Azure DevOps (once)
   aidlc setup --user <your-email>          # create the tags and config
   ```
   If your project doesn't use the Agile process, check `work_item_types` and
   `states` in `.aidlc/config.json`.
   </details>

2. **Check:** `aidlc doctor`
3. **Fill in `docs/knowledge/`**:
   - new project: write `docs/knowledge/product.md` and `docs/knowledge/glossary.md`;
   - existing code: run `/aidlc-adopt` in your assistant (it drafts
     everything from the code, in one PR for you to review).
4. **Commit:** `git add -A && git commit -m "Adopt aidlc"`
5. **Tell the team:** the PO reads [po-guide.md](po-guide.md), developers
   read [developer-guide.md](developer-guide.md). Both are in `.aidlc/docs/`
   after installing, and online for the PO, who doesn't install anything:
   <https://github.com/sajonaro/simple-aidlc/tree/main/docs>.

**Upgrade:** download and run `install.sh` again; it remembers your knobs.
Your team's files are never overwritten (untouched templates are refreshed).
From an older layout, the upgrade moves `knowledge/` and `inbox/` into `docs/`
and clears aidlc's files from the repo root; commit that.

**Uninstall:** in the root of the repo,

```bash
curl -fsSLO https://raw.githubusercontent.com/sajonaro/simple-aidlc/main/uninstall.sh
sh uninstall.sh
```

or `.aidlc/bin/aidlc uninstall`. Files your team changed in `docs/knowledge/`,
`docs/inbox/` and the templates stay; the board on your host is not touched.

Installer options, what lands where, Docker details and the CLI:
[reference.md](reference.md).
