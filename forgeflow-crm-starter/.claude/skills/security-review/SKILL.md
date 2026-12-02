---
name: security-review
description: Review a ForgeFlow feature or integration for privacy, prompt injection, excessive permissions, unsafe side effects and approval bypass risks.
context: fork
---

# ForgeFlow Security Review

Review the requested scope without assuming that prompts alone enforce security.

Check:
- Authentication, role permissions and service identity scope.
- Secrets and token storage; no secrets in source, prompts, logs or test fixtures.
- Customer PII minimisation, retention and access.
- Untrusted inbound content and prompt-injection resistance.
- Tool permissions and absence of generic unrestricted execution.
- Inventory and commercial claim provenance/freshness.
- Human approval binding to exact draft version/content hash.
- Recipient consent/suppression and send-time revalidation.
- Idempotency and duplicate-send protection.
- Audit completeness without excessive sensitive logging.

For each finding report severity, affected component, attack/failure path, evidence, business impact and recommended remediation. Distinguish confirmed vulnerability from design concern or assumption. Do not claim a security certification.
