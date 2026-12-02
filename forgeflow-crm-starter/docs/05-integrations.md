# 05 — Integration Strategy and Contracts

## General rules

- Integrate through supported APIs, webhooks or approved exports.
- Never access Odoo's production database directly or bypass its record rules.
- Use one adapter per external system; do not leak provider-specific fields into domain logic.
- Use a dedicated integration identity with least privilege.
- Store credentials in a secret manager or environment variables; never commit real keys.
- Record source IDs, event timestamps, correlation IDs and sync status.
- Use idempotency, bounded retries and explicit error categories.

## Odoo CRM discovery checklist

Confirm before implementation:
- Exact Odoo version and build.
- Odoo Online, Odoo.sh or self-hosted deployment.
- Edition/subscription and whether external API access is entitled.
- CRM, Sales, Inventory and custom modules in use.
- Lead/opportunity models, custom fields, stages, teams and ownership rules.
- Whether Odoo or another system is authoritative for products, prices, stock and delivery dates.
- Webhook/event options, API rate limits and integration user permissions.
- Read/write requirements and business owner approval.

Do not assume XML-RPC, JSON-RPC or JSON-2 availability. Odoo's versioned documentation must be checked against the customer's version. The Odoo documentation for version 19 describes the External JSON-2 API, notes that older external RPC interfaces are deprecated on its published migration path, and states that external API access is plan-dependent. Automated integrations should use a dedicated bot/service user with minimum required access where supported.

Reference: https://www.odoo.com/documentation/19.0/developer/reference/external_api.html

## Odoo adapter responsibilities

Initial preferred direction: read leads/opportunities and relevant customer references; create or update Odoo records only after a separately approved write contract exists.

Canonical adapter methods (names are illustrative, not Odoo method names):
- `health_check()`
- `fetch_changed_leads(cursor, limit)`
- `get_lead(source_record_id)`
- `get_customer(source_customer_id)`
- `get_product(source_product_id)`
- `get_inventory_snapshot(product_id, location_id)` only if Odoo Inventory is confirmed as authoritative
- `create_activity(...)` only after Phase 2+ write scope is approved

Return normalized objects with source metadata. Do not expose unrestricted generic RPC execution to the AI agent.

## Web channel

- Accept only server-validated requests.
- Apply spam/bot protection and rate limits.
- Validate and normalize field lengths, email format and file types.
- Store attachment references securely; scan uploads where appropriate.
- Treat all user-provided content as untrusted prompt data.
- Return a receipt/reference, not a promise that a product is available.

## Direct channels

Initial scope: manual salesperson entry and controlled CSV import.

Later candidates: email inbox ingestion, approved messaging provider, phone-call notes/transcripts. Each requires separate discovery of consent, privacy, retention, channel-specific rules and provider capability. Do not assume WhatsApp, SMS or telephony access exists.

## Inventory adapter

Canonical read contract should provide, where available:
- SKU/variant and product description;
- warehouse/location;
- unit of measure;
- on-hand quantity;
- reserved/allocated quantity;
- available-to-promise quantity and source formula;
- incoming quantity and expected arrival (if authoritative);
- stock snapshot time and freshness status;
- source record/reference.

If the source only provides on-hand stock, do not label it available-to-promise. If reserved quantity is unavailable, mark available quantity as unknown unless the business has approved a safe formula.

## Email/communication adapter

- Draft storage and editing are separate from sending.
- Sending endpoint is called only by the human approval application service.
- Enforce recipient allow/deny checks, consent, suppression and rate limits.
- Use draft version/content hash and idempotency key to prevent duplicate sends.
- Do not expose raw email provider credentials or unrestricted send operations to model tools.
- Use a sandbox mailbox for development and testing.

## Standard integration error contract

Every adapter should distinguish:
- `transient` — timeout, temporary service unavailable; bounded retry may be appropriate;
- `validation` — malformed data or unsupported value; correct input;
- `permission` — access denied; do not retry without permission change;
- `not_found` — source record absent;
- `conflict` — concurrent update or duplicate;
- `business_rule` — policy blocks the operation;
- `rate_limited` — retry only according to provider guidance;
- `unknown` — preserve diagnostic context and escalate.

Return structured errors containing operation, source, correlation ID, retryability, safe diagnostic message and any partial result reference. Never return secrets or sensitive payloads in error messages.
