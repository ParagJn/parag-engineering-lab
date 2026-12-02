# 02 — Domain Model and Data Concepts

This is a conceptual model. Confirm exact fields and relationships during Phase 0 before implementing migrations.

## Core entities

### Lead
- `id` — ForgeFlow internal identifier.
- `source_system` — Odoo, website, manual, email or another approved channel.
- `source_record_id` — identifier in the source system, when available.
- `source_received_at`, `ingested_at`, `last_source_sync_at`.
- `company_id`, `contact_id`, `owner_id`.
- `title`, `description`, `status`, `priority`, `consent_status`.
- `created_at`, `updated_at`, `last_activity_at`.

### Company and Contact
- Company legal/trading name, domain, address and external identifiers.
- Contact name, role, email, phone and preferred contact channel.
- Consent and suppression state must be explicit and source-attributed.
- Do not merge records based only on a fuzzy name match.

### Product and ProductVariant
- SKU, name, description, category, unit of measure and active status.
- Variant/configuration attributes, dimensions, material, ratings and certifications where relevant.
- Technical specifications should be typed where feasible and retain units.
- Product catalogue source and last-updated timestamp.

### ProductRequirement
- Lead ID and source evidence reference.
- Requested product/category, candidate SKU(s), quantity and unit.
- Required attributes/specifications and tolerance values.
- Target delivery date, delivery region and special constraints.
- `missing_fields`, `ambiguities`, `extraction_status`.
- Field-level evidence and whether a value is quoted, extracted or inferred.

### InventorySnapshot
- SKU/variant, warehouse/location and unit of measure.
- `on_hand_quantity`, `reserved_quantity`, `available_to_promise_quantity` only when supplied or computable from an agreed authoritative formula.
- `incoming_quantity` and expected arrival only when sourced.
- `source_system`, `source_record_id`, `checked_at`, `valid_until` or freshness policy.
- `status`: current, stale, unavailable, conflicting or unknown.
- Inventory data is a time-bound observation, not a stock reservation or delivery guarantee.

### LeadActivity / FollowUpTask
- Lead ID, activity type, owner, due date, status and completion timestamp.
- Trigger/rule ID, rationale and source evidence.
- Follow-up tasks are internal workflow actions, not proof that a customer was contacted.

### CommunicationDraft
- Lead ID, channel, recipient, subject, body and template/version.
- Facts used, source references, inventory snapshot IDs and unresolved questions.
- Status: draft, in_review, rejected, approved, sent, failed or superseded.
- Draft version and content hash; approval must bind to an exact version.

### ApprovalRecord
- Draft ID/version/content hash, approver ID, decision, timestamp and comments.
- A new draft version invalidates prior approval.
- Only an authorised human can create an approval record.

### CommunicationEvent
- Approved draft reference, connector, message ID, send timestamp, delivery/response status and idempotency key.
- Record exact approved content or immutable content reference.

### SourceEvidence
- Source system, source record/document ID, URL or storage reference, page/section/message locator, observed timestamp and ingestion timestamp.
- Evidence excerpt or bounded reference where legally and operationally appropriate.
- Retention and access controls apply to the underlying source.

### AuditEvent
- Actor (human, service or agent), action, target entity, timestamp, correlation ID, before/after summary and outcome.
- Never store secrets or excessive sensitive payloads in audit logs.

## Relationship sketch

- Company has many Contacts.
- Company/Contact can have many Leads.
- Lead has many ProductRequirements, LeadActivities, CommunicationDrafts and SourceEvidence records.
- Product has many ProductVariants and InventorySnapshots.
- ProductRequirement can have zero or more candidate ProductVariants.
- CommunicationDraft can have zero or one active ApprovalRecord for its exact version; sent communications reference the approved version.

## State vocabulary

Suggested lead lifecycle (validate with the business):

`new → triage → needs_information → qualified → product_review → inventory_checked → follow_up_recommended → draft_ready → awaiting_human_review → approved → sent → won/lost/closed`

Other states may include `duplicate_candidate`, `on_hold`, `disqualified`, `integration_error` and `needs_human_attention`.

Do not conflate lead status with communication status or inventory status. They are separate state machines.

## Data semantics that must never be blurred

- `on_hand` is not the same as `available_to_promise`.
- `reserved` or allocated quantities must not be ignored.
- Incoming stock is not current stock.
- A product candidate is not a confirmed technical match.
- A draft is not an approved communication.
- An approved draft is not a sent communication.
- A follow-up task is not evidence that a follow-up occurred.
- An AI-extracted value is not a verified source fact until checked against evidence or an authoritative system.
