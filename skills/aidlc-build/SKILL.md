---
name: aidlc-build
description: Claim a Todo story, task or bug, implement it test-first on its own branch, keep knowledge/ in sync, and open a PR linked to the issue. Use when starting to code any backlog item.
---

# aidlc-build: from Todo to an open PR

## Input

An item number. If none is given, run `.aidlc/bin/aidlc board` and suggest
the top unassigned item in **Todo** (the PO orders Todo by priority).

## Steps

1. **Claim.** `.aidlc/bin/aidlc claim <n>`. It refuses if the item is not
   in Todo, is someone else's, or is blocked; do not use `--force` unless the
   user tells you to. It creates the branch `<n>-<slug>`. If it prints an area
   warning, show it to the user and suggest they talk to that person.
2. **Load the minimal context.** `.aidlc/bin/aidlc show <n> --comments`, then
   exactly what the plan's **Context** list names: those files, those
   `knowledge/` sections, those items. Not whole folders, not all of
   `knowledge/`. With no plan, take the story's `area:*` row in
   `knowledge/architecture.md` as the starting point; for a non-trivial story,
   run the `aidlc-plan` steps first. Read more only when the work demands it,
   and keep a note of what you added and why.
3. **Take a baseline, then build test-first, one AC at a time.** Run the
   test suite once before changing anything and note what already fails, so
   you never blame or hide a failure that was there before. Write the failing test named after
   the AC (`test_ac1_...` or `it("AC1: ...")`), make it pass, refactor. Commit
   small, with messages like `#<n> AC1: <what>`.
4. **Stay in scope.** Touch only what the story needs. If you discover the
   story is wrong, missing something, or bigger than thought: stop,
   `aidlc comment` on the item, add `needs-po` if it is a product question
   (`aidlc edit <n> --add-label needs-po`), and tell the user.
   Do not expand scope on your own.
5. **Keep knowledge true.** If behaviour, a business rule, a term or an
   architectural choice changed, update `knowledge/` in the same branch
   (ADR in `knowledge/decisions/` for decisions).
6. **Leave the next task cheaper.** Before the PR, ask: what did I have to
   work out that was not written down? A hidden convention, a trap, a rule
   the code enforces, a file that was missing from the Context list. Write
   each one, in a line or two with a path, where the next person looks first:
   the area's row or **Conventions** in `knowledge/architecture.md`, a rule in
   `knowledge/domain.md`, a term in `knowledge/glossary.md`. Only something
   every task needs goes into the project section of `AGENTS.md`. If nothing
   was missing, write nothing.
   **When the user corrected you** during the task ("no, we always…"), ask
   once: "Keep this for next time?" If yes, record it the same way, in the
   narrowest place that covers it, ending with `(learned <date>, #<n>)`.
7. **Verify.** Run the full test suite and linters. Check each AC one last
   time against the running behaviour where possible.
8. **Open the PR.** `git push -u origin HEAD`, then
   `.aidlc/bin/aidlc pr create <n> --title "<story title>" --body-file <tmp>`.
   Fill the body from the repo's PR template (`.github/`, `.gitlab/` or
   `.azuredevops/`) with the AC → test table and a **Knowledge** line listing
   what you added in step 5 and 6 (or "none"). The CLI adds the link to the
   item for this host and moves the item to In Review.

## Rules

- No item, no work. No claim, no branch.
- Never push to `main`, never merge your own PR, never edit someone else's
  claimed branch.
- A red test suite is never "done, except for...".
