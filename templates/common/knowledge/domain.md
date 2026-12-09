# Domain

## Entities
| Entity | What it is | Key states |
|---|---|---|
| <Invoice> | | draft → sent → paid / overdue |

## Business rules
| ID | Rule | Source |
|---|---|---|
| BR-1 | <An invoice becomes overdue 14 days after it is sent.> | #<issue> / <doc> |
