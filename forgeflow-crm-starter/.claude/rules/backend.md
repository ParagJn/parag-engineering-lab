---
paths:
  - "backend/**/*.py"
  - "**/api/**/*.py"
---

# Backend engineering rules

- Keep domain logic independent from FastAPI, database ORM and provider SDKs.
- Use typed request/response models and explicit validation at system boundaries.
- Keep inventory arithmetic, permission checks, consent checks, follow-up scheduling and approval enforcement deterministic.
- Never expose unrestricted Odoo RPC, SQL or generic HTTP execution to an AI capability.
- Map external provider errors into the standard ForgeFlow error categories.
- Use idempotency for inbound events and outbound send operations.
- Use timezone-aware timestamps and explicit units of measure.
- Add tests for success, empty result, malformed input, permissions, timeout, partial failure and duplicate replay.
- Do not log secrets or unnecessary customer PII.
