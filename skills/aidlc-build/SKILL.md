---
name: aidlc-build
description: Claim a Todo story, task or bug, implement it test-first on its own branch, keep .aidlc/knowledge/ in sync, and open a PR linked to the issue. Use when starting to code any backlog item.
---

# aidlc-build: from Todo to an open PR

`aidlc` means `.aidlc/bin/aidlc` (or the `aidlc_*` tools).
**Input:** an item number. None given: run `aidlc board` and suggest the top
unassigned item in Todo.

## Steps

1. **Claim:** `aidlc claim <n>`. It refuses items not in Todo, someone else's,
   or blocked; use `--force` only if the user says so. It creates branch
   `<n>-<slug>`. Show any area warning and suggest talking to that person.
2. **Load only what the plan's Context list names:** `aidlc show <n> --comments`,
   then exactly those files, `.aidlc/knowledge/` sections and items. No plan: start
   from the story's `area:*` row in `.aidlc/knowledge/architecture.md`, and for a
   non-trivial story run `aidlc-plan` first. Read more only when the work needs
   it, and note what you added.
3. **Baseline:** run the test suite before changing anything and note what
   already fails.
4. **Build test-first, one AC at a time:** a failing test named after the AC
   (`test_ac1_…`, `it("AC1: …")`), make it pass, refactor. Small commits:
   `#<n> AC1: <what>`.
5. **Stay in scope.** If the story is wrong, incomplete or bigger than thought:
   stop, `aidlc comment <n>`, add `needs-po` for product questions, tell the
   user.
6. **Keep `.aidlc/knowledge/` true** in the same branch when behaviour, a rule, a term
   or a design choice changed (an ADR in `.aidlc/knowledge/decisions/` for decisions).
7. **Record what you had to work out** that wasn't written down (a convention,
   a trap, a rule, a file missing from the Context list): a line or two with a
   path, where the next person looks (the area row or Conventions in
   `architecture.md`, `domain.md`, `glossary.md`; "Working in this repo" in
   `.aidlc/knowledge/README.md` only if every task needs it). If the user corrected you, ask "keep this for next time?" and, if
   yes, record it too, ending `(learned <date>, #<n>)`. Nothing missing:
   write nothing.
8. **Verify:** full test suite and linters; check each AC against the running
   behaviour where you can.
9. **Open the PR:** `git push -u origin HEAD`, then
   `aidlc pr create <n> --title "<story title>" --body-file <tmp>`. Fill the
   repo's PR template: the AC → test table and a **Knowledge** line (what steps
   6–7 added, or "none"). The item moves to In Review.

## Rules

- No claim, no branch. Never push to `main`, merge your own PR, or touch
  someone else's branch.
- A red test suite is never "done, except for…".
