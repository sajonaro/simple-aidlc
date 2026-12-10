---
name: aidlc-adopt
description: Bring aidlc into a project that already has code, issues and work in flight - draft .aidlc/knowledge/ from the code, define area labels mapped to folders, put the existing backlog on the board, and attach in-flight work. Run once, after install and setup, when the repo is not new.
---

# aidlc-adopt: onboard an existing project

`aidlc` means `.aidlc/bin/aidlc` (or the `aidlc_*` tools).
The code already holds most of the knowledge: make it explicit, short and
checkable, then put the existing work on the board. You draft; the team reviews
it all in one PR.

**Before you start:** `aidlc doctor` passes. Tell the user the plan, and that
nothing on the board changes until they confirm.

## Steps

1. **Track it:** `aidlc new --type task --title "Adopt aidlc: knowledge baseline and backlog" --stage Todo --label ai-draft`,
   then `aidlc claim <n>`. Work on that branch.
2. **Survey cheaply,** stopping when you have enough: README and docs; build
   files; the top two folder levels; CI; test layout; entry points (main,
   routes, handlers, jobs); `git log --since=6.months --stat` (what changes);
   `git shortlog -sn --since=6.months` (who works where). Large repo: one
   top-level folder at a time, in a sub-agent if you can, a few lines of notes
   each. Skip generated and vendored code. Keep a list of what you read
   **deeply**, **skimmed** and **skipped**.
3. **Areas:** propose 4–10 `area:<name>` labels named the way the team talks
   (`billing`, not `services`), each mapped to its folders. Every source folder
   is in exactly one area.
4. **Draft `.aidlc/knowledge/`,** citing a code path for every rule and entity; mark
   inferences `(unverified)`; turn what only people know into questions.
   - `architecture.md`: components, the Areas table (folders, what lives
     there, main contact), Conventions (build, run, test, naming, errors). First
     line: `<!-- Surveyed: <short sha> on <date> by aidlc-adopt -->`.
   - `domain.md`: entities and states, business rules `BR-n` from validation,
     state machines and permission checks.
   - `glossary.md`: terms as code and UI name them; synonyms become questions.
   - `product.md`: vision, users, goals from README and docs; gaps are
     questions for the PO.
   - `decisions/`: ADRs only for big visible choices (framework, database,
     hosting), status `accepted (recorded during adoption)`.
   - `README.md`: keep the index in step. Each file under ~200 lines.
5. **"Working in this repo" section** at the end of `.aidlc/knowledge/README.md`,
   5–15 lines: exact build, test and lint commands, and traps (a misleading
   folder, a test needing a service, a generated file). No file layout: agents
   read the repo, and this costs context in every task.
6. **Backlog:** `aidlc list --untracked --json`. Propose a table:

   | # | Title | Type | Areas | Stage | Why |
   |---|---|---|---|---|---|
   | 41 | Export fails on big orders | bug | billing | Todo | clear repro, testable |
   | 17 | Better dashboards | request | web | Inbox | vague, needs intake |
   | 9 | Old IE support | — | — | leave off | stale 2 years; PO to close |

   **Todo** only if it already meets the Definition of Ready; **Shaping** for
   real stories lacking ACs; **Inbox** for raw requests; **leave off** stale or
   duplicate items. Don't rewrite bodies; `aidlc-refine` does that later.
7. **In-flight work:** `aidlc pr find <n>` per item, and
   `git branch -r --sort=-committerdate`. Open PR → **In Review**. Recent
   commits on a branch → **In Progress**; the owner runs
   `aidlc claim <n> --no-branch` to keep their branch. List branches with no
   item.
8. **Show everything and wait:** areas, a summary per knowledge file, the
   "Working in this repo" section, the backlog table, in-flight work. Apply corrections.
9. **Apply:** per confirmed row, `aidlc add <n> --stage <Stage>` and
   `aidlc edit <n> --add-label area:<a> --add-label type:<t>` (no `type:` on
   Azure DevOps, where the work item type is the type), plus `needs-po` with a
   comment for each question. Commit (`#<n> knowledge baseline`) and
   `aidlc pr create <n> --title "Adopt aidlc: knowledge baseline"`. The PR
   lists the questions, the items to close, and what was read deeply, skimmed
   and skipped.
10. **Report:** areas, items per stage, items to close, open questions, the PR
    link. The knowledge PR needs a careful review: every later task relies on
    it. Suggest each teammate asks their assistant "teach me aidlc".

## Rules

- Never invent behaviour: cite a path, mark `(unverified)`, or ask.
- No application code changes during adoption.
- Don't close, delete or rewrite existing issues; propose, people act.
- A small, correct baseline beats a complete-looking one.
