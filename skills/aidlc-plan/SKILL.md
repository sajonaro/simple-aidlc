---
name: aidlc-plan
description: Produce a short technical plan and test plan for a Ready story before building it, splitting into tasks if it needs more than one PR. Use before starting implementation of a non-trivial story.
---

# aidlc-plan: decide how, before building

A plan is cheap to change; code is not. Keep the plan short enough that a
teammate reads it in two minutes.

## Input

A story number in **Ready** or **In Progress** (yours).

## Steps

1. Read the story and its comments, the epic, the cited `knowledge/` sections,
   `knowledge/architecture.md`, and `knowledge/decisions/`.
2. Read the code the story touches. Find the existing patterns you should
   follow; do not design in the abstract.
3. Write the plan as a comment on the item
   (`.aidlc/bin/aidlc comment <n> --body-file <tmp>`):

   ```markdown
   ## Plan
   **Approach:** 2–5 sentences.
   **Changes:** file or module → what changes (bullets).
   **Data / API changes:** none | migration, endpoint, event ... (contract first).
   **Risks:** what could break, and who else is in this area (`.aidlc/bin/aidlc overlap <n>`).

   ## Test plan
   | AC | Test | Level |
   |---|---|---|
   | AC1 | given ... expect ... | unit / integration / e2e / manual |

   ## Decisions
   - ... (an ADR in knowledge/decisions/ for anything someone will ask "why?" about)
   ```
4. **Split if needed.** If it needs more than one PR, create tasks with
   `.aidlc/bin/aidlc new --type task --stage Ready --label area:<x> ...`
   (body starts "Part of #<story>"), and list them in the story as a checklist.
5. If planning shows the story is wrong or unclear: stop, write the question on
   the item (`aidlc comment`), add `needs-po` (`aidlc edit <n> --add-label
   needs-po`), and move the story back with `.aidlc/bin/aidlc move <n> Shaping`.

## Rules

- Every AC appears in the test plan. No AC, no test; no test, ask why.
- Prefer boring, existing patterns over new ones; a new one needs an ADR.
