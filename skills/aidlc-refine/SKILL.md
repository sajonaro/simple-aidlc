---
name: aidlc-refine
description: Take a story in Shaping, check it against the Definition of Ready, apply PO answers, split it if too big, and move it to Todo. Use when a story needs to become buildable or after the PO answered questions.
---

# aidlc-refine: get a story into Todo

`aidlc` means `.aidlc/bin/aidlc` (or the `aidlc_*` tools).
**Input:** a story, task or bug. None given: run `aidlc board` and offer
Shaping items without `needs-po`, and those whose `needs-po` was just removed.
The Definition of Ready is in `.aidlc/docs/process.md`.

## Steps

1. **Read:** `aidlc show <n> --comments`, the epic, the cited `.aidlc/knowledge/`
   sections.
2. **Apply answers:** for each answered question, rewrite the affected ACs,
   tick the question, record new rules or terms in `.aidlc/knowledge/`. Tell the user
   if an answer changes the scope noticeably.
3. **Check every Definition of Ready item.** Fix what you can without
   inventing scope (wording, AC format, glossary terms, area label). Anything
   else becomes a question with a proposed default, and `needs-po` goes back on.
4. **Size:** bigger than 1–3 days? Propose a split by user outcome. Once the
   user agrees, create the new stories (`aidlc new`, same template and epic),
   update the epic's checklist, shrink this one.
5. **Collisions:** `aidlc list --label area:<x>` for each area; link
   duplicates, conflicts and dependencies ("Depends on #n").
6. **Write the result into the item** (`aidlc edit <n> --body-file <tmp>`),
   never only in a comment.
7. **Decide:** all items pass → remove `ai-draft` if a person has read it, then
   `aidlc move <n> Todo`. Otherwise it stays in Shaping; tell the user what's
   missing and who must answer.

## Rules

- Nothing moves to Todo with an open question.
- Keep the PO's words for the business intent; fix structure and clarity only.
- A story nobody can test is not ready, however clear it sounds.
