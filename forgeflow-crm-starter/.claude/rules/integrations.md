---
paths:
  - "**/integrations/**/*.py"
  - "**/adapters/**/*.py"
---

# Integration rules

- Use provider-specific adapters that translate into canonical ForgeFlow contracts.
- Confirm Odoo version, edition, hosting and API entitlement before selecting an API.
- Never connect directly to an Odoo production database.
- Use dedicated least-privilege integration identities.
- Keep credentials in environment variables or an approved secret store.
- Preserve source IDs, source timestamps, correlation IDs and idempotency keys.
- Apply bounded retries only to transient/rate-limit conditions; do not blindly retry validation, permission or business-rule failures.
- Return partial results and structured diagnostic context without leaking secrets.
- Test pagination, rate limits, duplicate events, timeouts and concurrent updates.
