---
name: aidlc-adopt
description: Bring aidlc into a project that already has code, issues and work in flight - draft knowledge/ from the code, define area labels mapped to folders, put the existing backlog on the board, and attach in-flight work. Run once, after install and setup, when the repo is not new.
---

# aidlc-adopt: onboard an existing project

The code already holds most of the knowledge; your job is to make it explicit,
small and checkable, then put the existing work on the board. You draft; the
team reviews everything in one PR. Read `docs/aidlc/process.md` first.

## Before you start

- `.aidlc/bin/aidlc doctor` passes (install and setup are done).
- Tell the user what you will do (survey, knowledge, areas, backlog, in-flight
  work, PR) and that nothing on the board changes until they confirm.

## Steps

1. **Track the work like any other.**
   `.aidlc/bin/aidlc new --type task --title "Adopt aidlc: knowledge baseline and backlog" --stage Todo --label ai-draft`,
   then `.aidlc/bin/aidlc claim <n>`. Everything below happens on that branch.

2. **Survey the code, cheaply.** Read in this order and stop when you have
   enough: README and existing docs; build and dependency files; the top two
   levels of the folder tree; CI config; test layout; entry points (main,
   routes, handlers, jobs); `git log --since=6.months --stat` for what changes
   often; `git shortlog -sn --since=6.months` for who works where. For a large
   repo, explore one top-level folder at a time (in a sub-agent if you have
   them) and keep only a few lines of notes per folder. Do not read every file.
   Skip generated, vendored and build output (`node_modules/`, `dist/`,
   lockfiles, migrations' bodies). Keep a list of what you read **deeply**,
   what you **skimmed**, and what you **skipped**: it goes into the PR.

3. **Define the areas.** Propose 4–10 `area:<name>` labels, each mapped to the
   folders it covers, named the way the team talks (`billing`, `web`, `auth`),
   not after technical layers. Every source folder belongs to exactly one area.

4. **Draft `knowledge/`.** Write only what the code or docs show, and cite the
   source path for every rule and entity. Anything you inferred but could not
   confirm is marked `(unverified)`; anything only a person can know is a
   question in the PR description.
   - `architecture.md`: the components and how they talk, the **Areas** table
     (area, folders, what lives there, main contact from the shortlog), and
     **Conventions**: how to build, run and test, where tests live, naming,
     error handling.
   - `domain.md`: entities and their states, business rules (`BR-n`) found in
     validation, state machines and permission checks, each with a code path.
   - `glossary.md`: domain terms as the code and UI name them; flag synonyms
     (two names, one thing) as questions.
   - `product.md`: vision, users and goals from the README and docs. Leave
     anything unknown as a question for the PO rather than guessing.
   - `decisions/`: one short ADR only for big choices that are plainly visible
     (framework, database, hosting), status `accepted (recorded during adoption)`.
   - `README.md` (the index): keep its table in step with the files.
   Keep each file short (under ~200 lines); summaries with paths beat copied
   detail. Put the survey line at the top of `architecture.md`:
   `<!-- Surveyed: <git rev-parse --short HEAD> on <date> by aidlc-adopt -->`.

5. **Add a short project section to `AGENTS.md`**, outside the aidlc block,
   holding only what an agent cannot learn by reading the code: the exact
   build, test and lint commands; traps (a misleading folder, a test that
   needs a service running, a generated file not to edit); and one line
   pointing to `knowledge/README.md`. Five to fifteen lines, no description of
   the file layout: agents read the repo themselves, and this file costs
   context in every session.

6. **Plan the backlog.** `.aidlc/bin/aidlc list --untracked --json` lists open
   items that are not on the board. Propose one line each, as a table:

   | # | Title | Type | Areas | Stage | Why |
   |---|---|---|---|---|---|
   | 41 | Export fails on big orders | bug | billing | Todo | clear repro, testable |
   | 17 | Better dashboards | request | web | Inbox | vague, needs intake |
   | 9 | Old IE support | — | — | leave off | stale for 2 years; ask the PO |

   Rules: **Todo** only when it already meets the Definition of Ready (rare);
   **Shaping** when it is a real story that needs acceptance criteria;
   **Inbox** for raw requests; **leave off** for stale or duplicate items,
   listed for the PO to close. Do not rewrite issue bodies here: `aidlc-refine`
   does that later, one item at a time.

7. **Match in-flight work.** For each item, `.aidlc/bin/aidlc pr find <n>`; and
   `git branch -r --sort=-committerdate` for recent branches. An item with an
   open PR goes to **In Review**; one with recent commits on a branch goes to
   **In Progress**, and its owner runs `aidlc claim <n> --no-branch` to take
   it formally while keeping their own branch. Items in review are not
   claimed; their PR already names the author. List branches with no item: their owners create one, or the
   branch is finished outside the process.

8. **Show the user everything and wait for confirmation:** the areas, a
   summary of each knowledge file, the AGENTS.md section, the backlog table
   and the in-flight list. Change what they correct.

9. **Apply.** For each confirmed backlog row:
   `.aidlc/bin/aidlc add <n> --stage <Stage>`, then
   `.aidlc/bin/aidlc edit <n> --add-label type:<t> --add-label area:<a>`
   (and `--add-label needs-po` with a comment for each question). Commit the
   knowledge and AGENTS.md changes (`#<n> knowledge baseline`), then
   `.aidlc/bin/aidlc pr create <n> --title "Adopt aidlc: knowledge baseline"`.
   The PR description lists the questions for the team and the PO, the items
   to close, and what was read deeply, skimmed and skipped, so reviewers know
   which claims rest on a thin reading.

10. **Report:** areas created, items put on the board per stage, items
    proposed for closing, open questions, and the PR link. Remind the team
    that the knowledge PR needs a careful human review: every later task
    relies on it. Then suggest each teammate asks their assistant "teach me
    aidlc" (the `aidlc-guide` workflow) to learn their part.

## Rules

- Never invent behaviour. Cite a path, mark it `(unverified)`, or ask.
- Do not change application code during adoption.
- Do not close, delete or rewrite existing issues; propose, and let people act.
- Prefer a small, correct baseline to a complete-looking one. The knowledge
  base grows with every task from here on.
