---
name: aidlc-plan
description: Produce a short technical plan and test plan for a Todo story before building it, splitting into tasks if it needs more than one PR. Use before starting implementation of a non-trivial story.
---

# aidlc-plan: decide how, before building

`aidlc` means `.aidlc/bin/aidlc` (or the `aidlc_*` tools).
**Input:** a story in Todo, or in In Progress and yours. Keep the plan short
enough to read in two minutes.

## Steps

1. **Read:** the story and comments (`aidlc show <n> --comments`), its epic, the
   cited `.aidlc/knowledge/` sections, `.aidlc/knowledge/README.md`, and the titles in
   `.aidlc/knowledge/decisions/`.
2. **Find the code from the area,** not by searching everything: the story's
   `area:*` labels map to folders in the Areas table of
   `.aidlc/knowledge/architecture.md`. Read the code it touches and the patterns to
   follow. Explore wider in a sub-agent if you must; keep only what the build
   needs.
3. **Post the plan** with `aidlc comment <n> --body-file <tmp>`:

   ```markdown
   ## Plan
   **Approach:** 2–5 sentences.
   **Changes:** file or module → what changes.
   **Data / API changes:** none | migration, endpoint, event … (contract first).
   **Risks:** callers and consumers of what changes, tests that cover it today,
   others in this area (`aidlc overlap <n>`).

   ## Test plan
   | AC | Test | Level |
   |---|---|---|
   | AC1 | given … expect … | unit / integration / e2e / manual |

   ## Decisions
   - … (an ADR for anything someone will ask "why?" about)

   ## Context
   The build loads this and nothing else unless it has to.
   - **Read:** `src/billing/invoice.py` (overdue rule), `tests/billing/test_invoice.py` (pattern to copy) — at most ~10 paths, each with why
   - **Knowledge:** `.aidlc/knowledge/domain.md#business-rules` (BR-3)
   - **Related items:** #12 (same area, in review)
   - **Ignore:** `src/legacy/billing/` (looks related, is dead code)
   ```
4. **Split** if it needs more than one PR:
   `aidlc new --type task --stage Todo --label area:<x> …` (body starts
   "Part of #<story>"), listed in the story as a checklist.
5. **Story wrong or unclear?** Comment the question, add `needs-po`
   (`aidlc edit <n> --add-label needs-po`), `aidlc move <n> Shaping`.

## Rules

- Every AC is in the test plan.
- The Context list is exact: paths and section anchors with a reason each,
  never "see the billing module".
- Prefer existing patterns; a new one needs an ADR.
