# Knowledge base

The product's single source of truth. Agents read it before shaping or
building anything, and update it in the same PR as the code that changes it.

| File | Holds |
|---|---|
| `product.md` | Vision, users (actors), goals, what we deliberately do not do |
| `glossary.md` | Every domain term, one meaning each |
| `domain.md` | Entities, their states, and business rules (`BR-n`) |
| `architecture.md` | System shape, main components, quality targets, conventions |
| `decisions/` | One short ADR per decision someone will ask "why?" about |

Keep files short and factual. Link, don't copy. When two places disagree,
fix one of them in the same PR.
