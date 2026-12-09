---
name: aidlc-refine
description: Take a story in Shaping, check it against the Definition of Ready, apply PO answers, split it if too big, and move it to Todo. Use when a story needs to become buildable or after the PO answered questions.
---

# aidlc-refine: get a story into Todo

Read `docs/aidlc/process.md` (Definition of Ready) first if you have not in this
session.

## Input

A story, task or bug number. If none is given, run `.aidlc/bin/aidlc board`
and offer the Shaping items without `needs-po`, plus items whose `needs-po`
label was removed since the last refine.

## Steps

1. `.aidlc/bin/aidlc show <n> --comments`. Read the linked epic and the
   `knowledge/` sections it cites.
2. **Apply answers.** For each answered question in the comments: rewrite the
   affected ACs, tick the question, and record any new rule or term in
   `knowledge/`. If an answer changes scope noticeably, say so to the user.
3. **Check every Definition of Ready item.** For each one that fails, fix it
   when you can do so without inventing scope (wording, AC format, glossary
   terms, missing area label). Otherwise it becomes a new question with a
   proposed default, and the label `needs-po` goes back on.
4. **Size.** If it is bigger than 1–3 days, propose a split by user outcome.
   After the user agrees, create the new stories with `aidlc new` (same
   template, same epic), update the epic checklist, and shrink this one.
5. **Look for collisions.** `.aidlc/bin/aidlc list --label area:<x>` for
   each area: duplicates, conflicts or ordering dependencies get linked
   ("Depends on #n").
6. **Decide.**
   - All Definition of Ready items pass: remove `ai-draft` if a human has read
     it (`aidlc edit <n> --remove-label ai-draft`), then run
     `.aidlc/bin/aidlc move <n> Todo`.
   - Otherwise it stays in Shaping. Tell the user exactly what is missing and
     who must answer.
7. Write the result into the item itself with
   `.aidlc/bin/aidlc edit <n> --body-file <tmp>`; never leave the answer only
   in a comment. Labels: `--add-label` / `--remove-label` (e.g. `needs-po`).

## Rules

- Do not move anything to Todo that still has an unchecked question.
- Keep the PO's words for the business intent; fix only structure and clarity.
- A story nobody can test is not ready for Todo, however clear it sounds.
