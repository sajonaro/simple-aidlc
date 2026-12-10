---
name: aidlc-status
description: Write a plain-language status report of the board for the PO and the team - what moved, what is stuck, what needs the PO. Use for weekly updates or when anyone asks "where are we?".
---

# aidlc-status: where are we?

`aidlc` means `.aidlc/bin/aidlc` (or the `aidlc_*` tools).
**Reader:** the PO, smart, busy and not technical. No branch names, no jargon.
**Period:** the last 7 days unless told otherwise.

## Steps

1. **Gather:** `aidlc board --all --json`, and
   `git log --since=<date> --merges --oneline origin/<default branch>` for what
   landed. Items with `merged_pr` set are merged and wait for acceptance: list them
   under "Needs you" (work users will notice) or move them to Done (the rest), and
   say which. Compare with the previous report if there is one. Group by epic
   (epic checklists list their stories).
2. **Knowledge check, for the team:** if `docs/knowledge/architecture.md` starts
   with a `Surveyed: <sha>` line, run `git diff --stat <sha>..HEAD` and note
   areas whose folders changed a lot, and new folders in no area.
3. **Write:**

   ```markdown
   # Status · <date>

   **In one line:** <the most important thing>.

   ## Needs you (PO)
   - #12 Refund limits: should partial refunds be allowed? (asked 3 days ago)
   - #16 Overdue list: merged, please check it against AC1–AC3 and accept

   ## Done since <date>
   - <Epic>: <what users can now do> (#n, #n)

   ## In progress
   - <what, who, next step>

   ## Stuck
   - #n <what> is blocked by <why>; way out: …

   ## Coming next (top of Todo)
   1. …

   ## For the team: knowledge check
   - area:billing: 34 files changed since the survey; re-check `architecture.md#areas`
   ```
   Drop the knowledge check when there's nothing in it.
4. **Print it.** Post it only if asked (`aidlc comment <n> --body-file <tmp>` on
   a Status item, or where the user says).

## Rules

- What the PO must do first, then outcomes, then the rest.
- Outcomes in user terms ("customers can download invoices"), not tasks.
- Say plainly what's late or stuck, and why.
