# Knowledge base: index

The product's single source of truth, kept in the same PR as the code that
changes it. **Agents read this index first, then only the sections a task
needs**, never the whole folder.

| File | Read it when | Holds |
|---|---|---|
| `product.md` | writing or judging a story | vision, users (actors), goals, what we deliberately don't do |
| `glossary.md` | naming anything (stories, code, UI) | every domain term, one meaning each |
| `domain.md` | a story touches business behaviour | entities and states, business rules `BR-n` with their source |
| `architecture.md` | planning or building | components, the **Areas** table (label → folders), conventions, quality targets |
| `decisions/` | something looks odd, or you're about to choose | one short ADR per decision; titles say what was decided |

## Rules that keep it useful

- **One home per fact.** Link to it (`knowledge/domain.md#business-rules`,
  `BR-3`), don't copy it. If two places disagree, fix one in the same PR.
- **Short files.** Aim for under ~200 lines each. When a file grows past that,
  split it by topic and add a line to this index.
- **Stable headings.** Stories and plans link to sections by heading, so
  rename a heading only together with the links to it.
- **Evidence.** Rules and conventions cite where they come from: a code path,
  an issue, a document. Unconfirmed claims are marked `(unverified)`.
- **Learned, dated.** Lessons from tasks and corrections are one or two lines,
  in the section where the next person looks, with `(learned YYYY-MM-DD, #n)`.
