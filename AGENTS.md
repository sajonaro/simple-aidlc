# AGENTS.md: working on the aidlc repo

Instructions for AI assistants changing **aidlc itself**. (Product repos get
their own aidlc block in their AGENTS.md, from `templates/AGENTS.block.md`.)

## Layout

| Path | What | Rules |
|---|---|---|
| `docs/` | everything for people: `process.md`, `setup.md`, `reference.md`, `po-guide.md`, `developer-guide.md`, `img/` | Installed as `docs/aidlc/` in product repos: links stay relative inside `docs/`, never to the README or code. `aidlc guide <topic>` prints these files: a new guide needs an entry in `guide.TOPICS` |
| `docs/process.md` | the process | Skills, templates and the CLI must agree with it; change them together |
| `docs/img/` | diagrams (SVG) | Drawn with the dd diagram skill, mauve style. No ASCII diagrams; update the SVG when the process changes |
| `skills/<name>/SKILL.md` | the workflows | Assistant-neutral. Refer to installed paths (`.aidlc/bin/aidlc`, `docs/aidlc/process.md`, `knowledge/`). Never call `gh`, `glab` or `az`; call `.aidlc/bin/aidlc` |
| `lib/aidlc_cli/` | CLI, host adapters (`providers/`), MCP server (`mcp.py`), `aidlc guide` (`guide.py`) | Deterministic mechanics only; judgement belongs in a skill. Standard library only. A new host need = a CLI command + an adapter method on all three providers |
| `install.sh` | one-line installer for `curl … \| sh` | All work inside `main()`, called last (a cut-off download runs nothing); Docker gets `</dev/null` (stdin is the script) |
| `bin/aidlc`, `docker/Dockerfile` | POSIX `sh` launcher and toolbox image | Users need only Docker. Code is mounted, not baked in. `AIDLC_NATIVE=1` uses local Python |
| `templates/` | copied into product repos: `common/` always, plus `github/`, `gitlab/` or `azure/` | `AGENTS.block.md` is merged into the product's AGENTS.md |
| `tests/` | unit tests, offline | Keep every shell call behind `core.run()` so tests can stub it |

## Tests

```bash
bin/aidlc exec python3 -m unittest discover -s tests -t .   # or without the prefix, with local Python
```
