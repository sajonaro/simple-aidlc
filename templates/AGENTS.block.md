## AI-DLC: how work happens in this repo

This repo follows the AI-DLC process in `docs/aidlc/process.md`. Read it before
shaping or building anything. Guides for people are next to it. When someone
is new or asks how aidlc works, run `.aidlc/bin/aidlc guide` and follow the
`aidlc-guide` workflow. In short:

- **Backlog:** items on the board of this repo's host: GitHub, GitLab or Azure
  DevOps (see `.aidlc/config.json`). Always go through `.aidlc/bin/aidlc`,
  never the host's own CLI, so every host behaves the same.
  Stages: Inbox → Shaping → Todo → In Progress → In Review → Done.
- **Product truth:** `knowledge/`. Start from its index, `knowledge/README.md`,
  and read only the sections the task needs. A story's `area:*` label maps to
  folders in `knowledge/architecture.md#areas`. Update `knowledge/` in the same
  PR when behaviour, rules or terms change, and record what you had to work out
  that was not written down.
- **No item, no work.** Start coding only on a Todo item claimed with
  `.aidlc/bin/aidlc claim <n>`, on its own branch, with a PR that says
  `Closes #<n>`. Do not touch items or branches claimed by someone else.
- **Stay in scope.** If the story is wrong or incomplete, stop and ask on the
  item (label `needs-po`); never expand scope silently.
- **Mechanics go through the CLI** (`.aidlc/bin/aidlc --help`): show, new,
  edit, comment, stage moves, claims, board, overlap, pr create/view/diff/comment.
  If you have the `aidlc_*` MCP tools (`aidlc_claim`, `aidlc_move`, ...), you
  may use them in place of the CLI: they run the same commands.

### Workflows (skills)

Each workflow is a Markdown file. Claude Code exposes them as skills
(`/aidlc-intake` ...) and Cursor as commands; any other agent: open the file
and follow it.

| When | Workflow |
|---|---|
| "Teach me aidlc", someone new, "what should I do next?" | `.aidlc/skills/aidlc-guide/SKILL.md` |
| Existing project: first-time onboarding (run once) | `.aidlc/skills/aidlc-adopt/SKILL.md` |
| New request, PRD, notes or file in `inbox/` | `.aidlc/skills/aidlc-intake/SKILL.md` |
| Get a Shaping story into Todo, apply PO answers | `.aidlc/skills/aidlc-refine/SKILL.md` |
| Plan a story before building | `.aidlc/skills/aidlc-plan/SKILL.md` |
| Build a Todo item, open the PR | `.aidlc/skills/aidlc-build/SKILL.md` |
| Review a PR against its story | `.aidlc/skills/aidlc-review/SKILL.md` |
| Status report for the PO | `.aidlc/skills/aidlc-status/SKILL.md` |
