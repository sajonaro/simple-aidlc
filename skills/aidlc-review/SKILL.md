---
name: aidlc-review
description: Review a pull request against its story's acceptance criteria and the Definition of Done, and post the findings on the PR. Use when a PR is in review.
---

# aidlc-review: is this what we agreed?

## Input

A PR number, or a story number (find its PR with
`.aidlc/bin/aidlc pr find <n>`).

## Steps

0. **Use a fresh session**, not the one that built the change: a reviewer
   that shares the author's context shares its blind spots.
1. `.aidlc/bin/aidlc pr view <pr> --comments`, `.aidlc/bin/aidlc pr diff <pr>`,
   and the linked item with `aidlc show <n> --comments` (it holds the plan).
2. **AC by AC:** for each AC, find the test or manual check that proves it.
   Read the test: does it really check the AC, or something nearby? Mark each
   AC `covered`, `weak` (say why) or `missing`.
3. **Definition of Done** (`docs/aidlc/process.md`): CI status (ask the user or
   check the PR page if you cannot see it), unrelated changes, `knowledge/` updated when it
   should be, ADR when a decision was made.
   **Knowledge changes are reviewed like code:** is each new line true (check
   the cited path), in the right file, short, and not a copy of something that
   already lives elsewhere? A wrong knowledge line misleads every later task.
   If your review finds a mistake the knowledge should have prevented (a rule
   nobody wrote down), say which file and section should get the line.
4. **Code:** correctness bugs first, then security, then clarity. Skip style
   that a linter would catch. Every finding names the file and line and says
   what goes wrong, with a concrete scenario.
5. **Scope:** anything in the diff that no AC asked for is a finding.
6. **Post the review** with `.aidlc/bin/aidlc pr comment <pr> --body-file <tmp>`:
   ```markdown
   ## AC coverage
   | AC | Status | Evidence |
   ## Must fix
   ## Should fix
   ## Definition of Done
   ```
   Do not approve: approval is a human decision. Tell the user your verdict.
7. If a user-visible story looks good, remind the user that the PO accepts it
   (a 👍 comment on the item) before merge.

## Rules

- Be specific and short. A finding without a failure scenario is an opinion.
- Never push commits to the author's branch unless asked.
