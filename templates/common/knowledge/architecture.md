# Architecture

<!-- Surveyed: <commit sha> on <YYYY-MM-DD> by aidlc-adopt. Status reports flag
     areas whose folders changed a lot since. Update when you re-check an area. -->

## Shape
<Main components and how they talk. A small diagram is welcome.>

## Areas
Every source folder belongs to one area. Stories carry the matching
`area:<name>` label; agents go from the label straight to these folders.

| Area | Folders | What lives there | Contact |
|---|---|---|---|
| <billing> | <src/billing/, migrations/billing/> | <invoices, payments> | <@ann> |

## Quality targets
| Quality | Target |
|---|---|
| <Performance> | <p95 page load < 1 s> |

## Conventions
- <Where tests live, how to run them, naming, error handling, ...>
