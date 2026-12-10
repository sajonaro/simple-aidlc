# aidlc: how work happens in this repo

The process is `.aidlc/docs/process.md`; read it before shaping or building.
Someone new, or "how does aidlc work?": run `.aidlc/bin/aidlc guide` and follow
the `aidlc-guide` workflow.

- **The board** (GitHub, GitLab or Azure DevOps) holds all work: Inbox →
  Shaping → Todo → In Progress → In Review → Done. Use `.aidlc/bin/aidlc` or the
  `aidlc_*` MCP tools, never `gh`, `glab` or `az`.
- **No item, no work.** Code only on a Todo item you claimed with
  `aidlc claim <n>`: one branch, one PR. Leave others' items and branches alone.
- **After a merge** the item stays In Review until it is accepted (the PO accepts
  work users will notice). Then `aidlc move <n> Done`, which also closes it.
- **Stay in scope.** If the story is wrong, stop, ask on the item, add
  `needs-po`.
- **`docs/knowledge/` is the product's memory.** Start from
  `docs/knowledge/README.md` (its "Working in this repo" section has the build
  and test commands) and read only what the task needs (`area:*` labels map to folders in
  `docs/knowledge/architecture.md`). Update it in the same PR, including anything
  you had to work out.

## Workflows

In Claude Code they are `/commands`; otherwise open
`.aidlc/skills/<name>/SKILL.md` and follow it.

| When | Workflow |
|---|---|
| someone new, "teach me aidlc", "what next?" | `aidlc-guide` |
| first time in a repo with existing code and issues | `aidlc-adopt` |
| a request, PRD or `docs/inbox/` file arrives | `aidlc-intake` |
| make a story ready, apply the PO's answers | `aidlc-refine` |
| plan a story | `aidlc-plan` |
| build a Todo item, open the PR | `aidlc-build` |
| review a PR | `aidlc-review` |
| status for the PO | `aidlc-status` |
