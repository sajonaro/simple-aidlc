# Add aidlc to a project

Done **once per project, by one person**. Joining a repo that already has
aidlc? Skip this page: read [developer-guide.md](developer-guide.md) or
[po-guide.md](po-guide.md).

You need **Docker**. Nothing else.

## 1. Install

In the root of your product repo:

```bash
curl -fsSL https://raw.githubusercontent.com/sajonaro/simple-aidlc/main/install.sh | sh
```

That sets up both Claude Code and Cursor, plus the host's issue templates. To
take only what you use, add options, e.g. `| sh -s -- --claude --gitlab`
(add `--no-templates` to skip the issue templates). All options:
[reference.md](reference.md#settings).

## 2. Let your assistant do the rest

Open the repo in Claude Code (or any AI assistant) and say:

> **teach me aidlc**

It checks what's done, connects the board with you, fills in or drafts
`knowledge/`, and shows you your first step.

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
   aidlc setup --owner <your-user-or-org>   # create the board and labels
   ```
   Then on the board: set the view to **Column by → Stage**, and turn on
   **Workflows → Auto-add to project**.
   </details>

   <details><summary><b>GitLab</b></summary>

   ```bash
   aidlc exec glab auth login               # log in to GitLab (once)
   aidlc setup                              # create the board and labels
   ```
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
3. **Fill in `knowledge/`**:
   - new project: write `knowledge/product.md` and `knowledge/glossary.md`;
   - existing code: run `/aidlc-adopt` in your assistant (it drafts
     everything from the code, in one PR for you to review).
4. **Commit:** `git add -A && git commit -m "Adopt aidlc"`
5. **Tell the team:** the PO reads [po-guide.md](po-guide.md), developers
   read [developer-guide.md](developer-guide.md). Both are in `docs/aidlc/`.

**Upgrade:** run the install line again. Your own files are never overwritten.

**Uninstall:** in the root of the repo,

```bash
curl -fsSL https://raw.githubusercontent.com/sajonaro/simple-aidlc/main/uninstall.sh | sh
```

or `.aidlc/bin/aidlc uninstall`. Files your team changed in `knowledge/`,
`inbox/` and the templates stay; the board on your host is not touched.

Installer options, what lands where, Docker details and the CLI:
[reference.md](reference.md).
