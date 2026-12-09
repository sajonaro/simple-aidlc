---
name: aidlc-plan
description: Produce a short technical plan and test plan for a Todo story before building it, splitting into tasks if it needs more than one PR. Use before starting implementation of a non-trivial story.
---

# aidlc-plan: decide how, before building

A plan is cheap to change; code is not. Keep the plan short enough that a
teammate reads it in two minutes.

## Input

A story number in **Todo** or **In Progress** (yours).

## Steps

1. Read the story and its comments, the epic, the cited `knowledge/` sections,
   `knowledge/README.md` (the index), and `knowledge/decisions/` titles.
2. **Find the code from the area, not by searching everything.** The story's
   `area:*` labels map to folders in the **Areas** table of
   `knowledge/architecture.md`. Start there, read the code the story touches,
   and find the existing patterns to follow; do not design in the abstract.
   Explore widely if you must (in a sub-agent if you have them), but write
   down only what the build needs.
3. Write the plan as a comment on the item
   (`.aidlc/bin/aidlc comment <n> --body-file <tmp>`):

   ```markdown
   ## Plan
   **Approach:** 2–5 sentences.
   **Changes:** file or module → what changes (bullets).
   **Data / API changes:** none | migration, endpoint, event ... (contract first).
   **Risks:** what could break: callers and consumers of what changes, the
   tests that cover it today, and who else is in this area (`.aidlc/bin/aidlc overlap <n>`).

   ## Test plan
   | AC | Test | Level |
   |---|---|---|
   | AC1 | given ... expect ... | unit / integration / e2e / manual |

   ## Decisions
   - ... (an ADR in knowledge/decisions/ for anything someone will ask "why?" about)

   ## Context
   The build loads this and nothing else unless it has to.
   - **Read:** `src/billing/invoice.py` (overdue rule lives here),
     `tests/billing/test_invoice.py` (pattern to copy), ... (at most ~10 paths,
     each with why)
   - **Knowledge:** `knowledge/domain.md#business-rules` (BR-3), ...
   - **Related items:** #12 (same area, in review), ...
   - **Ignore:** `src/legacy/billing/` (looks related, is dead code)
   ```
4. **Split if needed.** If it needs more than one PR, create tasks with
   `.aidlc/bin/aidlc new --type task --stage Todo --label area:<x> ...`
   (body starts "Part of #<story>"), and list them in the story as a checklist.
5. If planning shows the story is wrong or unclear: stop, write the question on
   the item (`aidlc comment`), add `needs-po` (`aidlc edit <n> --add-label
   needs-po`), and move the story back with `.aidlc/bin/aidlc move <n> Shaping`.

## Rules

- Every AC appears in the test plan. No AC, no test; no test, ask why.
- The Context list is the hand-over to the build: exact paths and section
  anchors, a reason for each, no "see the billing module".
- Prefer boring, existing patterns over new ones; a new one needs an ADR.
