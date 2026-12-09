# Developer guide

How to shape, build and review work in a repo that uses aidlc, with an AI
assistant or by hand. The rules behind it are in [process.md](process.md).

![The developer's AI agent follows the workflows, reads and writes knowledge/, and runs the aidlc CLI, which talks to GitHub, GitLab or Azure DevOps; the PO uses the host's web UI](img/aidlc-hosts.svg)

## Before you start (once)

Fastest: ask your AI assistant **"teach me aidlc"** (`/aidlc-guide` in Claude
Code). It reads this guide and the repo's state, and walks you through it.
Without an assistant, `.aidlc/bin/aidlc guide` prints an overview. By hand:

1. **Docker** is the only thing to install. aidlc runs in a container with its
   own Python and host CLI.
2. **Log in to the host** from the repo root. If you already use `gh`, `glab`
   or `az` on this machine, that login is reused, so skip this step.

   | Host | Command |
   |---|---|
   | GitHub | `.aidlc/bin/aidlc exec gh auth login` |
   | GitLab | `.aidlc/bin/aidlc exec glab auth login` |
   | Azure DevOps | `.aidlc/bin/aidlc exec az login --use-device-code` |

3. **Check:** `.aidlc/bin/aidlc doctor`. The first run builds the image.
4. Optional shortcut: `alias aidlc="$PWD/.aidlc/bin/aidlc"`. The rest of this
   guide writes `aidlc`.

**Using an AI assistant?** In Claude Code the workflows are slash commands
(`/aidlc-build 42`), in Cursor they are commands, and any other agent can be
told "follow `.aidlc/skills/aidlc-build/SKILL.md` for item 42". Claude Code and
Cursor also get the CLI as MCP tools (`aidlc_board`, `aidlc_claim`, …): approve
the `aidlc` server once when asked.

## Adopting an existing project

When aidlc arrives in a repo that already has code, issues and work in flight,
one developer runs this once:

1. `/aidlc-adopt` (or have your assistant follow
   `.aidlc/skills/aidlc-adopt/SKILL.md`). It surveys the code, drafts
   `knowledge/`, proposes `area:*` labels mapped to folders, and proposes a
   stage for every open issue (`aidlc list --untracked` shows them).
2. Check its proposal: are the areas the way the team talks? Is each knowledge
   claim backed by a code path? Are the stages right? Correct it, then let it
   apply the changes.
3. Review the knowledge PR with the team like code. Answer or forward its
   questions. Owners of work in progress take their items with
   `aidlc claim <n> --no-branch`, which keeps their own branch.

After that, everything below applies as usual.

## Shape work: requests → stories

| Step | With an assistant | By hand |
|---|---|---|
| 1. Turn requests and `inbox/` files into draft stories in **Shaping** | `/aidlc-intake` | `aidlc new --type story --title "…" --label area:<x>` |
| 2. Read every draft and fix it, then remove `ai-draft` | you | you |
| 3. Questions for the PO: comment and add `needs-po` | the skill does it | `aidlc comment <n> --body "…"` · `aidlc edit <n> --add-label needs-po` |
| 4. When answered, check the Definition of Ready and move to **Todo** | `/aidlc-refine <n>` | `aidlc move <n> Todo` |

A story is ready when it has numbered, testable acceptance criteria
(`AC1…ACn`), an `area:*` label, nothing open for the PO, and fits in 1–3 days.
The full checklist is in [process.md](process.md#definition-of-ready-story-task-bug).

## Build a story: Todo → PR

| Step | With an assistant | By hand |
|---|---|---|
| 1. Pick the top unassigned item in **Todo** | `aidlc board` | `aidlc board` |
| 2. Plan (anything non-trivial): post a short plan on the item, read it, adjust | `/aidlc-plan <n>` | write it as a comment |
| 3. Claim: assigns you, moves to **In Progress**, creates branch `<n>-<slug>` | `/aidlc-build <n>` does steps 3–6 | `aidlc claim <n>` |
| 4. Build test-first, one test per AC, named after it (`test_ac1_…`) | | small commits: `#<n> AC1: …` |
| 5. Update `knowledge/` in the same branch if behaviour, rules or terms changed | | |
| 6. Open the PR: links it to the item, moves the item to **In Review** | | `aidlc pr create <n> --title "…"` |

How context stays small: the plan ends with a **Context** list (exact files,
`knowledge/` sections and items, each with a reason), and the build loads only
that. Before the PR, the build writes down anything it had to work out that
wasn't recorded, in a line or two in `knowledge/`, so the next task starts
with it. Reviewers check those lines like code.

Two moments to stop and talk:

- **`claim` warns that the area is in flight:** someone else is working on the
  same part of the code. Talk to them before touching shared code.
- **The story turns out to be wrong:** stop, comment on the item, add
  `needs-po`. Never let the scope grow quietly, and don't let your assistant
  widen it either.

## Review a PR

Review only PRs you didn't write.

- **With an assistant:** `/aidlc-review <pr>`. It checks each AC against the
  tests, then the Definition of Done, then the code, and posts its findings on
  the PR. Read them, and add or drop findings yourself: you own the review.
- **By hand:** `aidlc pr view <pr> --comments`, `aidlc pr diff <pr>` and
  `aidlc show <n> --comments`, then check:
  1. every AC has a test that really proves it;
  2. CI is green and there are no unrelated changes;
  3. `knowledge/` is updated, with an ADR in `knowledge/decisions/` for any
     decision someone will later ask "why?" about.

Merge when it passes and the PO has accepted user-visible changes with a 👍.
The item moves to **Done**.

## Weekly status

`/aidlc-status` writes a plain-language summary for the PO: what moved, what's
stuck and what needs them. Post it wherever the PO reads it.

## Cheat sheet

| Command | Does |
|---|---|
| `aidlc guide [topic]` | how aidlc works here, and what's set up |
| `aidlc board` | the board, "waiting for PO" first |
| `aidlc list --mine` · `--stage Todo` · `--label needs-po` | filtered lists |
| `aidlc show <n> --comments` | one item with its discussion |
| `aidlc claim <n>` | take a Todo item |
| `aidlc move <n> <stage>` | move an item |
| `aidlc overlap <n>` | who else works in the same area |
| `aidlc list --untracked` | open issues not on the board yet |
| `aidlc pr create <n> --title "…"` | open the linked PR |
| `aidlc exec <cmd>` | run `gh`, `glab`, `az` or `git` from the image |

Every command takes `--help`.
