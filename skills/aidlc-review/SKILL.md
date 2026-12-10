---
name: aidlc-review
description: Review a pull request against its story's acceptance criteria and the Definition of Done, in a reviewer that starts with a clean context, and post only verified findings on the PR. Use when a PR is in review, and again after each new push.
---

# aidlc-review: is this what we agreed?

`aidlc` means `.aidlc/bin/aidlc` (or the `aidlc_*` tools).
**Input:** a PR number, or an item number (`aidlc pr find <n>`).

Two roles. You are the **coordinator**: you pin the PR, start a **reviewer**
with a clean context, check what it returns and post it. You do not review the
code yourself.

## Steps

1. **Pin the PR:** its number; its item (the input, or the link in the PR
   body from `aidlc pr view <pr>`); its head commit: `aidlc pr diff <pr>`
   fetches the branch, then `git rev-parse origin/<source branch>`. *Done
   when* you can name all three.
2. **Start the reviewer with a clean context.** If your assistant can start a
   subagent (a sub-task with its own empty context), start one with the
   [reviewer brief](#reviewer-brief), the three inputs filled in, and nothing
   else: no summary of the change, no opinion, nothing from the session that
   wrote it. Use the strongest model you have. If your assistant can't, give
   the user the filled brief to paste into a new chat with no history, and
   ask them to paste the reviewer's reply back here; then go on with step 3.
   *Why:* a reviewer that reads the author's reasoning tends to confirm it;
   shared context means shared blind spots. Never review in the session that
   built the change.
3. **Check the result before posting:** every **Must fix** has its location,
   a failure scenario and a fix; the verdict matches the findings (any Must
   fix or failed Definition of Done item means "Not ready"); it fits the
   [template](#comment-template). If not, send it back to the same reviewer
   with what is missing. If the reviewer reports that the PR changed, start
   again at step 1 with a new reviewer.
4. **Post** with `aidlc pr comment <pr> --body-file <tmp>`, unless the user
   asked only for a verdict (then show it and stop). Tell the user the
   verdict. "No blocking findings" is not an approval: approving and merging
   are a person's call. For work users will notice, remind them the PO
   accepts it with a 👍 before merge.
5. **After a new push, review again** from step 2, with the new head commit.
   *Why:* a push can fix a finding or add a new one.

## Rules

The reviewer brief points here; this is their one home.

**Judging**
- **Report only what makes the change wrong, unsafe, or miss its AC.** No
  style, naming, wording or "consider" suggestions; skip what a linter
  catches. *Why:* nitpicks bury the findings that matter.
- **Verify every finding before reporting it.** Read the code around it, trace
  the path, run it or its test where you can. What you could not verify is not
  a finding; if it matters, name it under "Not checked". *Why:* an unverified
  finding costs the author more than it saves.
- **A Must fix has a location, a concrete failure scenario (this input or
  state gives this wrong result) and a fix.** The location is `file:line`; for
  an AC it is the AC and its test path, or "no test". Missing one of the
  three, drop it. *Why:* the author must be able to reproduce and fix it
  without asking.
- **Check that it does what it claims.** Read the item, its ACs and plan, and
  the PR description, then trace whether the change really does it, not only
  whether the diff is tidy. *Why:* a clean change in the wrong place still
  leaves the story undone.
- **Behaviour no AC asked for is a Must fix** (location `file:line`;
  scenario: it ships behaviour the PO did not agree to). It goes back to the
  item, and to the PO if it changes scope (`.aidlc/docs/process.md`, rule 5).
  Tests, `docs/knowledge/` lines and ADRs are not scope creep. *Why:* scope
  changes quietly in review as easily as in build.
- **AC by AC:** find the test or manual check that proves it, and read it:
  does it check the AC, or something nearby? Mark `covered`, `weak` (why) or
  `missing`. A missing or weak AC is a Must fix.
- **Run the tests when you can,** in a separate worktree; check that failure
  paths are tested, not only the happy path. When you can't run them, say so
  and why. *Why:* an unstated skipped run reads as a passed one.
- **Definition of Done** (`.aidlc/docs/process.md`): CI status, unrelated
  changes, `docs/knowledge/` and ADRs where needed. Knowledge lines are
  checked like code: true (open the cited path), in the right file, not
  duplicated. If the review finds a mistake that a written rule would have
  prevented, say where that line belongs. A failed item makes the verdict
  "Not ready"; CI you can't see is named in the verdict line.
- **Read the PR's earlier comments,** from people and bots. For each earlier
  finding, say whether it is wrong, fixed, or right and unanswered. *Why:* a
  correct finding that nobody answered is easy to lose.

**Writing**
- **Read-only until the post.** The reviewer never comments, approves,
  merges, pushes or switches the user's checkout. The coordinator only posts
  the comment, and never pushes to the author's branch unless asked. *Why:* the
  author owns the branch and the merge.
- **Plain, short, as the user.** No tool or AI attribution lines.

## Comment template

Same headings, same order, every time. At most 30 lines. Leave out **Must
fix** and **Not checked** when they are empty.

```markdown
## Review: <No blocking findings | Not ready>
<one line: why; for work users will notice, add "waits for the PO's 👍">

**What it does:** <up to 3 lines>

| AC | Status | Evidence |
|---|---|---|

### Must fix
1. **<title>** (<location>): <failure scenario> → <fix>

### Definition of Done
<CI · tests run or not, and why · knowledge · unrelated changes>

**Earlier comments:** <each earlier finding: wrong, fixed, or unanswered>
**Not checked:** <what you couldn't verify, and why>
```

## Reviewer brief

Fill in the three inputs and give the block to the reviewer as its whole task.

````
Review one pull request and return a verdict. You are read-only: do not
comment, approve, merge, push, or switch the current checkout.

PR: <number>
Item: <number>
Head commit: <sha>

Follow the "Rules" in .aidlc/skills/aidlc-review/SKILL.md and return your
verdict in its "Comment template".

How:
1. `.aidlc/bin/aidlc pr view <pr> --comments`, `.aidlc/bin/aidlc pr diff <pr>`,
   and `.aidlc/bin/aidlc show <item> --comments` (the story, its ACs and plan).
   Then check that `git rev-parse origin/<source branch>` is still the head
   commit above. If not, the PR changed: stop and say so.
2. Read the Definition of Done in .aidlc/docs/process.md and the
   docs/knowledge/ sections the change touches.
3. Read the code around each change, not only the diff. To run the tests, use
   a new worktree at the head commit (`git worktree add <tmp> <sha>`) and
   remove it afterwards.
4. Report only verified findings that make the change wrong, unsafe, or miss
   its AC. No nitpicks.
````
