# Working on aidlc

For anyone, person or AI assistant, changing **aidlc itself**. Product repos
get their own instructions from `templates/AGENTS.md` (installed as `.aidlc/AGENTS.md`).

## Map

- `docs/`: everything for people (installed as `.aidlc/docs/`)
- `skills/<name>/SKILL.md`: the workflows assistants follow
- `lib/aidlc_cli/`: the CLI, host adapters (`providers/`), MCP server
  (`mcp.py`), `aidlc guide` (`guide.py`)
- `bin/aidlc`, `docker/`, `install.sh`, `uninstall.sh`: launcher, toolbox
  image, installer, uninstaller
- `templates/`: copied into product repos (`common/`, plus one host folder)
- `tests/`: offline unit tests

## Rules

1. **`docs/process.md` is the source of truth.** Skills, templates and the CLI
   must agree with it; change them together.
2. **Mechanics in code, judgement in skills.** `lib/` is deterministic and
   standard-library only. Skills call `.aidlc/bin/aidlc`, never `gh`, `glab` or
   `az`. A new host need is a CLI command plus a method on all three providers.
3. **Skills use installed paths:** `.aidlc/bin/aidlc`, `.aidlc/docs/process.md`,
   `.aidlc/knowledge/`. Nothing assistant-specific.
4. **Docs links stay inside `docs/`** (they must work from `.aidlc/docs/`). A new
   guide also needs an entry in `guide.TOPICS`.
5. **Diagrams are SVGs** in `docs/img/`, drawn with the dd skill (mauve). No
   ASCII diagrams.
6. **Users need only Docker.** The code is mounted into the image, not baked
   in. In `install.sh`, everything runs inside `main()` (called last) and
   Docker reads `/dev/null`, because stdin is the script.
7. **Every shell call goes through `core.run()`**, so tests can stub it.

## Test

```bash
bin/aidlc exec python3 -m unittest discover -s tests -t .   # or plain python3, with local Python
```
