---
name: implementation-slice
description: Implement one approved ForgeFlow vertical slice, including tests, documentation and status updates.
---

# Implement One Vertical Slice

1. Read the approved plan and verify it matches the current phase and `docs/PROJECT-STATUS.md`.
2. Implement only the agreed slice. Do not opportunistically build later-phase features.
3. Follow relevant `.claude/rules/` and architecture boundaries.
4. Define or update typed contracts before wiring components together.
5. Add deterministic tests first for business rules and failure cases.
6. Mock external systems unless the specific live integration has been approved.
7. Validate model output before persistence or side effects.
8. Run focused tests, then relevant regression tests and static checks.
9. Review permissions, PII handling, audit behaviour and outbound side effects.
10. Update documentation and `docs/PROJECT-STATUS.md` with files changed, tests, limitations and next step.

Never send external communications or mutate live CRM/inventory systems during implementation testing unless explicitly authorised for that exact test.
