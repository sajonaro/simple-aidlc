# Knowledge base

> This repo works with [aidlc](https://github.com/sajonaro/simple-aidlc). Its
> tooling (`.aidlc/`) is not in git: after cloning, developers run once, in the
> repo root:
>
> ```bash
> curl -fsSLO https://raw.githubusercontent.com/sajonaro/simple-aidlc/main/install.sh
> sh install.sh               # Cursor user? sh install.sh --ai-harness cursor
> .aidlc/bin/aidlc setup       # connects your clone to the team's board
> ```

The product's memory. **Read this index, then only the sections a task needs.**
Update it in the same PR as the code that changes it.

| File | Read it when | Holds |
|---|---|---|
| `product.md` | writing or judging a story | vision, users, goals, what we won't do |
| `glossary.md` | naming anything | each domain term, one meaning |
| `domain.md` | touching business behaviour | entities and states, business rules `BR-n` |
| `architecture.md` | planning or building | areas (label → folders), conventions, components |
| `decisions/` | something looks odd, or you're choosing | one short ADR per decision |

## Rules

- **One home per fact:** link to it (`domain.md#business-rules`, `BR-3`), don't copy it.
- **Short:** under ~200 lines a file; split by topic and add it here.
- **Stable headings:** stories link to them; rename together with the links.
- **Evidence:** cite a code path, issue or document; mark guesses `(unverified)`.
- **Lessons:** a line or two where the next person looks, `(learned YYYY-MM-DD, #n)`.

## Working in this repo

<!-- Exact build, test and lint commands, and traps (a misleading folder, a test
     needing a service, a generated file). aidlc-adopt drafts this. -->
