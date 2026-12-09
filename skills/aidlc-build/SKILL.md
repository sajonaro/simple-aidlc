---
name: aidlc-build
description: Claim a Ready story, task or bug, implement it test-first on its own branch, keep knowledge/ in sync, and open a PR linked to the issue. Use when starting to code any backlog item.
---

# aidlc-build: from Ready to an open PR

## Input

An item number. If none is given, run `.aidlc/bin/aidlc board` and suggest
the top unassigned item in **Ready** (the PO orders Ready by priority).

## Steps

1. **Claim.** `.aidlc/bin/aidlc claim <n>`. It refuses if the item is not
   Ready, is someone else's, or is blocked; do not use `--force` unless the
   user tells you to. It creates the branch `<n>-<slug>`. If it prints an area
   warning, show it to the user and suggest they talk to that person.
2. **Load context.** `.aidlc/bin/aidlc show <n> --comments` (including the plan, if
   `aidlc-plan` ran), the cited `knowledge/` sections, and the code around the
   change. For a non-trivial story with no plan, run the `aidlc-plan` steps
   first.
3. **Build test-first, one AC at a time.** Write the failing test named after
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
6. **Verify.** Run the full test suite and linters. Check each AC one last
   time against the running behaviour where possible.
7. **Open the PR.** `git push -u origin HEAD`, then
   `.aidlc/bin/aidlc pr create <n> --title "<story title>" --body-file <tmp>`.
   Fill the body from the repo's PR template (`.github/`, `.gitlab/` or
   `.azuredevops/`) with the AC → test table. The CLI adds the link to the
   item for this host and moves the item to In Review.

## Rules

- No item, no work. No claim, no branch.
- Never push to `main`, never merge your own PR, never edit someone else's
  claimed branch.
- A red test suite is never "done, except for...".
