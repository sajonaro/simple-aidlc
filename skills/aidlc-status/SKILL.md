---
name: aidlc-status
description: Write a plain-language status report of the board for the PO and the team - what moved, what is stuck, what needs the PO. Use for weekly updates or when anyone asks "where are we?".
---

# aidlc-status: where are we?

The reader is the PO: smart, busy, not technical. No branch names, no jargon.

## Steps

1. `.aidlc/bin/aidlc board --all --json` for the board, and
   `git log --since="<date>" --merges --oneline origin/main` (or the default
   branch) for what landed in the period (default: last 7 days). Compare with
   the previous status report if there is one.
2. Group by epic where you can (epic checklists say which story belongs where).
   **Knowledge check (for the team, not the PO):** read the `Surveyed:` line
   at the top of `knowledge/architecture.md`. If it is there, run
   `git diff --stat <sha>..HEAD` and compare with the **Areas** table: list
   areas whose folders changed a lot since (many files, or new folders that
   belong to no area). Those parts of `knowledge/` may be out of date.
3. Write:

   ```markdown
   # Status · <date>

   **In one line:** <the single most important thing>.

   ## Needs you (PO)
   - #12 Refund limits: should partial refunds be allowed? (asked 3 days ago)

   ## Done since <date>
   - <Epic>: <what users can now do> (#n, #n)

   ## In progress
   - <what, who, expected next step>

   ## Stuck
   - #n <what> is blocked by <why>; suggested way out: ...

   ## Coming next (top of Todo)
   1. ...

   ## For the team: knowledge check
   - area:billing: 34 files changed since the survey; re-check `architecture.md#areas`
   - `src/reports/` belongs to no area yet
   ```
   Leave the knowledge check out when there is nothing to report.
4. Print it. Post it only if asked: as a comment on a "Status" item
   (`.aidlc/bin/aidlc comment <n> --body-file <tmp>`), or save it where the
   user says.

## Rules

- Lead with what the PO must do, then outcomes, then the rest.
- Describe outcomes in user terms ("customers can download invoices"), not
  tasks ("added PDF endpoint").
- Say plainly when something is late or stuck, and why.
