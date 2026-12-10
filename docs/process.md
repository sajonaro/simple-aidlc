# The aidlc process

The rules everyone shares. If a workflow and this page disagree, this page wins.

Several people, each with an AI assistant, build one product: one board
everyone sees, one `.aidlc/knowledge/` folder as the product's memory, and one way to
move work. AI drafts; a named person makes every decision.

![How work moves: the PO and the team hand work across six board stages, with Definition of Ready and Definition of Done as gates](img/aidlc-flow.svg)

## Who does what

- **Product Owner:** brings requests, answers questions, orders Todo, accepts
  finished work. Browser only: [po-guide.md](po-guide.md).
- **Developer:** shapes requests into stories, plans and builds them, opens the
  PR. [developer-guide.md](developer-guide.md).
- **Reviewer:** another developer, checks the PR against the story.
- **AI assistant:** drafts all of the above; never decides scope, never merges.

One person can hold several roles. New? Ask your assistant "teach me aidlc".

## The stages

| Stage | Means | Leaves when |
|---|---|---|
| **Inbox** | new, not looked at yet | someone turns it into stories (`aidlc-intake`) |
| **Shaping** | being shaped into stories, questions may be open | it meets the **Definition of Ready** |
| **Todo** | ready; the order is the PO's priority | a developer claims it |
| **In Progress** | one owner, one branch | the PR is open |
| **In Review** | the PR is being checked | it meets the **Definition of Done** and is merged |
| **Done** | merged and accepted | |

Two labels can sit on any card: **`needs-po`** (waiting for the PO's answer)
and **`blocked`** (can't move; the comment says why).

## Kinds of work

| Type | What | Size |
|---|---|---|
| `request` | raw input: an idea, a PRD, a complaint, in any form | any |
| `epic` | an outcome, split into stories it lists | weeks |
| `story` | a slice users notice, with testable acceptance criteria | 1–3 days |
| `task` | part of a story that needs more than one PR | ≤ 1 day |
| `bug` | something that doesn't work as agreed; handled like a story | ≤ 1 day |

Stories and bugs carry `area:<name>` labels (`area:billing`). Areas map to
folders in `.aidlc/knowledge/architecture.md`, and warn two people working in the same
place.

## Definition of Ready (story, task, bug)

- [ ] Title says what the user gets, not what the code does.
- [ ] "As a… I want… so that…" names a real actor from `.aidlc/knowledge/product.md`.
- [ ] Acceptance criteria numbered `AC1…ACn`, each testable (Given / When /
      Then) and observable without reading the code.
- [ ] Out of scope is written down.
- [ ] No open questions: nothing labelled `needs-po`.
- [ ] At least one `area:*` label. Dependencies are linked.
- [ ] Small: fits in 1–3 days, otherwise split.
- [ ] Words match `.aidlc/knowledge/glossary.md`; new terms were added there.

## Definition of Done

- [ ] Every AC has a test or a written manual check, named `AC1…` in the PR.
- [ ] CI is green. No unrelated changes in the diff.
- [ ] `.aidlc/knowledge/` updated if behaviour, rules or terms changed; an ADR exists
      for any decision someone will ask "why?" about later.
- [ ] Anything the builder had to work out that was not written down is now in
      `.aidlc/knowledge/`, in a line or two with a path.
- [ ] Reviewed by a person who did not write it.
- [ ] The PO accepted it, for work users will notice.

## Rules

1. **No item, no work.** Every branch starts from a Todo item, claimed with
   `aidlc claim <n>`.
2. **One owner per item.** Someone else's item is theirs; ask before touching it.
3. **One item, one branch, one PR.** Branch `<n>-<slug>`; small PRs, merged
   often.
4. **Busy area? Talk first.** When `claim` warns that someone works in the same
   area, speak to them before touching shared code.
5. **Scope changes go through the PO.** If a story turns out wrong, stop,
   comment, add `needs-po`. Never change scope quietly.
6. **Knowledge changes with the code**, in the same PR, not after.
7. **AI drafts carry `ai-draft`** until a person has read and fixed them.

## Rhythm

- **Daily:** keep your cards current; the board is the stand-up.
- **Weekly, 30 minutes, PO and team:** walk Shaping and Todo top to bottom,
  answer `needs-po`, reorder Todo.
- **When a document arrives:** someone runs `aidlc-intake` within a day.
- **Existing project:** once, at the start, someone runs `aidlc-adopt`. The
  team reviews its knowledge PR like code; the PO decides which old issues to
  close.

How each host stores all this: [reference.md](reference.md).
