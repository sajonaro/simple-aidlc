---
name: aidlc-intake
description: Digest incoming material (a Request item, a PRD, notes, a file in .aidlc/inbox/) into knowledge updates plus draft epics and stories on the board. Use when the PO or anyone brings new requirements, documents or ideas.
---

# aidlc-intake: from raw input to draft stories

`aidlc` means `.aidlc/bin/aidlc` (or the `aidlc_*` tools).
Turn messy input into testable work. You draft; people decide.
**Input:** a Request item (`aidlc show <n> --comments`), a file or folder in
`.aidlc/inbox/`, or pasted text. None given: `aidlc list --type request --stage Inbox`
plus new `.aidlc/inbox/` files, and ask which.

## Steps

1. **Read** the input fully, then `.aidlc/knowledge/product.md`, `glossary.md`,
   `domain.md`, and whatever else in `.aidlc/knowledge/` it touches. `aidlc list` for
   existing epics and stories on the topic.
2. **Extract** (in your notes): goals, actors, capabilities; rules and
   constraints; new or conflicting terms; gaps a builder will hit.
3. **Compare with what exists:** new, a change, or a contradiction? Never pick a
   side of a contradiction quietly; it becomes a question.
4. **Show the structure before writing anything:**
   ```
   Epic: <outcome>                         (new | extends #n)
     Story: <user gets X>   areas: web, billing   ACs: 4   questions: 1
   Knowledge changes: glossary +2 terms, domain: rule "…" changed
   Questions for the PO: 3
   ```
   Stories are small (1–3 days), independent and testable, split by user
   outcome, never by layer ("backend story" + "frontend story").
5. **Once the user confirms, write** (bodies to a temp file first):
   - `.aidlc/knowledge/` edits, short, linking the source;
   - stories: `aidlc new --type story --title "…" --body-file <f> --label ai-draft --label area:<x>`
     (plus `--label needs-po` when a question is open), body from the template;
   - the epic: `aidlc new --type epic … --label ai-draft`, body = outcome,
     success measure, and a checklist of its stories (`- [ ] #12`), added with
     `aidlc edit <epic> --body-file` once they exist;
   - the source Request: comment with links to what was created, then
     `aidlc move <n> Done`. Move processed files to `.aidlc/inbox/processed/`.
6. **Report:** what was created, what changed in `.aidlc/knowledge/`, the questions
   waiting for the PO.

## Story template

```markdown
**As a** <actor from .aidlc/knowledge/product.md> **I want** <capability> **so that** <benefit>.

### Acceptance criteria
- **AC1** Given <context>, when <action>, then <observable result>.

### Out of scope
- …

### Open questions
- [ ] Q1 (for PO): … Default if no answer: …

### Context
Epic: #<n> · Source: #<request> / .aidlc/inbox/<file> · Knowledge: .aidlc/knowledge/<file>#<section>
```

## Rules

- Every AC is checkable by someone who can't read code.
- Questions a non-technical PO can answer, each with a proposed default.
- Fewer, sharper stories. Never invent requirements: an assumption is a question.
- Nothing is created before the user confirms the structure.
