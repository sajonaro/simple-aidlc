---
name: aidlc-intake
description: Digest incoming material (a Request item, a PRD, notes, a file in inbox/) into knowledge updates plus draft epics and stories on the board. Use when the PO or anyone brings new requirements, documents or ideas.
---

# aidlc-intake: from raw input to draft stories

You turn messy input into structured, testable work. You draft; humans decide.
Read `docs/aidlc/process.md` first if you have not in this session.

## Input

One of:
- a Request item number (`.aidlc/bin/aidlc show <n> --comments`),
- a file or folder under `inbox/` (PDF, DOCX, MD, images, transcripts),
- text pasted by the user.

If none is given, run `.aidlc/bin/aidlc list --type request --stage Inbox` and
look for new files in `inbox/`, then ask which to take.

## Steps

1. **Read the input fully.** Then read `knowledge/product.md`,
   `knowledge/glossary.md` and `knowledge/domain.md`. Search `knowledge/` for
   anything the input touches. Run `.aidlc/bin/aidlc list` to find existing
   epics and stories on the same topic.

2. **Extract, in your own working notes:**
   - goals (why), actors (who), capabilities (what);
   - business rules and constraints (must / must not, limits, compliance);
   - new or conflicting terms;
   - things the input does not say but a builder will need (the gaps).

3. **Check against what exists.** For each item, is it new, a change to
   something in `knowledge/` or an open item, or a contradiction? Never quietly
   pick a side of a contradiction: it becomes a question.

4. **Draft the structure and show it to the user before writing anything:**
   ```
   Epic: <outcome>                         (new | extends #n)
     Story: <user gets X>   areas: web, billing   ACs: 4   questions: 1
     Story: ...
   Knowledge changes: glossary +2 terms, domain: rule "..." changed
   Questions for the PO: 3
   ```
   Keep stories INVEST: independent, negotiable, valuable, estimable, small
   (1–3 days), testable. Split by user outcome, not by layer (no "backend
   story" + "frontend story").

5. **After the user confirms, write:**
   - `knowledge/` edits (glossary rows, domain rules, product goals). Keep them
     short; link the source document.
   - Items, with `.aidlc/bin/aidlc new` (it also puts them on the board in
     Shaping). Write each body to a temp file first:
     - epic: `new --type epic --title "..." --body-file <f> --label ai-draft`;
       body = outcome, success measure, and a checklist of its stories
       (`- [ ] #12`), added with `aidlc edit <epic> --body-file` once the
       stories exist;
     - story: `new --type story --title "..." --body-file <f> --label ai-draft
       --label area:<x>`, body from the story template below;
     - every story with an open question also gets `--label needs-po`.
   - The source Request: `aidlc comment <n> --body-file <f>` with links to what
     was created, then `aidlc move <n> Done`. Move processed `inbox/` files to
     `inbox/processed/`.

6. **Report** what you created, what changed in `knowledge/`, and the questions
   now waiting for the PO.

## Story body template

```markdown
**As a** <actor from knowledge/product.md> **I want** <capability> **so that** <benefit>.

### Acceptance criteria
- **AC1** Given <context>, when <action>, then <observable result>.
- **AC2** ...

### Out of scope
- ...

### Open questions
- [ ] Q1 (for PO): ... Default if no answer: ...

### Context
Epic: #<n> · Source: #<request> / inbox/<file> · Knowledge: knowledge/<file>#<section>
```

## Rules

- Every AC must be checkable by someone who cannot read code.
- Write questions so a non-technical PO can answer them, with a proposed
  default. No jargon.
- Prefer fewer, sharper stories. Five vague stories are worse than two good ones.
- Do not invent requirements. If you assume something, it is a question.
- Do not create items before the user confirms the structure.
