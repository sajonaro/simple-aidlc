# Developer guide

**After cloning, once:** with Docker running, in the repo root, run

```bash
curl -fsSLO https://raw.githubusercontent.com/sajonaro/simple-aidlc/main/install.sh
sh install.sh                 # Cursor user? sh install.sh --ai-harness cursor
.aidlc/bin/aidlc setup        # connects your clone to the team's board
```

Why: aidlc's tooling and board settings aren't in git, so each clone gets its
own. The install changes nothing that's committed, and setup finds the board
the team already has. `--ai-harness` is your own choice (`claude`, `cursor`
or `claude,cursor`); the host is read from the git remote, or say it with
`--source-control github|gitlab|ado`. More: `sh install.sh --help`.

If setup can't reach your host, you aren't logged in: `.aidlc/bin/aidlc doctor`
prints the one command that fixes it. Then ask your AI assistant **"teach me
aidlc"**: it walks you through this page.

## Your day, with an assistant

In Claude Code these are slash commands. In other assistants, say "follow
`.aidlc/skills/<name>/SKILL.md`".

| You want to | Type |
|---|---|
| see what to work on | `/aidlc-guide what's next?` or `.aidlc/bin/aidlc board` |
| turn a request or document into stories | `/aidlc-intake` |
| make a story ready to build | `/aidlc-refine 42` |
| plan a story before building | `/aidlc-plan 42` |
| build it and open the PR | `/aidlc-build 42` |
| review someone's PR | `/aidlc-review 17` (it starts a reviewer with a clean context) |
| write the weekly status for the PO | `/aidlc-status` |

Claude Code runs aidlc's commands without asking, except `exec`, `setup`,
`install` and `uninstall`. Other assistants ask the first time: approve
`.aidlc/bin/aidlc`.

## The rules

1. **No item, no work.** Build only items from **Todo**. `/aidlc-build`
   claims the item for you, on its own branch.
2. **One item, one branch, one PR.**
3. **The area is busy?** If the claim warns that someone else works in the
   same area, talk to them first.
4. **The story is wrong?** Stop. Comment on the item and add the `needs-po`
   label. Don't let the scope grow, and don't let your assistant grow it.
5. **Read every AI draft** before it counts. Remove the `ai-draft` label when
   you have.
6. **Keep `docs/knowledge/` true** in the same PR. Your assistant also writes down
   anything it had to figure out; check those lines like code.
7. **Review only others' PRs.** Merge once the review passes and the PO gave a
   👍 on user-visible work.

## Without an assistant

<details><summary><b>Build a story by hand</b></summary>

```bash
alias aidlc=.aidlc/bin/aidlc
aidlc board                          # pick the top item in Todo
aidlc claim 42                       # assigns you, In Progress, new branch
aidlc show 42 --comments             # the acceptance criteria (AC1…) and plan
# write one test per AC (test_ac1_…), make it pass, commit "#42 AC1: …"
aidlc pr create 42 --title "…"       # opens the PR, item → In Review
# merged, and accepted by the PO if users will notice it:
aidlc move 42 Done                   # Done, and the item is closed
# `aidlc board` marks merged items still In Review: "← MR !5 merged: accept, then …"
```
</details>

<details><summary><b>Review a PR by hand</b></summary>

```bash
aidlc pr view 17 --comments
aidlc pr diff 17
```
Check that every AC has a test that really proves it, CI is green, nothing
unrelated changed, and `docs/knowledge/` is updated.
</details>

<details><summary><b>Shape a request by hand</b></summary>

```bash
aidlc new --type story --title "…" --label area:<name>   # lands in Shaping
aidlc comment 42 --body "Question for the PO: …"
aidlc edit 42 --add-label needs-po
aidlc move 42 Todo                                       # once it's ready
```
Ready means: numbered, testable acceptance criteria, an `area:*` label, no open
questions, and small enough for 1–3 days.
</details>

## Existing project?

When aidlc arrives in a repo that already has code and issues, one person runs
`/aidlc-adopt` once. It drafts `docs/knowledge/` from the code and puts the open
issues on the board, all in one PR the team reviews. Anyone with work already
in progress then runs `.aidlc/bin/aidlc claim <n> --no-branch` to keep their
branch.

---

The rules in full: [process.md](process.md). Every command:
[reference.md](reference.md).
