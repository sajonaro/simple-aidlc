# AGENTS.md: the aidlc framework repo

This repo is the **source** of the aidlc process, not a project that uses it.

- `PROCESS.md`: the process. Skills, templates and the CLI must agree with it;
  change them together.
- `skills/<name>/SKILL.md`: assistant-neutral workflows. No assistant-specific
  paths in them; refer to installed paths (`.aidlc/bin/aidlc`,
  `.aidlc/PROCESS.md`, `knowledge/`).
- `bin/aidlc` + `lib/aidlc_cli/`: deterministic mechanics only (items, stage
  moves, claims, PRs, install). Standard library only; hosts are reached through
  their CLIs (`gh`, `glab`, `az`) in `lib/aidlc_cli/providers/`, one adapter
  each, all implementing `providers.Provider`. Anything requiring judgement
  belongs in a skill.
- Skills never call `gh`, `glab` or `az`; they call `.aidlc/bin/aidlc`. A new
  host need is a new CLI command plus an adapter method on all three providers.
- `templates/`: files copied into a project: `common/` always, plus
  `github/`, `gitlab/` or `azure/` for the project's host.
  `templates/AGENTS.block.md` is merged into the project's AGENTS.md.
- `img/`: diagrams (SVG, drawn with the dd diagram skill, mauve style). No ASCII
  diagrams in docs; update the SVG when the process changes.
- Tests: `python3 -m unittest discover -s tests -t .`. Keep every shell call
  behind `core.run()` so tests can stub it.
