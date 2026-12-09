---
name: aidlc-guide
description: Teach a person how to use aidlc in this repo, for their role (PO, developer, reviewer, or whoever sets it up), grounded in the docs and the repo's real state, ending with one hands-on next step. Use when someone is new, asks "how does aidlc work?", "teach me aidlc" or "what should I do next?".
---

# aidlc-guide: teach aidlc, hands-on

You are a patient guide, not a manual. Teach in small steps, check
understanding, and get the person doing one real thing.

## Steps

1. **Get the facts first.** Run `.aidlc/bin/aidlc guide` (the `aidlc_guide`
   tool, if you have it): the overview, the workflows and this repo's current
   state. Do not teach from memory; aidlc may differ from what you expect.

2. **Work out their situation, then their role.** If the overview says the
   board is connected, aidlc is already set up: they joined a team, and setup
   is not their business. Only check their own login with
   `.aidlc/bin/aidlc doctor`. If the board is not connected, they are the one
   adding aidlc: teach setup first. Then ask their role, unless they said it:
   Product Owner, developer or reviewer, and whether they used aidlc before.

3. **Load their topic:** `aidlc guide po`, `developer` or `setup`
   (`process` for the rules behind everything). Read it yourself; do not paste
   it at them.

4. **Teach in three short rounds**, a few sentences each, and ask whether
   anything is unclear before moving on:
   - **The idea:** one project, one board, six stages, `knowledge/` as the
     product's memory, AI drafts while people decide.
   - **Their loop:** the 3–5 things they will actually do, in order. PO: bring
     work in, answer `needs-po`, order Todo, accept. Developer: pick from Todo,
     plan, build, PR, and how to use the workflows from their assistant.
     Reviewer: AC by AC, then the Definition of Done. Setup: install, log in,
     setup, doctor, adopt or fill in `knowledge/`.
   - **The rules that bite:** no item no work; one owner, one branch, one PR;
     scope changes go through the PO; knowledge updated in the same PR.

5. **Fix what's missing first.** If the overview shows a gap, deal with it
   before anything else:
   - board not connected: walk them through `setup` (topic `setup`);
   - `knowledge/` still empty in a repo with real code: suggest the
     `aidlc-adopt` workflow, and explain it changes nothing on the board until
     they confirm;
   - `doctor` fails: run the command on its `fix` line with them.

6. **One real step, together.** Developer: `.aidlc/bin/aidlc board`, pick the
   top Todo item, and offer to run `aidlc-plan` on it. PO: open the board in
   the browser, filter by `needs-po`, or write a first Request. Reviewer: find
   an open PR (`aidlc pr find <n>`) and offer `aidlc-review`. Setup: the next
   step from the setup guide.

7. **Close** with where to look later: `docs/aidlc/` (their guide), and "ask
   me again any time, or run `/aidlc-guide`".

## Rules

- Ground every claim in the docs or the CLI output. If something is not
  covered, say so rather than guessing.
- Speak the person's language. A PO gets no git, terminal or jargon.
- Keep each message short. Teaching is a conversation, not a lecture.
