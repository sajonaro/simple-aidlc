# The AI-DLC process

One page. If something here and a skill disagree, this page wins.

## Why

Several people, each with an AI agent, working on one product. Without a shared
process that becomes a bunch of individual vibe-coders overwriting each other.
This process makes it one project:

- **One backlog everyone can see:** items on one board, on whichever host the
  project lives: GitHub, GitLab or Azure DevOps.
- **One source of product truth:** `knowledge/`, plain Markdown in the repo.
- **One way to move work:** every item passes the same stages and gates, and
  the `aidlc` CLI does the moving, so people and agents do it the same way.
- **The PO steers through the board and items alone.** They never need git,
  a terminal or an IDE.

## Roles

| Role | Does | Where |
|---|---|---|
| **PO** (Product Owner) | Brings requests and documents, answers questions, accepts stories, sets priority | Board, items, comments, `inbox/` via the host's web UI |
| **Shaper** (any dev, or the PO with an AI chat) | Turns requests into epics and stories (`aidlc-intake`, `aidlc-refine`) | Agent + items |
| **Builder** (dev + AI agent) | Plans, builds, tests, opens the PR (`aidlc-plan`, `aidlc-build`) | Agent + branch + PR |
| **Reviewer** (another dev + AI) | Reviews the PR against the story (`aidlc-review`) | PR |
| **AI agent** | Drafts everything, never decides scope or merges | Wherever it is invoked |

One person may hold several roles. AI drafts; a named human owns every
decision. New to the team? Ask your AI assistant "teach me aidlc": it walks
you through your role in this repo.

## Where it runs

The process is the same on every host; only the storage differs. Agents never
call the host directly: they use `aidlc`, which talks to the host's CLI from
inside a Docker container, so nobody installs Python or host tools.

| | GitHub | GitLab | Azure DevOps |
|---|---|---|---|
| Items | Issues | Issues | Work items (type per `type:`) |
| Board column = stage | Project field `Stage` | Scoped label `stage::<Stage>` | Tag `stage:<Stage>` + mapped State |
| Labels (`type:`, `area:`, `needs-po`) | Labels | Labels | Tags (type = work item type) |
| PO request form | Issue form | Issue template | New work item, tags `aidlc` + `stage:Inbox` |
| Link PR to item | `Closes #n` | `Closes #n` | Linked work item |
| Host CLI used by `aidlc` | `gh` | `glab` | `az` + azure-devops extension |

## Work items

| Type | What it is | Size |
|---|---|---|
| `type:request` | Raw input: an idea, a PRD, a customer complaint. Written by anyone, in any form. | any |
| `type:epic` | An outcome worth having, split into stories. Lists its stories as a checklist. | weeks |
| `type:story` | A user-visible slice with acceptance criteria someone can test. | 1–3 days |
| `type:task` | Technical work inside a story when the story needs more than one PR. | ≤ 1 day |
| `type:bug` | Something that does not work as agreed. Treated like a story. | ≤ 1 day |

Every story and bug carries one or more `area:<name>` labels (for example
`area:billing`, `area:web`). Areas are how the CLI warns two people working on
the same part of the code.

## Stages (the board columns)

![How work moves: the PO and the team hand work across six board stages, with Definition of Ready and Definition of Done as gates](img/aidlc-flow.svg)

| Stage | Means | Who moves it out | Exit gate |
|---|---|---|---|
| **Inbox** | Captured, not looked at yet | Shaper, at triage | Someone ran `aidlc-intake` on it |
| **Shaping** | Being turned into stories; questions open | Shaper, with PO | **Definition of Ready** |
| **Todo** | Can be picked up by anyone, no questions left | Builder (`aidlc claim`) | Claimed |
| **In Progress** | One owner, one branch | Builder | PR open, linked with `Closes #n` |
| **In Review** | PR under review | Reviewer | **Definition of Done**, PR merged |
| **Done** | Merged and accepted | (automatic on merge) | — |

Two labels sit across stages: `needs-po` (waiting for a PO answer) and
`blocked` (cannot move; the comment says why).

### Definition of Ready (story, task, bug)

- [ ] Title says what the user gets, not what the code does.
- [ ] "As a… I want… so that…" names a real actor from `knowledge/product.md`.
- [ ] Acceptance criteria numbered `AC1…ACn`, each one testable
      (Given / When / Then) and each one observable without reading the code.
- [ ] Out of scope is written down.
- [ ] No open questions: nothing labelled `needs-po`.
- [ ] At least one `area:*` label. Dependencies are linked.
- [ ] Small: fits in 1–3 days, otherwise split.
- [ ] Words match `knowledge/glossary.md`; new terms were added there.

### Definition of Done

- [ ] Every AC has a test or a written manual check, named `AC1…` in the PR.
- [ ] CI is green. No unrelated changes in the diff.
- [ ] `knowledge/` updated if behaviour, rules or terms changed; an ADR exists
      for any decision someone will ask "why?" about later.
- [ ] Anything the builder had to work out that was not written down is now in
      `knowledge/` (a convention, a trap, a rule), in a line or two with a path.
- [ ] Reviewed by a human who did not write it.
- [ ] The PO (or their delegate) accepted it, for user-visible stories.

## Rules that keep it one project

1. **No item, no work.** Every branch starts from a Todo item via
   `aidlc claim <n>`. Agents refuse to start work without one.
2. **One owner per item.** Claiming assigns you. Someone else's item is theirs;
   ask before touching it.
3. **One story, one branch, one PR.** Branch `<n>-<slug>`, PR says `Closes #n`.
   Small PRs, merged daily if possible.
4. **Watch the area warning.** When `aidlc claim` says the area is in flight,
   talk to that person before touching shared code.
5. **Scope changes go through the PO.** If the build shows a story is wrong,
   stop, comment on the item, add `needs-po`. Do not silently change scope.
6. **The knowledge base is updated with the code, not after it.**
7. **AI drafts carry `ai-draft`** until a human has read and fixed them.

## How the PO works

Browser only. Step by step, per host and with a picture of the board:
[po-guide.md](po-guide.md).

1. **Bring things in:** a *Request* item, or a document uploaded into `inbox/`.
2. **Answer questions:** items labelled `needs-po`; reply, then remove the label.
3. **Steer:** the order of **Todo** is the priority; the top is built first.
4. **Accept:** user-visible items in **In Review** wait for your 👍.
5. **Read the weekly status** that `aidlc-status` writes.

Developers and reviewers: [developer-guide.md](developer-guide.md).

## Starting in an existing project

The process is the same; only the starting point differs. Once, one developer
runs `aidlc-adopt` with an AI assistant. It drafts `knowledge/` from the code
(with a source path for every claim), defines the `area:*` labels and the
folders they cover, puts the open issues on the board, and moves in-flight work
to In Progress or In Review. All of it lands in one PR. The team reviews that
PR as carefully as code, because every later task builds on it. The PO decides
which old issues to close.

## Rhythm (suggested)

- **Daily, async:** move your cards; the board is the stand-up.
- **Weekly, 30 min, PO + team:** walk Shaping and Todo top to bottom, answer
  `needs-po`, re-order Todo.
- **When a document arrives:** someone runs `aidlc-intake` within a day.
