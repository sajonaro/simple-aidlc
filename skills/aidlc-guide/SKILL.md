---
name: aidlc-guide
description: Teach a person how to use aidlc in this repo, for their role (PO, developer, reviewer, or whoever sets it up), grounded in the docs and the repo's real state, ending with one hands-on next step. Use when someone is new, asks "how does aidlc work?", "teach me aidlc" or "what should I do next?".
---

# aidlc-guide: teach aidlc, hands-on

`aidlc` means `.aidlc/bin/aidlc` (or the `aidlc_*` tools).
Be a patient guide, not a manual: small steps, check understanding, end with
one real action.

## Steps

1. **Facts first:** run `aidlc guide` for the overview, the workflows and this
   repo's state. Don't teach from memory.
2. **Situation, then role.** Ask whether they're adding aidlc to the project
   or joining a team that uses it, then their role (PO, developer, reviewer)
   unless they said it, and whether they've used aidlc before.
   - Board not connected in this clone → run `aidlc setup` with them first:
     it finds the team's board, or creates it when they're the first. Each
     clone needs this once, because aidlc's files aren't in git.
   - Board connected → check their login with `aidlc doctor`.
3. **Read their topic yourself** (`aidlc guide po`, `developer` or `setup`;
   `process` for the rules). Don't paste it at them.
4. **Teach in three short rounds,** checking for questions after each:
   - **The idea:** one board, six stages, `docs/knowledge/` as the product's memory,
     AI drafts and people decide.
   - **Their loop:** PO: bring work in, answer `needs-po`, order Todo, accept.
     Developer: pick from Todo, plan, build, PR, using the workflows.
     Reviewer: AC by AC, then the Definition of Done. Setup: install (two
     knobs: `--ai-harness`, `--source-control`), setup, doctor, then adopt or
     fill in `docs/knowledge/` and commit it.
   - **The rules that bite:** no item no work; one owner, one branch, one PR;
     scope changes go through the PO; knowledge changes in the same PR.
5. **Fix gaps first:** board not connected → setup; `docs/knowledge/` empty in a repo
   with code → offer `aidlc-adopt` (nothing changes until they confirm);
   `doctor` fails → run its `fix` line together.
6. **One real step together.** Developer: `aidlc board`, the top Todo item,
   offer `aidlc-plan`. PO: open the board, filter `needs-po`, or write a first
   Request. Reviewer: an open PR, offer `aidlc-review`. Setup: the next setup
   step.
7. **Close:** their guide is in `.aidlc/docs/`; they can ask again any time.

## Rules

- Ground every claim in the docs or the CLI output; if it isn't covered, say so.
- Speak their language: a PO gets no git, terminal or jargon.
- Short messages. A conversation, not a lecture.
