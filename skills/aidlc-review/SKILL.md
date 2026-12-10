---
name: aidlc-review
description: Review a pull request against its story's acceptance criteria and the Definition of Done, and post the findings on the PR. Use when a PR is in review.
---

# aidlc-review: is this what we agreed?

`aidlc` means `.aidlc/bin/aidlc` (or the `aidlc_*` tools).
**Input:** a PR number, or an item number (`aidlc pr find <n>`). Use a fresh
session, not the one that built the change: shared context means shared blind
spots.

## Steps

1. **Read:** `aidlc pr view <pr> --comments`, `aidlc pr diff <pr>`, and the item
   with its plan (`aidlc show <n> --comments`).
2. **AC by AC:** find the test or manual check that proves it, and read it:
   does it check the AC, or something nearby? Mark `covered`, `weak` (why) or
   `missing`.
3. **Definition of Done** (`.aidlc/docs/process.md`): CI status (ask if you
   can't see it), unrelated changes, `.aidlc/knowledge/` and ADRs where needed.
4. **Knowledge lines, like code:** true (check the cited path), in the right
   file, short, not duplicated. If the review finds a mistake that a written
   rule would have prevented, say where that line belongs.
5. **Code:** correctness first, then security, then clarity; skip what a linter
   catches. Each finding names file and line and gives a failure scenario.
   Anything no AC asked for is a finding.
6. **Post** with `aidlc pr comment <pr> --body-file <tmp>`:
   ```markdown
   ## AC coverage
   | AC | Status | Evidence |
   ## Must fix
   ## Should fix
   ## Definition of Done
   ```
   Tell the user your verdict; don't approve, that's a person's call. For work
   users will notice, remind them the PO accepts it with a 👍 before merge.

## Rules

- Specific and short. A finding without a failure scenario is an opinion.
- Never push to the author's branch unless asked.
