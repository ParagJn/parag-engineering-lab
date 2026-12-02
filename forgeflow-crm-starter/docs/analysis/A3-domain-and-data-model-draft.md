# A3 - Domain and Data Model Draft (data dictionary, state machines, invariants, sync model)

> **Status:** DRAFT for review. Spoke A3 output, Phase 0 (P0-A). Planning only: no application code, no migrations, no stack decision. Everything below is a proposal for an ADR and for Phase 1 design; nothing is accepted until the user accepts it.
> **Data:** all examples are synthetic (`example.test` addresses, invented names and SKUs).
> **Written:** 2026-11-27.

## 0. How to read this document

### 0.1 Labels

Every substantive statement carries one tag.

| Tag | Meaning |
|---|---|
| `[C docNN §x]` | CONFIRMED by the cited starter document or section. `CLAUDE` means root `CLAUDE.md`; `rules/backend` means `.claude/rules/backend.md`. |
| `[A]` | ASSUMPTION - plausible, not stated in any document; validate in Phase 0. |
| `[R]` | RECOMMENDATION - my proposed default. Not a decision. |
| `[U]` | UNKNOWN - cannot be derived from the documents; needs the business or the user. |

### 0.2 Field-origin codes (used in every entity table)

| Code | Meaning |
|---|---|
| **S** | Source-provided: copied or normalised from an external system or the customer (untrusted data). |
| **D** | Derived: computed by deterministic application code from other stored facts. Never typed by a human, never produced by a model. |
| **H** | Human-entered or human-decided in the ForgeFlow UI. |
| **A** | AI-proposed: produced by a model, schema-validated, and `unverified` until a human or an authoritative system checks it. |
| **Sys** | System-assigned bookkeeping (ids, timestamps, versions, correlation ids). |

### 0.3 Type notation

`id` = opaque text identifier (ULID or UUIDv7, `[R]`); `ts` = UTC timezone-aware instant; `date` = calendar date; `dec` = exact decimal (never binary float); `enum(...)` = closed set stored as text plus a CHECK or lookup table; `json(v)` = JSON document with a mandatory `schema_version`; `bool`; `int`; `text`. "Null" column: `N` = never null, `Y` = nullable, `Y*` = nullable only together with a state column that explains why (see section 2.2).

---

## 0.4 The biggest modelling decisions in one page (for the hub and the ADR)

| # | Decision (all `[R]` unless noted) | Why |
|---|---|---|
| M1 | **Unknown is a first-class state, not a null.** Every fact that can be unknown carries `state` in {known, unknown, not_checked, not_applicable} plus a reason code. A numeric 0 is only legal with `state=known` and a source. | The central rule: "unknown must never become zero or available" `[C CLAUDE]`, `[C 05 §Inventory adapter]`, `[C 01 Ph3 AC]`. |
| M2 | **Inventory quantities are rows keyed by semantics** (`InventoryQuantity`: on_hand, reserved, available_to_promise, incoming ...), not four anonymous columns. | `on_hand != ATP`, `incoming != current` become structurally unmixable; new semantics (blocked, quarantine) need no migration. |
| M3 | **Snapshot status is derived at read time** (freshness is a function of `now`, policy and purpose), not a stored mutable column. Failed fetches are recorded as their own `unavailable` snapshot and never overwrite a good one. | A stored "current" label goes silently wrong as the clock moves. |
| M4 | **Drafts are versioned and immutable.** `CommunicationDraft` (container) + `DraftVersion` (immutable, hashed). An approval binds `(draft_id, version_no, content_hash)`. "Edit after approval" is structurally impossible; it is a new version, and the old approval becomes inert. | `[C 02 §ApprovalRecord]`, `[C 06]`. |
| M5 | **Split the doc-02 `CommunicationEvent`** into `SendRequest` (state machine, idempotency key, retry/lease) and `CommunicationEvent` (append-only observations: provider accepted, delivered, bounced, replied). | "sent != delivered" and "retry without duplicates" need different records. |
| M6 | **Lead status is purely a sales-lifecycle machine.** The doc-02 vocabulary mixes in inventory, draft, approval and send states, which docs 02 itself says must not be conflated; those become projections of the other machines. | Contradiction inside `[C 02 §State vocabulary]` - see 1.13. |
| M7 | **`ProductCandidate` is a link row with an explicit human decision** (`undecided` default). Rules may exclude or flag a candidate; only a human may accept it. | "candidate != confirmed match" `[C 02]`, `[C CLAUDE]`. |
| M8 | **Follow-up task != activity.** `FollowUpTask` (planned, state machine, deterministic `due_at`) and `LeadActivity` (immutable log of what happened) are separate. "Completed" never implies "customer contacted". | `[C 02 §LeadActivity/FollowUpTask]`: "not proof that a customer was contacted". |
| M9 | **Consent and suppression are append-only records keyed by contact+channel+purpose / address**, not a `consent_status` column on Lead. Absence of a record means `unknown`, never `granted`. | `[C 02 §Company and Contact]` ("explicit and source-attributed"); a lead-level flag cannot represent per-channel consent. |
| M10 | **Separate `SourceEvent` (inbound, immutable, idempotency-keyed) from `Lead` (canonical, mutable).** `(source_system, source_record_id)` identifies the *source record*; the event key adds a *revision*, otherwise every later edit would be dropped as a replay. | `[C 04 §A.3]` allows "or an approved event key". |
| M11 | **Provenance, audit, unknown-state and UTC timestamps go into Phase 1.** Drafts, approvals, sends, duplicates, cursors are deferred (no data to migrate; additive later). | Cheap now, expensive to retrofit (section 6.3). |

---

## 1. Entity catalogue

### 1.0 Conventions used by all tables

**Standard envelope (E1)** on every *mutable* business entity - not repeated per table:

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| `id` | id | N | Sys | Never reused; opaque. `[R]` ULID/UUIDv7, no enumerable integers in URLs. |
| `created_at`, `updated_at` | ts | N | Sys | UTC, tz-aware `[C rules/backend]`. |
| `created_by`, `updated_by` | Actor | N | Sys | Actor value object (2.7): human / service / agent / system_job. |
| `row_version` | int | N | Sys | Optimistic concurrency. `[R]` |
| `archived_at`, `archived_by`, `archive_reason` | ts, Actor, text | Y | H | Soft delete (7.4). |
| `data_origin` | enum(synthetic, test, real) | N | Sys | `[R]` Seed rows are `synthetic`; production refuses `synthetic` and vice versa. Supports `[C CLAUDE]` synthetic-by-default. |

**Append-only envelope (E2)** on every *immutable* entity (events, versions, approvals, snapshots, evidence, audit): `id`, `created_at`, `created_by`, `correlation_id`, `data_origin`; **no** `updated_*`, **no** `row_version`, **no** archive columns; UPDATE and DELETE are forbidden by the application and, where the database supports it, by privileges or triggers (7.3).

**Provenance block (P)** on every record that originates outside ForgeFlow `[C 02 §SourceEvidence]`, `[C 05 §General rules]`, `[C CLAUDE §Engineering principles]` ("source system, source record ID, source timestamp, ingestion time, evidence reference, transformation history"):

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| `source_system` | enum(odoo, website, manual, csv_import, email, inventory_adapter, catalogue_adapter, synthetic_seed, ...) | N | Sys | Open set controlled by adapter registry. |
| `source_record_id` | text | Y* | S | Null only for sources that cannot supply one; ForgeFlow then issues one (5.2). |
| `source_revision` | text | Y | S | Adapter-provided change token (version counter, write timestamp, ETag) or content hash fallback. |
| `source_timestamp` | ts | Y | S | When the source says the record was created/changed. Convert to UTC; keep `source_timezone` if the source gave local time. |
| `ingested_at` | ts | N | Sys | When ForgeFlow stored it. |
| `source_event_id` | id | Y | Sys | FK to `SourceEvent` that delivered it. |
| `normaliser_version` | text | N | Sys | Transformation history: which normalisation code produced the stored values. |
| `correlation_id` | text | N | Sys | 2.9. |

---

### 1.1 Identity and access

#### User

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E1) | | | | |
| `display_name` | text | N | H | |
| `auth_subject` | text | N | S | Identifier from the authentication mechanism `[U]` (mechanism is a Phase 0 decision). |
| `email` | text | Y | H | Not used as a send recipient; internal only. |
| `kind` | enum(human, service) | N | Sys | `[C 00 §4]` "System/integration identity" is a distinct principal. AI is **not** a User; it is an Actor of type `agent` and has no credentials (section 3, invariant 17). |
| `status` | enum(active, disabled) | N | H | |

#### UserRole

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| `user_id` | id | N | Sys | |
| `role` | enum(sales_rep, sales_manager, inventory_user, administrator, integration_service) | N | H | `[C 00 §4]`. |
| `granted_by`, `granted_at`, `revoked_at`, `revoked_by` | Actor, ts | Y/N | H | Role history is append-only so "who could approve on date X" is answerable. `[R]` |

The permission matrix (which role may approve, send, confirm a candidate, resolve a conflict, reopen) belongs to the security spoke (A4) and `docs/06`. Here I only require: the **roles are data, the permissions are code** `[C CLAUDE]` ("Enforce permissions ... in application code"). `[U]` Who may approve customer communication and commercial exceptions is an open question `[C PROJECT-STATUS Q6]`.

---

### 1.2 Party

#### Company

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E1) | | | | |
| `legal_name`, `trading_name` | text | Y* | S/H | At least one non-null. |
| `name_normalised` | text | N | D | For matching **suggestions only** `[C 02 §Company and Contact]` ("Do not merge ... fuzzy name"). |
| `domain` | text | Y | S/H | Lower-cased; free-mail domains must not be treated as company identity `[A]`. |
| `address` | json(v) | Y | S/H | Structured address; `country_code` ISO 3166 where known; unknowns stay absent with state, not blank strings. |
| `identity_state` | enum(unverified, human_verified) | N | D/H | A company created from a web form is `unverified`. |
| `merged_into_id` | id | Y | D | Set by an applied duplicate merge (3.3). |
| External ids | via `ExternalRef` | | S | `[C 02 §Company and Contact]` "external identifiers". |

#### Contact

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E1) | | | | |
| `company_id` | id | Y | H/D | Contact may exist before a company is resolved. |
| `full_name` | text | N | S/H | |
| `role_title` | text | Y | S/H | |
| `email` | text | Y | S/H | As supplied (display). |
| `email_normalised` | text | Y | D | Trim + lower-case; **no** plus-address or dot stripping `[A]`. Used for exact-match candidate signals and for suppression lookups. |
| `phone_e164` | text | Y | D | Only if parseable; else keep raw in `phone_raw`, state unknown. |
| `preferred_channel` | enum(email, phone, other) | Y | S/H | Preference, not consent. |
| `identity_state` | enum(unverified, human_verified) | N | D/H | |
| `merged_into_id` | id | Y | D | |
| Consent / suppression | *not columns* | | | See 1.11. `[R]` |

`[A]` One email and one phone per Contact is enough for Phase 1; multi-address contacts (a `ContactPoint` child) are deferred and additive.

#### ExternalRef (generic, for Company, Contact, Product, ProductVariant, Location)

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| `entity_type`, `entity_id` | enum, id | N | Sys | Polymorphic. |
| Provenance block (P) | | | | `source_system` + `source_record_id` unique per `entity_type`. |
| `source_state` | enum(active, archived_at_source, deleted_at_source, merged_at_source, unreachable) | N | D | Set by reconciliation (5.6). |
| `last_seen_at` | ts | N | D | Last time the adapter confirmed the record still exists. |

`[R]` Leads use a dedicated `LeadSourceLink` (below) instead, because the uniqueness of the lead source key is the headline idempotency invariant and deserves real foreign-key integrity.

---

### 1.3 Lead

#### Lead

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E1) | | | | `[C 02 §Lead]` `id`, `created_at`, `updated_at`. |
| `lead_ref` | text unique | N | Sys | Human-readable display reference, separate from `id`. |
| `status` | enum(new, triage, needs_information, qualified, on_hold, won, lost, closed, disqualified, merged) | N | H/Sys | Sales lifecycle only; section 3.2. `[R]` Replaces the doc-02 vocabulary, which mixes machines. |
| `pre_hold_status` | enum | Y | Sys | Restored on resume. |
| `status_reason_code`, `status_changed_at`, `status_changed_by` | enum, ts, Actor | Y/N | H | Reason mandatory for lost, closed, disqualified, on_hold. |
| `title` | text | N | S/H | |
| `description` | text | Y | S | Customer wording. **Untrusted data** `[C CLAUDE]`; never interpreted as instruction; bounded length. |
| `company_id`, `contact_id` | id | Y | H/D | `[C 02]`. Nullable until resolved. |
| `contact_resolution` | enum(unresolved, suggested, resolved) | N | D/H | `suggested` = a candidate exists but a human has not linked it. |
| `owner_id` | id | Y | H | Null = unassigned. `[U]` Assignment rules (round-robin, by territory) and whether ownership mirrors Odoo `[C 06]` ("change CRM ownership ... without an approved workflow"). |
| `priority` | enum(unset, low, normal, high, urgent) | N | H/D | Default `unset`, not `normal`: no priority is not "normal". |
| `priority_basis` | enum(human, rule, ai_suggested) | Y | D | An `ai_suggested` priority is advisory until a human or rule adopts it `[C 07 §Lead Understanding]`. |
| `source_channel` | enum(odoo, website, manual, csv, email, other) | N | D | Derived from the primary source link. |
| `source_received_at` | ts | N | S/H | When the enquiry reached the source `[C 02]`. For manual entry: human-supplied or entry time (flagged by `received_at_basis`). |
| `received_at_basis` | enum(source_provided, entered_by_human, ingestion_time) | N | D | Honest labelling of how trustworthy the time is. |
| `ingested_at` | ts | N | Sys | `[C 02]`. |
| `last_source_sync_at` | ts | Y | D | `[C 02]`. |
| `source_stage_raw` | text | Y | S | **Read-only mirror** of the source system's stage label. Never mapped onto `status` automatically `[R]` (see Q1). |
| `source_state` | enum(active, archived_at_source, deleted_at_source, merged_at_source, unreachable, not_applicable) | N | D | 5.6. |
| `last_activity_at` | ts | Y | D | Max `LeadActivity.occurred_at` `[C 02]`. |
| `last_inbound_at` | ts | Y | D | Last customer-originated event. |
| `last_customer_contact_at` | ts | Y | D | **Only** from an accepted `SendRequest`, an inbound reply or a human-logged contact activity - never from a task state (inv. 20). Null = unknown, not "never contacted". |
| `merged_into_lead_id` | id | Y | D | Set when status = merged. |
| `consent_status` | **removed** | | | `[C 02 §Lead]` lists it; `[R]` do not store. Consent is per contact+channel+purpose (1.11); show a derived summary only. See 1.13 item 3. |

#### LeadSourceLink (a lead can carry more than one source record after a human-confirmed merge)

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| `lead_id` | id | N | Sys | |
| Provenance block (P) | | | | |
| `is_primary` | bool | N | D | Exactly one primary per lead. |
| `last_applied_revision` | text | Y | D | For out-of-order protection (5.4). |
| `last_applied_event_id` | id | Y | D | |
| **Unique** | | | | `(source_system, source_record_id)` globally. `[C 04 §A.3]`. |

`[R]` Include this table in Phase 1 even though each lead has one link: moving `source_system/source_record_id` off `Lead` later is a data migration touching the most important unique index. `[A]` Alternative (smaller): keep the two columns on Lead in Phase 1 and migrate in Phase 2. Rejected as the default because merge (Phase 2) needs many-to-one.

#### LeadActivity (immutable log of what happened; **not** a task)

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E2) | | | | |
| `lead_id` | id | N | Sys | |
| `activity_type` | enum(note, status_change, owner_change, inbound_message_logged, outbound_contact_logged, call_logged, system_event, clarification_requested, candidate_decision, draft_event, send_event, followup_event) | N | Sys/H | Closed set. |
| `occurred_at` | ts | N | S/H/Sys | When it happened (may differ from `created_at` for back-entered calls). |
| `actor` | Actor | N | Sys | |
| `summary` | text | N | H/D | Short, PII-minimised. |
| `direction` | enum(inbound, outbound, internal) | N | Sys | |
| `evidence_id` | id | Y | Sys | |
| `target_type`, `target_id` | enum, id | Y | Sys | Link to the thing the activity is about. |

`[C 02 §LeadActivity]` combines activity and task; `[R]` split (M8). Corrections to a logged activity are new activities (`supersedes_id`), not edits.

---

### 1.4 Intake and integration bookkeeping

#### SourceEvent (inbound, immutable)

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E2) | | | | |
| Provenance block (P) | | | | |
| `event_type` | enum(record_created, record_updated, record_deleted, record_archived, record_merged, submission_received, import_row) | N | S/D | Adapter must classify. |
| `idempotency_key` | text unique | N | D | 5.2. |
| `payload_hash` | content hash | N | D | Of the canonicalised **normalised-source** payload. |
| `payload_ref` | text | Y | Sys | Pointer to retained raw payload (retention-controlled); not inline PII by default. |
| `status` | enum(received, applied, duplicate_ignored, stale_ignored, rejected, quarantined, dead_lettered) | N | D | |
| `error_category` | enum(transient, validation, permission, not_found, conflict, business_rule, rate_limited, unknown) | Y | D | The standard contract `[C 05 §Standard integration error contract]`. |
| `retry_count`, `next_retry_at` | int, ts | Y | D | |
| `run_id` | id | Y | Sys | FK `IntegrationRun`. |
| `lead_id` | id | Y | D | Set when applied. |

#### IntegrationRun

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E2 plus mutable status until finished) | | | | |
| `adapter` | text | N | Sys | e.g. `odoo_leads`, `web_intake`, `inventory_read`. |
| `operation` | text | N | Sys | e.g. `fetch_changed_leads`. |
| `trigger` | enum(schedule, manual, replay, resync) | N | Sys | |
| `started_at`, `finished_at` | ts | N / Y | Sys | |
| `status` | enum(running, succeeded, partial, failed, aborted) | N | D | |
| `cursor_before`, `cursor_after` | text | Y | D | Opaque. |
| `counts` | json(v) | Y | D | fetched, applied, duplicate, stale, rejected, quarantined. |
| `error_category`, `safe_error_message` | enum, text | Y | D | No secrets, no payloads `[C 05]`. |
| `correlation_id` | text | N | Sys | |

#### SyncCursor

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| `adapter`, `stream` | text, text | N | Sys | Unique together (e.g. `odoo_leads` / `changed`). |
| `cursor_type` | enum(timestamp, token, id, composite) | N | Sys | |
| `cursor_value` | text | N | D | Opaque to the domain. |
| `high_watermark_source_ts` | ts | Y | D | For overlap-window computation (5.5). |
| `last_run_id` | id | N | Sys | |
| `updated_at`, `row_version` | | N | Sys | Compare-and-set on advance. |
| `reset_by`, `reset_reason` | Actor, text | Y | H | Resets are audited admin actions. |

---

### 1.5 Evidence and AI provenance

#### SourceEvidence (immutable)

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E2) | | | | `[C 02 §SourceEvidence]`. |
| `source_event_id` | id | Y | Sys | |
| Provenance block (P) | | | | `source_system`, `source_record_id`, `source_timestamp` (= observed timestamp), `ingested_at`. |
| `evidence_type` | enum(message_body, form_field, attachment, crm_note, catalogue_row, inventory_response, human_note, ai_output) | N | Sys | |
| `storage_ref` | text | N | Sys | URL or object-store key; access-controlled. |
| `content_hash` | content hash | N | D | Hash of the whole captured source object at capture time; a later source edit yields a **new** evidence row, never a mutation. |
| `excerpt` | text | Y | D | Bounded (length cap `[U]`); optional "where legally and operationally appropriate" `[C 02]`. |
| `retention_class`, `access_class` | enum | N | Sys | `[C 02]`: retention and access controls apply. `[U]` Values come from the retention decision. |
| `content_purged_at` | ts | Y | Sys | Retention job may purge content but keeps the metadata row so references never dangle. |
| `lead_id` | id | Y | Sys | |

#### EvidenceLink (which evidence supports which fact)

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| `subject_type`, `subject_id`, `field_code` | enum, id, text | N | Sys | e.g. (`RequirementField`, id, `quantity`). |
| `evidence_id` | id | N | Sys | |
| `locator` | json(v) | N | Sys/A | Char span, page, field name, message id, cell. |
| `support` | enum(stated, supports_inference, contradicts) | N | D/A | `contradicts` is allowed: disagreement is information. |

#### AiRun (AI provenance; Phase 4+)

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E2) | | | | `[C 07 §Structured output]`: record model/provider/version, prompt version, evaluation case id. |
| `capability` | enum(lead_understanding, product_candidate, followup_recommendation, draft_composer) | N | Sys | |
| `provider`, `model`, `model_version`, `prompt_version` | text | N | Sys | |
| `input_ref`, `input_hash` | text, hash | N | Sys | Bounded context; PII-minimised. |
| `output_schema_name`, `output_schema_version` | text | N | Sys | |
| `output` | json(v) | Y | A | Validated output; raw response retained only if privacy policy allows `[C 07]`. |
| `validation_status` | enum(valid, invalid, partial) | N | D | Invalid output is stored for diagnosis but never applied. |
| `outcome` | enum(success, partial_success, failure) | N | D | `[C 07 §Error and partial-result contract]`. |
| `failure_category` | enum (as 5 error contract) | Y | D | |
| `eval_case_id` | text | Y | Sys | |
| `model_reported_confidence` | dec | Y | A | **Uncalibrated.** Never used in a guard `[C 07 §Evidence and confidence]`. |

---

### 1.6 Product catalogue

#### Product

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E1) | | | | |
| `name`, `description` | text | N / Y | S | |
| `category` | text/ref | Y | S | `[C 02 §Product]`. |
| `base_uom_code` | text FK | N | S | See UnitOfMeasure. |
| `active` | bool | N | S | |
| `catalogue_source`, `source_updated_at` | text, ts | N / Y | S | `[C 02]`: "catalogue source and last-updated timestamp". |
| External ids | via `ExternalRef` | | S | |

#### ProductVariant

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E1) | | | | |
| `product_id` | id | N | Sys | |
| `sku` | text | N | S | Unique per `catalogue_source`. |
| `variant_label` | text | Y | S | |
| `uom_code` | text FK | N | S | `[C 02]`. |
| `active` | bool | N | S | |
| `catalogue_revision` | text/int | N | D | Bumped whenever source specs change. A candidate decision records the revision it was made against (3.3 / inv. 12). |
| `source_updated_at` | ts | Y | S | |

#### AttributeDefinition (Phase 3)

`attribute_code` (e.g. `thread_size`, `material_grade`, `length`, `standard`, `finish`, `strength_class`, `certification`), `value_type` (numeric, text, enum, boolean), `unit_dimension` (e.g. length, mass, none), `product_family`, `is_required_for_matching` (bool), `is_safety_or_compliance_relevant` (bool - drives mandatory human confirmation `[C 04 §C.5]`), `allowed_values` json(v). **Origin: H/admin.** `[R]` The *required attribute set per product family* lives here, so `missing_fields` on a requirement is **derived** (requirement lacks a known value for a required attribute) rather than stored twice `[C 02 §ProductRequirement]`.

#### VariantAttributeValue (Phase 3)

`variant_id`, `attribute_code`, `state` (ValueState), `unknown_reason`, `numeric_value dec`, `unit_code`, `text_value`, `tolerance_min/max dec`, provenance (P). A variant attribute that the catalogue never recorded is **unknown**, not "none/false" (an uncertified bolt is not the same as a bolt whose certification is unrecorded).

#### UnitOfMeasure and conversions

`UnitOfMeasure(code, name, dimension, is_countable)`; `UomConversion(from_code, to_code, factor dec, source, approved_by, approved_at)`. `[R]` **No implicit conversion anywhere.** Comparison across different units is allowed only through an approved conversion row; otherwise the result is `not_comparable_units` (invariant 25). `[A]` Convention: "bolts" => `EA` (each/pieces). `[U]` Pack/box/pallet semantics.

#### Location (warehouse / bin scope)

`code`, `name`, `kind` (warehouse, bin, virtual), `parent_location_id`, `active`, external ids via `ExternalRef`. `[C 02 §InventorySnapshot]` "warehouse/location". `[U]` Whether stock is per warehouse only or per bin, and which warehouse serves which delivery region.

---

### 1.7 Requirements and candidates

#### ProductRequirement (one requested line; a lead has 0..n)

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E1) | | | | |
| `lead_id` | id | N | Sys | |
| `line_no` | int | N | Sys | `[R]` One enquiry may ask for several products; one row per line. `[C 02]` implies many per lead ("has many ProductRequirements"). |
| `requested_text` | text | N | S/H | Verbatim product phrase from the customer. |
| `status` | enum(draft, needs_clarification, ready_for_matching, human_verified, superseded) | N | D/H | Aggregate of field verification; **not** a lead status. |
| `extraction_run_id` | id | Y | Sys | `AiRun` if AI-produced; null if human-entered. |
| `source_evidence_id` | id | Y | Sys | `[C 02]` "Lead ID and source evidence reference". |
| `supersedes_id` | id | Y | Sys | Re-extraction produces a new requirement row; history kept. |
| `missing_fields` | derived view | | D | From AttributeDefinition required set minus known fields. `[C 02]` lists it as a field; `[R]` derive it. |
| `ambiguities` | derived/linked | | A/H | Each ambiguity is a `RequirementField` with `state=unknown` + a reason, or a clarification question; not free text only. |

#### RequirementField (typed value + basis + verification + evidence; Phase 1 uses it with `basis=human_entered` or `quoted`)

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E1, but value history via supersession) | | | | |
| `requirement_id` | id | N | Sys | |
| `field_code` | enum/text | N | Sys | product_family, stated_sku, quantity, spec.<attribute_code>, target_date, delivery_location, delivery_country, application, constraint, certification_required, other. |
| `state` | ValueState | N | D | known / unknown / not_checked / not_applicable. |
| `unknown_reason` | enum | Y | D | e.g. not_stated_by_customer, ambiguous_wording, not_yet_extracted. Required when state != known. |
| `value_num` | dec | Y* | S/A/H | Only when state=known. |
| `unit_code` | text | Y* | S/A/H | Required whenever `value_num` is present (inv. 25). |
| `value_text` | text | Y* | S/A/H | |
| `value_date_start`, `value_date_end`, `date_precision` | date, date, enum(day, week, month, quarter, relative_unresolved) | Y* | S/A/H | A date window, not a fake exact date. |
| `tolerance_min`, `tolerance_max` | dec | Y | S/H | `[C 02]` "tolerance values". |
| `basis` | enum(quoted, extracted, inferred, human_entered) | N | D | `[C 02]` "quoted, extracted or inferred". `quoted` = verbatim span; `extracted` = normalised from an explicit statement (e.g. "2,000" => 2000); `inferred` = not stated, deduced (e.g. "next month" resolved against the received date). `[R]` define these three exactly as shown. |
| `verification` | enum(unverified, human_verified, human_corrected, rejected) | N | D/H | AI-extracted starts `unverified` and can only be promoted by a human (inv. 11). |
| `verified_by`, `verified_at` | Actor, ts | Y | H | |
| `inference_rationale` | text | Y | A | Required when `basis=inferred`. |
| `supersedes_id` | id | Y | Sys | Human correction creates a new row; the AI row stays as history. |
| Evidence | via `EvidenceLink` | | | Required unless `basis=inferred` with rationale or `human_entered` (inv. 27). |

`[R]` Option A (rejected as default): fixed typed columns on `ProductRequirement` (`quantity`, `unit`, `target_date`, ...) each with a `_basis` companion - fast to query, but verification, evidence and history per field become a column explosion. Option B (recommended): rows. A read-optimised view can be derived for lists and the lead inbox ("outstanding information").

#### ProductCandidate (the link between a requirement and a variant, with the human decision)

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E1) | | | | |
| `requirement_id`, `variant_id` | id | N | Sys | Unique together (a re-suggestion updates assessment history, not duplicates the link). |
| `origin` | enum(rule_matched, ai_suggested, human_added) | N | Sys | |
| `ai_run_id` | id | Y | Sys | |
| `assessment` | json(v) | N | D/A | `{matched[], mismatched[], missing_on_requirement[], missing_on_variant[], not_comparable[]}` each entry referencing attribute code, values, units, evidence. Explainability payload `[C 04 §C.4]`, `[C 07]`. |
| `assessment_schema_version` | text | N | Sys | |
| `deterministic_check` | enum(not_run, pass, fail, incomplete) | N | D | `fail` if any hard constraint mismatches; `incomplete` if any hard-constraint attribute is unknown on either side; `pass` only if every required attribute is known and satisfied. `[C 04 §C.2]`. |
| `decision` | enum(undecided, accepted, rejected, withdrawn) | N | H | **Default `undecided`.** Only a human actor may set `accepted`/`rejected` (inv. 10). The doc calls this "accepted/rejected" `[C 01 Ph3]`; `accepted` = "confirmed technical fit". |
| `decided_by`, `decided_at`, `decision_reason` | Actor, ts, text | Y | H | Reason mandatory for `rejected`, and for `accepted` when `deterministic_check != pass`. |
| `decided_against_revision` | text/int | Y | D | `ProductVariant.catalogue_revision` at decision time. |
| `needs_recheck` | bool | N | D | Set when the variant's revision changes after acceptance; an accepted candidate with `needs_recheck=true` is displayed as unconfirmed. |
| `excluded_by_rule` | bool | N | D | Rule hard-excluded; hidden by default, retained for explainability. |

`[A]` `accepted` after `deterministic_check=incomplete` is allowed only with `decision_reason`, and for attributes flagged `is_safety_or_compliance_relevant` only by a role designated for technical review `[U]`. `[C CLAUDE]` says "deterministic rules **and/or** a human must confirm technical fit"; `[R]` strictest reading as default: rules may **exclude or flag**, never **confirm**; confirmation requires a human. See Q6.

---

### 1.8 Inventory

#### InventorySnapshot (immutable observation)

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E2) | | | | Snapshots are never edited. |
| `variant_id`, `location_id` | id | N | Sys | `[C 02]`. `location_id` mandatory; "all locations" is a set of snapshots. |
| `uom_code` | text FK | N | S | Unit all quantity rows are expressed in. |
| Provenance block (P) | | | | `source_system`, `source_record_id`. |
| `checked_at` | ts | N | Sys | When ForgeFlow asked the source. `[C 02]`. |
| `source_as_of` | ts | Y | S | When the source says the figures were true, if it says. |
| `observation_time` | ts | N | D | `source_as_of` if present and <= `checked_at`, else `checked_at`. Freshness is measured from this. If `source_as_of > checked_at`, clamp and flag a clock anomaly. |
| `fetch_outcome` | enum(ok, partial, source_unavailable, not_found, permission_denied, rate_limited, error) | N | D | `[C 05 §error contract]`. A failed attempt is stored as a snapshot with no known quantities. |
| `error_category`, `safe_error_message` | enum, text | Y | D | |
| `freshness_policy_id`, `freshness_policy_version` | id, int | N | Sys | The policy in force at `checked_at`; thresholds are looked up by purpose at read time (3.4). |
| `source_valid_until` | ts | Y | S | If the source declares an expiry; it may only **shorten** policy freshness. |
| `availability_basis` | enum(source_supplied, formula_computed, not_available) | N | D | How `available_to_promise` was obtained. |
| `availability_formula_id` | id | Y | D | Required when `formula_computed`. |
| `status` | **not stored** | | D | Effective status is a function (3.4). Optional cached projection allowed, never authoritative. |
| `conflict_note` | text | Y | D | Set when a conflict check flags this snapshot. |

#### InventoryQuantity (one row per semantics per snapshot)

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| `snapshot_id` | id | N | Sys | |
| `semantics` | enum(on_hand, reserved, available_to_promise, incoming, blocked, quarantined, in_transit, other_declared) | N | S/D | Unique per snapshot. `other_declared` carries `semantics_label` from the source. |
| `state` | ValueState | N | D | known / unknown / not_checked / not_applicable. |
| `unknown_reason` | enum | Y | D | source_omitted, source_error, not_authoritative, formula_not_approved, operand_unknown, stale, not_comparable_units. |
| `value` | dec | Y* | S/D | Null **iff** state != known (CHECK). Negative values are not rejected (ERPs can hold negative on-hand) but raise a conflict flag. `[A]` |
| `expected_arrival_date`, `arrival_state` | date, ValueState | Y | S | Only for `incoming`, only if the source is authoritative `[C 05]`; label "source-stated, not a commitment". |
| `derivation` | enum(source_supplied, formula_computed) | N | D | `available_to_promise` is `formula_computed` only via an approved `AvailabilityFormula` whose every operand is `known`. |

#### AvailabilityFormula and FreshnessPolicy (configuration, versioned, approved by a human)

- `AvailabilityFormula(id, name, version, operands[] (semantics list), includes_incoming bool, approved_by, approved_at, effective_from, retired_at, applies_to_scope)`. `[C 04 §D.3]` "approved formula". The formula **logic lives in code under this id**; the table only records approval and scope (no stored expressions). `includes_incoming=true` requires explicit separate approval `[C 06]` ("Do not convert incoming stock into current stock without explicit policy").
- `FreshnessPolicy(id, version, scope (global / location / category), display_max_age, draft_reference_max_age, approval_max_age, send_max_age, approved_by, effective_from)`. `[C 02]`: "valid_until or freshness policy"; `[C 06]`: re-check "if the snapshot exceeds the agreed freshness threshold". `[R]` Purpose-specific ages (display <= draft <= approval <= send in strictness). `[U]` All thresholds: no value is supplied anywhere in the docs. Placeholder values in synthetic seeds must be labelled placeholder.

---

### 1.9 Follow-up

#### FollowUpPolicy and BusinessCalendar (Phase 4)

`FollowUpPolicy(id, version, status draft/active/retired, effective_from, rules json(v), approved_by)` - rules: inactivity thresholds, SLAs, clarification wait time, escalation chain, contact-attempt caps `[C 04 §E]`. `BusinessCalendar(id, timezone, working_hours, holidays[])`. Every `FollowUpTask` stores `policy_id`, `policy_version`, `rule_id` so "why was this due then?" is reproducible.

#### FollowUpTask

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E1) | | | | |
| `lead_id` | id | N | Sys | |
| `task_type` | enum(request_missing_spec, confirm_candidate_with_technical, verify_stock_with_operations, prepare_availability_response, remind_owner, escalate_to_manager, other) | N | D/H | Mirrors `[C 04 §E]` actions. |
| `involves_customer_contact` | bool | N | D | Triggers consent/suppression checks at creation. |
| `owner_id` | id | Y | D/H | |
| `status` | enum(scheduled, in_progress, completed, cancelled, blocked, suppressed) | N | D/H | 3.5. Timing (not_due, due, overdue) is **derived** from `due_at`. |
| `due_at` | ts | N | D | **Computed by deterministic code** from policy + calendar. `[C 04 §E]`, `[C 01 Ph4 AC]`. The doc-07 tool signature takes `due_at` from the model: see 1.13 item 7. |
| `proposed_due_hint` | ts | Y | A | Advisory only; never copied into `due_at` without the deterministic function. |
| `rationale` | text | N | D/A | |
| `trigger_rule_id`, `policy_id`, `policy_version` | | N | D | `[C 02]`. |
| `source_evidence_id` | id | Y | Sys | |
| `draft_id` | id | Y | Sys | Optional link to the draft that serves this task. |
| `completion_outcome` | enum(customer_contacted, contact_attempted_no_response, internal_action_done, not_required, superseded) | Y | H | Mandatory on completion. `customer_contacted` requires a linked outbound `CommunicationEvent` or human-logged contact activity (inv. 20). |
| `completed_at`, `completed_by`, `completion_activity_id` | | Y | H | |
| `block_reason`, `suppress_reason` | enum | Y | D | |
| `attention_flag` | derived | | D | Overdue beyond escalation threshold; an attention list item, not a status. |

---

### 1.10 Communication (Phase 5)

#### CommunicationDraft (container)

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E1) | | | | |
| `lead_id` | id | N | Sys | |
| `channel` | enum(email, internal_note) | N | H/A | `[C 01 Ph5]` "email drafts and internal call/contact notes". An `internal_note` is never sent externally. `[A]` `internal_note` needs no approval/send machine (it is a LeadActivity); only `email` goes through 3.6/3.7. |
| `status` | enum(open, sent, discarded) | N | D/H | `sent` is set by the send machine. |
| `latest_version_no` | int | N | D | |
| `assigned_to`, `on_hold` | id, bool | Y/N | H | `[C 06]` "assign ... or hold". |
| `locked_by_send_request_id` | id | Y | D | Edits are refused while set (3.6). |
| `follow_up_task_id` | id | Y | Sys | |

#### DraftVersion (immutable)

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E2) | | | | |
| `draft_id`, `version_no` | id, int | N | Sys | Unique together; gap-free, strictly increasing. |
| `author` | Actor | N | Sys | `author_type` human or agent. |
| `ai_run_id` | id | Y | Sys | |
| `recipients` | json(v) | N | S/H/A | `to`, `cc`, `bcc` addresses **snapshotted** (not a live FK) - recipient change after approval must be detectable. Origin: AI may *propose* a recipient `[C 07 §Draft Composer]`; the human confirms. |
| `subject`, `body_text`, `body_html` | text | N/Y | A/H | |
| `attachments` | json(v) | Y | H | refs + content hashes. |
| `template_id`, `template_version` | text | Y | Sys | `[C 02]`. |
| `facts_used` | json(v) | N | A/D | List of `{claim, fact_type, ref (requirement field / accepted candidate / inventory quantity id), value_snapshot, state, evidence}`. Each claim classified: `customer_stated`, `verified_fact`, `source_observation (with checked_at)`. `[C 02 §CommunicationDraft]`, `[C 07]`. |
| `inventory_snapshot_ids` | list of id | Y | D | |
| `unresolved_questions`, `warnings` | json(v) | N | A/D | |
| `content_hash`, `hash_alg`, `hash_scope_version` | text | N | D | 3.6 (what is hashed). |
| `facts_hash` | text | N | D | Hash of the `facts_used` values (so a later fact change is detectable). |
| `status` | enum(draft, in_review, changes_requested, approved, rejected, withdrawn, superseded, sent) | N | D/H | The **only** mutable column of an otherwise immutable row `[R]`; changed only by the transition function and mirrored by audit events. Alternative: derive status from an append-only `DraftVersionEvent` table. Both acceptable; the derived option is purer, the column is simpler. |
| `precheck_result` | json(v) | N | D | Deterministic pre-send checks run at submit time `[C 04 §F.3]`. |

#### ApprovalRecord (immutable)

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E2) | | | | |
| `draft_id`, `version_no`, `content_hash`, `facts_hash` | | N | D | **Binding** `[C 02 §ApprovalRecord]`, `[C 06]`: the exact version and hash. |
| `decision` | enum(approved, rejected, changes_requested) | N | H | |
| `approver_id` | id | N | H | FK User, `kind=human` (CHECK / service-level invariant). |
| `approver_roles_at_decision` | list | N | D | Role snapshot. |
| `auth_context` | json(v) | N | D | Session id, auth method, auth time (no secrets). |
| `reviewed_checklist` | json(v) | N | D | What the review screen displayed (recipient, inventory timestamps, warnings) `[C 06 §Human approval requirements]`. |
| `comment` | text | Y | H | |
| `decided_at` | ts | N | Sys | |

**Validity is not a column.** An approval is *valid* at time t iff: decision = approved, AND `(draft_id, version_no)` is the draft's current latest version, AND the recomputed `content_hash` and `facts_hash` equal the stored ones, AND no `ApprovalRevocation` exists, AND (optionally) `now - decided_at <= approval_max_age`. `[R]`

#### ApprovalRevocation (immutable)

`approval_id`, `revoked_by` (human), `revoked_at`, `reason`, allowed only before a `SendRequest` for that approval reaches `dispatching`.

#### SendRequest (state machine; the durable "intent to send")

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E1) | | | | |
| `approval_id`, `draft_id`, `version_no`, `content_hash` | | N | Sys | Copied for auditability. |
| `send_group_id` | id | N | D | = `approval_id`. At most one accepted send per group (inv. 16). |
| `idempotency_key` | text unique | N | D | 5.7. |
| `requested_by` | id | N | H | Human with send permission (inv. 15). |
| `requested_at` | ts | N | Sys | |
| `status` | enum(requested, blocked, dispatching, accepted, failed_retryable, outcome_unknown, failed_permanent, cancelled) | N | D | 3.7. |
| `precheck_result` | json(v) | Y | D | Recipient allow/deny, consent, suppression, rate limit, role, hash, facts recheck - each pass/fail with reason code. |
| `connector` | text | N | Sys | e.g. `sandbox_mail` `[C 05]`. |
| `attempt_no`, `max_attempts`, `lease_expires_at`, `next_retry_at` | int, int, ts, ts | Y | D | Lease prevents two workers dispatching the same request. |
| `provider_message_id` | text | Y | S | |
| `error_category`, `safe_error_message` | | Y | D | |
| `reconciled_by`, `reconciliation_note` | Actor, text | Y | H/D | For `outcome_unknown` resolution. |

#### CommunicationEvent (append-only observations)

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E2) | | | | |
| `lead_id`, `send_request_id` | id | N / Y | Sys | |
| `direction` | enum(outbound, inbound) | N | S | |
| `event_type` | enum(provider_accepted, delivered, deferred, bounced_soft, bounced_hard, complaint, reply_received, delivery_unknown) | N | S | `delivery_unknown` is an explicit observation that the provider gives no delivery signal (so "delivered" is never assumed). |
| `provider_message_id`, `event_timestamp`, `received_at` | | N | S | |
| Provenance block (P) | | | | |
| `content_ref` | text | Y | Sys | For `reply_received`: evidence row, untrusted data. |

Derived on the draft view: `delivery_status` in {unknown (default), delivered, bounced, deferred, ...} from the latest-precedence event. `accepted` never implies `delivered`.

---

### 1.11 Consent and suppression (Phase 4/5; deliberately *not* on Lead)

#### ConsentRecord (append-only)

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E2) | | | | |
| `contact_id`, `address_normalised`, `channel` | | N | Sys | Keyed by address as well as contact so a merge cannot launder consent. |
| `purpose` | enum(enquiry_response, follow_up, marketing, other) | N | H/S | `[U]` Which purposes the business distinguishes. |
| `status` | enum(granted, denied, withdrawn) | N | S/H | |
| `basis` | enum(explicit_opt_in, enquiry_initiated, contract, other_declared, none_recorded) | N | S/H | `[U]` Legal basis categories - this document gives no legal advice; the business must define them. |
| `effective_from`, `recorded_at` | ts | N | S/Sys | |
| `evidence_id` | id | Y | Sys | Source attribution `[C 02]`. |

**Current consent** for a (contact/address, channel, purpose) = the latest record by `effective_from`; **no record = `unknown`**. `[R]` `unknown` must not be silently treated as `granted` for any real send. `[U]` Whether replying to an inbound enquiry is permitted without recorded consent (Q8).

#### SuppressionEntry (append-only; lifting is a new row)

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E2) | | | | |
| `scope_type` | enum(address, domain, contact) | N | S/H | |
| `address_normalised` or `address_hash`, `domain` | | Y | D | `[R]` Suppression is keyed by **address** so it survives contact merge/delete. `[U]` Privacy decision: store the address or only a hash when an erasure request conflicts with the need to keep suppressing. |
| `channel` | enum | N | | |
| `reason` | enum(unsubscribed, hard_bounce, complaint, manual_block, legal_hold, invalid_address) | N | S/H/D | Hard bounce may be recorded by deterministic code (protective, not an outbound side effect). |
| `effective_from`, `lifted_at`, `lifted_by`, `lift_reason` | | | | Lifting is a human, audited action. |

Precedence: **an active suppression always beats consent** `[R]`, `[C 05 §Email adapter]` ("Enforce recipient allow/deny checks, consent, suppression and rate limits").

---

### 1.12 Audit

#### AuditEvent (append-only; the authoritative history)

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E2) | | | | `[C 02 §AuditEvent]`, `[C 06 §Audit requirements]`. |
| `occurred_at`, `recorded_at` | ts | N | Sys | |
| `actor_type`, `actor_id` | enum(human, service, agent, system_job), id | N | Sys | |
| `on_behalf_of_user_id` | id | Y | Sys | For agent/service actions initiated by a human. |
| `action` | text (namespaced) | N | Sys | e.g. `lead.status_changed`, `draft.approved`, `send.blocked`. Catalogue in 3.x tables. |
| `target_type`, `target_id` | | N | Sys | |
| `lead_id` | id | Y | Sys | Denormalised for the lead timeline. |
| `outcome` | enum(success, denied, failed, noop) | N | Sys | **Denied and blocked attempts are audited too** (negative tests need evidence). |
| `reason_code` | text | Y | Sys | |
| `before_summary`, `after_summary` | json(v) | Y | Sys | Field names plus ids/hashes; PII values are **not** copied in (so erasure never requires editing audit) `[C 02]` "never store secrets or excessive sensitive payloads". |
| `correlation_id`, `causation_id`, `request_id` | text | N / Y | Sys | |
| `content_hash`, `approval_id`, `idempotency_key` | | Y | Sys | Present on approval/send events `[C 06 §Audit requirements]`. |
| `prev_event_hash`, `event_hash` | text | Y | D | Optional tamper-evidence chain (7.3 option). |

`[R]` Audit events are written **in the same database transaction** as the state change they describe (no best-effort logging). A state change without its audit row must be impossible (inv. 23).

---

### 1.13 Ambiguities in docs/02 and my resolutions

| # | Where | Ambiguity | Options | Recommended default |
|---|---|---|---|---|
| 1 | `02 §State vocabulary` vs line "Do not conflate" | The suggested lead lifecycle (`inventory_checked`, `draft_ready`, `awaiting_human_review`, `approved`, `sent`) mixes inventory, draft, approval and send states into the lead machine, directly contradicting the next paragraph. | (a) keep as is; (b) lead = sales lifecycle only, rest projected | (b). Mapping in 3.1. |
| 2 | `04 §Follow-up state machine` | `not_due -> due -> draft_prepared -> awaiting_review -> approved -> sent -> response_received` blends task, draft, approval, send and inbound reply. The next sentence says to keep them separate. | (a) one machine; (b) task machine + links to draft/send machines | (b). |
| 3 | `02 §Lead` `consent_status` | Consent is per contact, channel and purpose; a lead column cannot hold it. | Column vs records | Records; a derived summary on screens (M9). |
| 4 | `02 §Lead` `source_record_id` "when available" | Unique key with nulls: manual leads would all collide or all bypass uniqueness. | null allowed vs ForgeFlow-issued id | ForgeFlow issues `source_record_id` for sources that have none (5.2). |
| 5 | `02 §InventorySnapshot` | `valid_until` **or** freshness policy; `status` includes both `unavailable` and `unknown` without definitions. | store vs derive status; definitions | Derive; define in 3.4 (`unavailable` = attempt failed; `unknown` = attempt returned nothing usable; plus virtual `not_checked` = no snapshot exists). |
| 6 | `02 §CommunicationDraft` status | One status list mixes review, send result (`sent`, `failed`) and lifecycle (`superseded`). | one machine vs split | Version review state + SendRequest state + draft container state (M4, M5). |
| 7 | `07 §Tool design` vs `04 §E`, `01 Ph4 AC` | `create_internal_followup_task(lead_id, due_at, reason)` lets the model supply `due_at`, while the docs require deterministic due dates. | tool takes hint; tool takes no date | Tool takes `reason`, `task_type` and optional `proposed_due_hint`; the service computes `due_at`. (Hub: please reconcile with A1.) |
| 8 | `02 §CommunicationEvent` | One entity for send attempt, provider message, delivery and "response status". | one vs two | Two: SendRequest + CommunicationEvent (M5). |
| 9 | `CLAUDE` "deterministic rules **and/or** a human" confirms fit | Can rules alone confirm a candidate? | and vs or | Rules exclude/flag only; a human confirms (M7). |
| 10 | `02 §ProductRequirement` `candidate SKU(s)` field | Duplicates the `ProductCandidate` link and risks storing a fuzzy match as if confirmed. | store on requirement vs link | Only `stated_sku` (customer-quoted) lives on the requirement; candidates live in `ProductCandidate`. |
| 11 | `02` Lead `title`, `description` vs raw message | Where the raw enquiry lives (inline vs evidence). | | Raw text stored as `SourceEvidence`; `Lead.description` is a bounded copy for display. |
| 12 | `01 Ph1` "basic authentication/roles only to the extent agreed in Phase 0" | Whether Phase 1 enforces roles on every action. | | `User` + `UserRole` exist in Phase 1; permission checks are written as the same code path used later (cheap now). |

---

## 2. Value-object conventions

### 2.1 Quantity

`Quantity = { value: dec (string-encoded, never float), uom_code, semantics }`.
- `value` must be known to build a `Quantity`; an unknown quantity is a `QuantityObservation` (2.2), never a `Quantity` with a null.
- `semantics` is mandatory and drawn from the closed enum in 1.8, plus customer-side semantics: `requested`, `ordered`, `minimum_order`. A bare number with no unit and no semantics is invalid at every boundary (API, adapter, AI output).
- Integer-only units (EA) reject fractional values; decimal units keep scale as supplied. Rounding is never applied silently.
- Different `uom_code` => compare only via approved `UomConversion`, else `not_comparable_units` (inv. 25).

### 2.2 Unknown / NotChecked representation (the proposal)

**Storage `[R]`.** Every fact field that can be unknown is stored as the triple:

| Part | Rule |
|---|---|
| `state` | enum **known / unknown / not_checked / not_applicable** |
| `value` (+ unit) | **NULL if and only if `state != known`** (database CHECK + application validation). `0` is a legal value only with `state=known`, a source and a timestamp. |
| `unknown_reason` | Required when `state` is `unknown` or `not_checked`. Closed enum: `not_stated_by_customer`, `ambiguous_wording`, `source_omitted`, `source_error`, `source_unavailable`, `not_authoritative`, `formula_not_approved`, `operand_unknown`, `stale`, `not_comparable_units`, `withheld_by_policy`, `not_yet_extracted`, `not_yet_requested`. |

Definitions: **known** = a value with source/evidence; **unknown** = we looked (or the customer/source was asked) and cannot state it; **not_checked** = no attempt has been made; **not_applicable** = the concept does not apply (e.g. `incoming` for a made-to-order item, if the source says so). `not_applicable` is a *source/human assertion*, never a default for "missing".

**Propagation `[R]`.** Any deterministic arithmetic or comparison with an operand whose state is not `known` yields `unknown` with `unknown_reason=operand_unknown`. Examples: `available_to_promise` = on_hand - reserved is `unknown` when `reserved` is unknown; "does 3,200 cover 2,000?" is `unknown` when ATP is unknown. There is no coalesce-to-zero anywhere.

**Display `[R]`.**

| Situation | UI text and style | API / JSON | CSV / export | Model-facing (AI tool output) |
|---|---|---|---|---|
| known | `3,200 EA` + source, location, "checked 2026-11-27 09:00 UTC" | `{"state":"known","value":"3200","unit":"EA","semantics":"on_hand",...}` | value + unit columns | same JSON |
| unknown | Badge **Unknown** + reason in words, e.g. "Unknown - reserved quantity not supplied by source" | `{"state":"unknown","value":null,"reason":"source_omitted"}` | literal `UNKNOWN` (never blank, never 0) | same JSON, never omitted |
| not checked | Badge **Not checked** (different colour) + "Check stock" action | `{"state":"not_checked","reason":"not_yet_requested"}` | `NOT_CHECKED` | same JSON |
| not applicable | "n/a (source: made to order)" | `{"state":"not_applicable","reason":...}` | `N/A` | same JSON |
| stale (derived) | known value kept visible, amber **Stale** tag with age; ATP/availability *statement* suppressed | effective status included | status column | statement withheld; status given |

Rules: no field is ever rendered as an empty cell or a dash; **absence of a row is rendered as Not checked**, not as zero stock; a list total over mixed known/unknown rows must be labelled "known part only: X + n unknown" and is never offered to the Draft Composer.

### 2.3 Money (deferred)

`[C CLAUDE]` forbids invented prices; `[C 03 §Deterministic code]` lists "price lookup and quote arithmetic" as deterministic work; `[C 00 §6]` puts quotations out of scope initially. **No Money entity or field in Phases 1-4.** `[R]` If ever introduced: `{amount_minor: int, currency: ISO 4217, scale: int, price_basis (list/contract/quote), valid_from, valid_to, source, checked_at}`, never float, with the same `known/unknown` state, and prices exposed to the AI only as read-only verified facts. `[U]` Whether price is ever in scope for this project (Q10).

### 2.4 Timestamp and date

- **Instant** = UTC, timezone-aware, millisecond or finer precision; naive timestamps are rejected at every boundary `[C rules/backend]`. Stored as `timestamptz` or ISO-8601 with `Z` plus CHECK (7.1).
- Source-supplied local times are converted to UTC; keep `source_timezone` where relevant (business hours, "next month").
- **Relative expressions** ("next month", "by Friday") are resolved against `source_received_at` **in the customer's or company's timezone** `[U]` (default: company business-calendar timezone), producing a **DateWindow** `{start date, end date, precision, basis=inferred, rationale}`, not a fake exact instant.
- Injectable clock in all deterministic logic (freshness, due dates) so tests control `now`.

### 2.5 EvidenceRef

`EvidenceRef = { evidence_id, locator: { type: char_span | page | form_field | message_id | cell | row, value }, excerpt_hash?, content_hash_at_capture }`. It points to immutable `SourceEvidence`; dereferencing a purged item returns metadata with `content_purged_at`, never a broken link. `[C 02]`, `[C 07]`.

### 2.6 Provenance

`Provenance = { source_system, source_record_id, source_revision, source_timestamp, observed_at, ingested_at, source_event_id, normaliser_version, correlation_id, data_origin, derivation: source_provided | derived | human_entered | ai_proposed | system_computed }`. This is the block P in 1.0. Rule: **no ingested or AI-derived row without it** (inv. 26).

### 2.7 Actor

`Actor = { actor_type: human | service | agent | system_job, actor_id, on_behalf_of_user_id?, session_id? }`. The `agent` actor type exists only so audit can show that a model proposed something; it can never hold a role that permits approval, send, candidate acceptance or conflict resolution (inv. 17).

### 2.8 ContentHash

`{ alg: "sha256", scope_version, hex }`. Always computed over a **canonical serialisation** (stable key order, Unicode normalised, line endings normalised); `scope_version` says exactly which fields were included. Changing the scope version is a deliberate, audited change; old approvals keep the old scope version.

### 2.9 CorrelationId and CausationId

`correlation_id`: opaque ULID created at the first ingress (HTTP request, webhook, scheduler tick, seed run, CLI command) and propagated through every record, log line, adapter call and AI run in that causal chain `[C 05]`, `[C 03 §Reliability]`. `causation_id`: id of the event or command that directly caused this one. Neither is a security token; neither is used for deduplication.

### 2.10 IdempotencyKey

`IdempotencyKey = "<scope>:<component>|<component>|..."` as a deterministic string, with stored `request_hash` so reuse with a different payload is detected as `conflict`. Scopes: `inbound`, `api_command` (client-supplied header for create/submit actions), `send`, `ai_run` (optional cache). Exact compositions in 5.2 and 5.7. `[C 03]`, `[C rules/backend]`.

---

## 3. State machines

Conventions: each machine is a **table-driven transition map in the domain layer** (data, not scattered `if`s), exercised by a table-driven test that asserts every listed transition passes with its guard and **every unlisted (from, event) pair is rejected** and audited as `outcome=denied`. Actors: `H:<role>` = authenticated human; `Sys` = deterministic application code; `AI` = model output, which can **only** appear as a proposal that Sys or H applies.

### 3.1 Where the doc-02 / doc-04 states went

| Doc state | New home |
|---|---|
| `new, triage, needs_information, qualified, on_hold, disqualified, won, lost, closed` | Lead status (3.2) |
| `duplicate_candidate` | `DuplicateCandidate` row in `proposed` + derived Lead flag "possible duplicate" |
| `product_review` | `ProductCandidate.decision` and `ProductRequirement.status` |
| `inventory_checked` | Effective status of referenced snapshots (3.4); a lead has no such state |
| `follow_up_recommended` | A `FollowUpTask` in `scheduled` (3.5) |
| `draft_ready, awaiting_human_review, approved` | `DraftVersion.status` (3.6) |
| `sent` | `SendRequest.status=accepted` and `CommunicationDraft.status=sent` (3.7) |
| `integration_error` | Derived from latest `SourceEvent`/`IntegrationRun` error; attention flag, not lead status |
| `needs_human_attention` | Derived attention list (reason codes); not a status |
| Follow-up: `not_due, due, overdue` | Derived timing of `FollowUpTask` |
| Follow-up: `draft_prepared, awaiting_review, approved, sent` | Draft/Send machines |
| Follow-up: `response_received` | Inbound `CommunicationEvent(reply_received)` |
| Follow-up: `cancelled, suppressed, blocked, failed` | `FollowUpTask.status` (cancelled, suppressed, blocked); `failed` => SendRequest |

---

### 3.2 Lead lifecycle

States: `new`, `triage`, `needs_information`, `qualified`, `on_hold`, `won`, `lost`, `closed`, `disqualified`, `merged`. Terminal-ish: `won`, `lost`, `closed`, `disqualified`, `merged` (reopen only by manager; `merged` only by revert).

```mermaid
stateDiagram-v2
    [*] --> new : intake_accepted
    new --> triage : triage_started
    new --> disqualified : disqualify
    triage --> needs_information : info_needed
    needs_information --> triage : information_received
    triage --> qualified : qualify
    qualified --> needs_information : reopen_for_info
    triage --> on_hold : hold
    needs_information --> on_hold : hold
    qualified --> on_hold : hold
    on_hold --> triage : resume
    triage --> disqualified : disqualify
    needs_information --> disqualified : disqualify
    qualified --> disqualified : disqualify
    qualified --> won : mark_won
    triage --> lost : mark_lost
    needs_information --> lost : mark_lost
    qualified --> lost : mark_lost
    on_hold --> lost : mark_lost
    triage --> closed : close
    needs_information --> closed : close
    qualified --> closed : close
    on_hold --> closed : close
    won --> triage : reopen
    lost --> triage : reopen
    closed --> triage : reopen
    disqualified --> triage : reopen
    new --> merged : merge_applied
    triage --> merged : merge_applied
    needs_information --> merged : merge_applied
    qualified --> merged : merge_applied
    on_hold --> merged : merge_applied
    merged --> triage : merge_reverted
```

(`on_hold` resumes to `pre_hold_status`; the diagram shows `triage` for readability.)

| ID | From | Event | Guard | To | Actor | Audit event |
|---|---|---|---|---|---|---|
| L1 | (none) | intake_accepted | Minimum fields valid; source key not already linked (else replay path 5.3); `data_origin` consistent | new | Sys (adapter ingestion) or H:sales_rep (manual entry) | `lead.created` |
| L2 | new | triage_started | `owner_id` set (claim or assign) | triage | H:sales_rep, H:sales_manager (assign); Sys only if an approved assignment rule exists `[U]` | `lead.triage_started` |
| L3 | triage | info_needed | At least one required requirement field is `unknown`, or a clarification question is recorded; reason code | needs_information | H:sales_rep, H:sales_manager. AI may *suggest*, not apply `[C 06]` | `lead.needs_information` |
| L4 | needs_information | information_received | New inbound activity linked to the lead, or a human logs the information | triage | Sys (on inbound linked event: deterministic, raises attention only) or H | `lead.information_received` |
| L5 | triage | qualify | Contact resolved (`contact_resolution=resolved`) or explicit human override with reason; >= 1 requirement line with `product_family` and `quantity` known; **no open lead-level DuplicateCandidate** (`[R]`, avoids working duplicates; see Q9) | qualified | H:sales_rep (owner), H:sales_manager | `lead.qualified` |
| L6 | qualified | reopen_for_info | Reason code | needs_information | H | `lead.reopened_for_info` |
| L7 | triage, needs_information, qualified | hold | Reason code; optional `resume_on` date; stores `pre_hold_status` | on_hold | H | `lead.held` |
| L8 | on_hold | resume | Human action (a `resume_on` date only creates a reminder, never transitions) | `pre_hold_status` | H | `lead.resumed` |
| L9 | new, triage, needs_information, qualified | disqualify | Reason code from closed list (spam, out_of_scope, not_a_customer, other) | disqualified | H:sales_rep, H:sales_manager | `lead.disqualified` |
| L10 | qualified | mark_won | Human decision; optional reference to the order in the system of record (ForgeFlow does **not** create or confirm orders `[C CLAUDE]`) | won | H:sales_rep (owner), H:sales_manager | `lead.won` |
| L11 | triage, needs_information, qualified, on_hold | mark_lost | Loss reason code | lost | H | `lead.lost` |
| L12 | triage, needs_information, qualified, on_hold | close | Reason code (withdrawn_by_customer, duplicate_handled_elsewhere, no_longer_relevant, other) | closed | H | `lead.closed` |
| L13 | won, lost, closed, disqualified | reopen | Manager role; reason; open tasks are not auto-revived | triage | H:sales_manager | `lead.reopened` |
| L14 | any non-terminal | merge_applied | DuplicateCandidate in `confirmed` and being applied (3.3 D4); survivor chosen by a human | merged | Sys executing a human-confirmed merge | `lead.merged` |
| L15 | merged | merge_reverted | DuplicateCandidate `applied -> reverted` by manager (D5) | `status_before_merge` | H:sales_manager via D5 | `lead.merge_reverted` |

**Illegal transitions (enforced in application code, audited as `denied`):** new -> qualified/won (must pass triage); needs_information -> won; any -> won except from qualified; any terminal -> non-terminal except L13/L15; any transition performed by an `agent` actor; any value outside the enum (in particular `approved`, `sent`, `awaiting_human_review`, `inventory_checked` can never be a lead status); a source event overwriting `status` (source stage only updates `source_stage_raw`); qualify without an owner; resume to a state other than `pre_hold_status`. Also illegal: setting `won`/`lost` automatically from a source stage change (that would be changing business outcome from data); `[U]` whether the business wants Odoo's won/lost to be *proposed* to a human (Q1).

---

### 3.3 DuplicateCandidate resolution

`DuplicateCandidate`

| Field | Type | Null | Origin | Notes |
|---|---|---|---|---|
| (E1) | | | | |
| `subject_type` | enum(lead, contact, company) | N | Sys | |
| `left_id`, `right_id` | id | N | Sys | Stored ordered (left < right); unique `(subject_type, left_id, right_id, signal_set_hash)`. |
| `method` | enum(deterministic_identifier, fuzzy_name, fuzzy_text, ai_suggested) | N | Sys | `deterministic_identifier` = same normalised email/phone/domain, **not** the same source key (that is a replay, not a duplicate). |
| `signals` | json(v) | N | D | Which identifiers/fields matched, with values' hashes; `signals_schema_version`. |
| `strength` | enum(weak, moderate, strong) | N | D | Never numeric-probability theatre. |
| `rule_id`, `rule_version` | | N | Sys | |
| `status` | enum(proposed, dismissed, confirmed, applied, reverted, superseded) | N | D/H | |
| `resolution_kind` | enum(link, merge) | Y | H | |
| `survivor_id`, `mapping` | id, json(v) | Y | H/D | For merge: which record survives; map of moved children. |
| `decided_by`, `decided_at`, `decision_reason` | | Y | H | |
| `apply_error` | text | Y | D | If application fails, status stays `confirmed`. |

```mermaid
stateDiagram-v2
    [*] --> proposed : candidate_detected
    proposed --> dismissed : dismiss
    proposed --> confirmed : confirm
    proposed --> superseded : signals_invalidated
    dismissed --> proposed : reopen_with_new_evidence
    confirmed --> applied : apply_succeeded
    confirmed --> confirmed : apply_failed_retry
    confirmed --> proposed : unconfirm_before_apply
    applied --> reverted : revert
    reverted --> [*]
    superseded --> [*]
```

| ID | From | Event | Guard | To | Actor | Audit event |
|---|---|---|---|---|---|---|
| D1 | (none) | candidate_detected | Pair is not an exact source-key match (that is idempotent replay, 5.3); no existing `dismissed` row with the same `signal_set_hash`; both records active | proposed | Sys (rule id recorded). **Never `confirmed` at creation, whatever the strength.** | `duplicate.proposed` |
| D2 | proposed | dismiss | Reason required | dismissed | H:sales_rep, H:sales_manager | `duplicate.dismissed` |
| D3 | proposed | confirm | Chooses `resolution_kind`; for merge chooses survivor; both records readable by the actor; neither is in a state with an in-flight send (`locked_by_send_request_id`) | confirmed | H:sales_rep (owner) or H:sales_manager. Never Sys, never AI. | `duplicate.confirmed` |
| D4 | confirmed | apply_succeeded | Merge transaction: re-point children, set `merged_into_*`, move source links to survivor, keep both rows; idempotent | applied | Sys (executing the human decision) | `duplicate.applied` |
| D4b | confirmed | apply_failed_retry | Transient failure; error recorded | confirmed | Sys | `duplicate.apply_failed` |
| D5 | applied | revert | Manager only; children carry `original_parent_id` so partition is possible; reason | reverted | H:sales_manager | `duplicate.reverted` |
| D6 | proposed | signals_invalidated | A member was edited, archived or merged so the match no longer holds | superseded | Sys | `duplicate.superseded` |
| D7 | dismissed | reopen_with_new_evidence | New signal set (different `signal_set_hash`) | proposed | Sys (creates new candidate row; old remains dismissed) | `duplicate.proposed` |
| D8 | confirmed | unconfirm_before_apply | Not yet applied | proposed | H:sales_manager | `duplicate.unconfirmed` |

**Illegal (application code):** proposed -> applied (auto-merge) for any `method`/`strength`; `confirmed` by Sys/AI; merge across different `subject_type`; merging when either lead has a `SendRequest` in `requested/dispatching/outcome_unknown`; applying twice (idempotent no-op, audited `noop`); deleting a merged-away record (it is retained with pointer).
`[R]` Merges are **non-destructive and reversible**: both rows survive, children keep their pre-merge parent id, suppression/consent stay keyed to addresses.

Open choice (Q9): whether an *exact normalised-email* match on **Contacts** may be auto-linked (not merged). `[R]` Default no: every non-source-key match becomes a `proposed` candidate in Phases 2-4; revisit with measured duplicate-rate evidence `[C 00 §8]`.

---

### 3.4 InventorySnapshot status (effective status, derived)

Snapshots are immutable. What changes is the *effective status* a reader computes. Statuses `[C 02]`: `current`, `stale`, `unavailable`, `conflicting`, `unknown`; I add the terminal `superseded` and the virtual `not_checked` (no snapshot exists).

**Definitions `[R]`:**
- `current` - fetch ok, at least one quantity `known`, within the freshness limit for the asking purpose.
- `stale` - was current; age exceeds the limit for the asking purpose. **Per purpose**: the same snapshot can be fine to *display* and too old to *approve*.
- `unavailable` - the fetch **attempt failed** (error category recorded). No quantities are claimed.
- `unknown` - fetch succeeded but yielded nothing usable (no quantity `known`, or location/unit unmapped).
- `conflicting` - two observations of the same (variant, location) disagree beyond the agreed tolerance, or one is internally inconsistent.
- `superseded` - a newer successful snapshot for the same (variant, location, source) exists; kept as history.
- `not_checked` - no snapshot row.

**Effective-status function (ordered rules, first match wins):**

| Order | Condition | Effective status |
|---|---|---|
| 1 | Snapshot has a newer successful sibling (same variant+location+source) | superseded |
| 2 | Snapshot is flagged in an unresolved conflict (6 below) | conflicting |
| 3 | `fetch_outcome` in {source_unavailable, not_found, permission_denied, rate_limited, error} | unavailable |
| 4 | No `known` quantity, or location/unit unmapped | unknown |
| 5 | `now - observation_time > limit(purpose)` or `now > source_valid_until` | stale |
| 6 | otherwise | current |

`limit(purpose)` = the age from `FreshnessPolicy` for `purpose` in {display, draft_reference, approval, send}. `[R]` The policy version recorded on the snapshot is used so past judgements are reproducible; a *new* policy applies to new reads of old snapshots only via explicit re-evaluation. A failed attempt **never refreshes or alters** an earlier good snapshot; the UI shows "last attempt failed at T" next to the older observation's age.

**Conflict detection (Sys):** (a) same variant+location, different sources, `observation_time` within the conflict window, same-semantics values differ by more than tolerance; (b) internal: `reserved > on_hand`, negative `on_hand`, `available_to_promise > on_hand` without an approved incoming-inclusive formula, mismatched units. `[U]` Tolerance and window; `[U]` which source wins when Odoo and another system disagree (blocked on the source-of-truth matrix `[C 01 Ph0]`).

```mermaid
stateDiagram-v2
    [*] --> current : fetch_ok_with_known_quantities
    [*] --> unknown : fetch_ok_nothing_usable
    [*] --> unavailable : fetch_failed
    current --> stale : age_exceeds_limit
    current --> conflicting : disagreement_detected
    stale --> conflicting : disagreement_detected
    conflicting --> current : resolved_by_inventory_user_or_agreeing_snapshot
    conflicting --> stale : resolved_but_old
    current --> superseded : newer_ok_snapshot
    stale --> superseded : newer_ok_snapshot
    conflicting --> superseded : newer_ok_snapshot_resolves
    unknown --> superseded : newer_ok_snapshot
    unavailable --> superseded : newer_ok_snapshot
    superseded --> [*]
```

| ID | From | Event | Guard | To | Actor | Audit event |
|---|---|---|---|---|---|---|
| I1 | (none) | fetch_ok_with_known_quantities | `fetch_outcome` ok/partial; location and unit mapped; >= 1 quantity known | current (or stale if already past limit) | Sys (inventory adapter) | `inventory.snapshot_recorded` |
| I2 | (none) | fetch_ok_nothing_usable | Source answered but no known quantity or unmapped | unknown | Sys | `inventory.snapshot_unknown` |
| I3 | (none) | fetch_failed | Any non-ok outcome; error category recorded; **previous snapshots untouched** | unavailable | Sys | `inventory.fetch_failed` |
| I4 | current | age_exceeds_limit | `now - observation_time > limit(purpose)` | stale | Time (derived on read; no write, no job required) | none (derived) |
| I5 | current, stale, unknown, unavailable | newer_ok_snapshot | Newer successful snapshot same variant+location+source | superseded | Sys | `inventory.snapshot_superseded` |
| I6 | current, stale | disagreement_detected | Conflict rule (a) or (b) matches | conflicting | Sys | `inventory.conflict_detected` |
| I7 | conflicting | resolved | Inventory user picks the authoritative observation with reason, or a later agreeing snapshot arrives | current or stale (by clock) | H:inventory_user, H:sales_manager; or Sys on agreeing snapshot | `inventory.conflict_resolved` |

**Illegal / forbidden (application code):** editing any snapshot or quantity; treating `unavailable`, `unknown` or `stale` as "zero" or as "in stock"; promoting `unavailable` to `current` without a new successful fetch; computing ATP when any operand is not `known` or no approved formula applies; adding `incoming` into `on_hand`/ATP unless the approved formula says so; a human or AI hand-setting `current`; storing a stale label as authoritative; deleting a snapshot (retention purge only, metadata kept).

**What each consumer may do with each status `[R]`:**

| Effective status | Show on screen | Use in AI context | Cite in a draft as a fact | Allow approval |
|---|---|---|---|---|
| current | yes, with source/location/checked_at | yes, with semantics | yes, as "observed at T", never as a reservation or promise | yes |
| stale | yes, amber, with age | yes, flagged stale | no (re-check first) | only after re-check or explicit policy `[C 06]` |
| unavailable | yes, "check failed" + last good observation separately | state "unavailable" | no | no (blocking if the draft refers to availability) |
| unknown | yes, "Unknown" + reason | state "unknown" | no | no |
| conflicting | yes, both observations side by side | state "conflicting" | no | no |
| not_checked | yes, "Not checked" + action | state "not_checked" | no | no |

---

### 3.5 FollowUp (internal task) - not communication

```mermaid
stateDiagram-v2
    [*] --> scheduled : task_created
    [*] --> suppressed : created_but_contact_suppressed
    scheduled --> in_progress : start
    scheduled --> completed : complete
    in_progress --> completed : complete
    scheduled --> cancelled : cancel
    in_progress --> cancelled : cancel
    scheduled --> blocked : precondition_failed
    blocked --> scheduled : precondition_restored
    scheduled --> suppressed : suppression_or_consent_withdrawn
    blocked --> suppressed : suppression_or_consent_withdrawn
    blocked --> cancelled : cancel
    completed --> [*]
    cancelled --> [*]
    suppressed --> [*]
```

Timing is derived, not stored: `not_due` (now < due_at), `due` (due_at <= now < due_at + grace), `overdue` (now >= due_at + grace; grace from policy). Escalation creates a *new* task for the manager (F1), it does not mutate the old one.

| ID | From | Event | Guard | To | Actor | Audit event |
|---|---|---|---|---|---|---|
| F1 | (none) | task_created | `due_at` computed by the deterministic function (policy version, calendar, owner timezone); lead non-terminal; if `involves_customer_contact`: consent/suppression evaluated and recorded; attempt-cap not exceeded | scheduled | Sys (rule engine, may be triggered by an AI *recommendation* that the engine validates) or H | `followup.created` |
| F1b | (none) | created_but_contact_suppressed | `involves_customer_contact` and address suppressed (or consent policy denies) | suppressed | Sys | `followup.suppressed` |
| F2 | scheduled | start | Owner or manager | in_progress | H | `followup.started` |
| F3 | scheduled, in_progress | complete | `completion_outcome` required; `customer_contacted` requires a linked outbound `CommunicationEvent`(accepted) or human-logged contact activity | completed | H (owner/manager). Never Sys, never AI. | `followup.completed` |
| F4 | scheduled, in_progress, blocked | cancel | Reason (lead closed/merged, superseded by new evaluation, no longer needed) | cancelled | H or Sys (on lead terminal/merged) | `followup.cancelled` |
| F5 | scheduled | precondition_failed | e.g. no recipient, owner disabled, awaiting inventory re-check | blocked | Sys | `followup.blocked` |
| F6 | blocked | precondition_restored | | scheduled (due_at recomputed) | Sys or H | `followup.unblocked` |
| F7 | scheduled, blocked | suppression_or_consent_withdrawn | New suppression/withdrawal for the contact/address | suppressed | Sys | `followup.suppressed` |

**Illegal (application code):** completed/cancelled/suppressed -> anything (create a new task); AI or Sys marking `completed`; completing a customer-contact task as `customer_contacted` without evidence; a task state change updating `Lead.last_customer_contact_at` or `Lead.status`; `due_at` set from a model value or edited without recomputation (a human override is a separate audited `followup.due_overridden` with reason, bounded by policy) `[R]`; tasks created for a lead in a terminal state; sending anything *as a consequence of* a task becoming due (sending is only a human action from a draft, 3.6/3.7).

---

### 3.6 CommunicationDraft / DraftVersion review and approval

`DraftVersion.status`: `draft`, `in_review`, `changes_requested`, `approved`, `rejected`, `withdrawn`, `superseded`, `sent`. `CommunicationDraft.status`: `open`, `sent`, `discarded`.

```mermaid
stateDiagram-v2
    [*] --> draft : version_created
    draft --> in_review : submit_for_review
    in_review --> approved : approve
    in_review --> rejected : reject
    in_review --> changes_requested : request_changes
    approved --> withdrawn : revoke_approval
    draft --> superseded : newer_version_saved
    in_review --> superseded : newer_version_saved
    changes_requested --> superseded : newer_version_saved
    approved --> superseded : newer_version_saved
    withdrawn --> superseded : newer_version_saved
    rejected --> superseded : newer_version_saved
    approved --> sent : send_accepted
    sent --> [*]
```

| ID | From | Event | Guard | To | Actor | Audit event |
|---|---|---|---|---|---|---|
| C1 | (none) / any non-sent version | version_created | `version_no = latest+1`; `content_hash`/`facts_hash` computed; draft not locked by an in-flight send; draft `open`; if `author` is `agent` the content passes schema validation; previous non-sent versions move to `superseded` in the same transaction | draft | AI (via `save_communication_draft`) or H (edit/save) | `draft.version_created` (+ `draft.approval_invalidated` if the prior version was `approved`) |
| C2 | draft | submit_for_review | Deterministic prechecks recorded in `precheck_result`: recipient present and syntactically valid, mandatory fields, referenced facts exist, warnings computed; blocking errors prevent submit | in_review | H, or Sys auto-queue for AI-authored drafts that pass prechecks | `draft.submitted_for_review` |
| C3 | in_review | approve | Actor is human with approve permission and authenticated session; version is latest; recomputed hashes equal stored; no blocking precheck; every referenced inventory fact meets `approval_max_age` or was re-checked (a changed value forces a new version, not approval); review screen content recorded in `reviewed_checklist`; `[U]` author != approver | approved (+ insert `ApprovalRecord`) | H:sales_rep, H:sales_manager (final role set `[U]`) | `draft.approved` (actor, version, content_hash, facts_hash, correlation_id) |
| C4 | in_review | reject | Reason | rejected (+ `ApprovalRecord` decision=rejected) | H | `draft.rejected` |
| C5 | in_review | request_changes | Comment | changes_requested (+ `ApprovalRecord` decision=changes_requested) | H | `draft.changes_requested` |
| C6 | approved | revoke_approval | No `SendRequest` for this approval in `dispatching`, `accepted`, `outcome_unknown` | withdrawn (+ `ApprovalRevocation`) | H (approver or manager) | `draft.approval_revoked` |
| C7 | draft, in_review, changes_requested, approved, withdrawn, rejected | newer_version_saved | See C1 | superseded | Sys (side effect of C1) | `draft.version_superseded` |
| C8 | approved | send_accepted | `SendRequest` reached `accepted` (3.7 S4) | sent; draft container -> `sent` | Sys (from the send machine only) | `draft.sent` |
| C9 | open draft | discard | No send in flight | draft container `discarded` (versions retained) | H | `draft.discarded` |

**Edit-after-approval invalidation (what actually happens):**

| Scenario | Result | Enforced by |
|---|---|---|
| Approved v2, user edits body | New version v3 (`draft`); v2 -> `superseded`; `ApprovalRecord(v2)` is retained but **inert** (fails the validity test because v2 is no longer latest); audit `draft.approval_invalidated`; v3 must be submitted and approved again | C1, validity function; domain service |
| User changes a recipient on the contact record after approval | Recipient is snapshotted in the version; send precheck compares the *approved recipient set* with the current allow/suppression state; contact edit does not alter the version; if the human wants a different recipient it is a new version | send precheck (S2) |
| Edit attempted while a `SendRequest` is `dispatching` | Refused (`draft.locked_by_send_request_id` set) | C1 guard |
| Edit attempted after `accepted` | Refused: version is `sent`, immutable; a follow-up message is a **new CommunicationDraft** | C1 guard |
| Fact referenced by the draft changes (inventory re-check differs) | Send blocked `facts_changed`; regeneration yields a new version needing approval | S2 guard (facts compare by values and states, not snapshot id) |
| Approver account disabled after approving | Approval stays valid `[A]` (decision was made by an authorised person at that time) but is displayed; send still requires a *current* human with send permission | `[U]` Q5 |
| Same content approved twice | Two `ApprovalRecord`s allowed; send group is per approval (one send per approval) | inv. 16 |

**What is hashed (`hash_scope_version` 1) `[R]`:** canonical serialisation of {draft_id, version_no, channel, sender identity, recipients (to/cc/bcc, normalised), subject, body_text, body_html, attachment content hashes, template id+version, in-reply-to reference}. `facts_hash`: canonical serialisation of `facts_used` {claim, ref, value, unit, state, snapshot checked_at}. Algorithm SHA-256; both stored. Verification is recomputed from the stored version at approval **and again** at send. (Cross-check with the security spoke, A4, which may refine this scope.)

**Illegal (application code):** approve by AI/service actor or by a role without permission; approve a non-latest version; approve a version whose hash does not recompute; approving a draft with blocking prechecks; any UPDATE of content columns on `DraftVersion`; deleting a version or an approval; `approved` -> `in_review` (a re-review is a new version); `sent` -> anything.

---

### 3.7 Send (SendRequest) - including retry without duplicates

```mermaid
stateDiagram-v2
    [*] --> requested : human_requests_send
    requested --> blocked : precheck_failed
    requested --> cancelled : cancel_or_approval_invalidated
    requested --> dispatching : precheck_passed_and_claimed
    dispatching --> accepted : provider_accepted
    dispatching --> failed_retryable : provider_rejected_transient
    dispatching --> failed_permanent : provider_rejected_permanent
    dispatching --> outcome_unknown : timeout_or_lease_expired
    failed_retryable --> dispatching : retry_with_same_key
    failed_retryable --> failed_permanent : attempts_exhausted
    failed_retryable --> cancelled : cancel
    outcome_unknown --> accepted : reconciled_accepted
    outcome_unknown --> failed_retryable : reconciled_not_sent
    outcome_unknown --> failed_permanent : human_gives_up
    accepted --> [*]
    blocked --> [*]
    failed_permanent --> [*]
    cancelled --> [*]
```

| ID | From | Event | Guard | To | Actor | Audit event |
|---|---|---|---|---|---|---|
| S1 | (none) | human_requests_send | Actor is human with send permission, authenticated; `DraftVersion.status=approved`; approval **valid** (3.6); no existing `SendRequest` in `send_group` in {requested, dispatching, accepted, outcome_unknown, failed_retryable} (if one exists, return it: idempotent); idempotency key unique insert succeeds | requested | H:sales_rep, H:sales_manager. The model cannot reach this use case `[C 06]`, `[C 07]`. | `send.requested` |
| S2 | requested | precheck_failed | Any of: recipient not in allow list / invalid; active suppression; consent policy denies (unknown consent denies unless policy allows `[U]`); rate limit; approver/sender permission revoked; hash recompute mismatch; draft not latest; facts re-check changed values or could not be verified (`facts_changed`, `facts_unverifiable`); sandbox/production mode mismatch. **Every reason code recorded** | blocked | Sys | `send.blocked` (reason codes) |
| S3 | requested | precheck_passed_and_claimed | Same checks pass **inside the same transaction as the claim**; compare-and-set on `status` with lease; sets `locked_by_send_request_id`; `attempt_no` incremented | dispatching | Sys | `send.dispatch_started` |
| S4 | dispatching | provider_accepted | Provider returns success with `provider_message_id` (sandbox equivalent in dev) | accepted (+ `CommunicationEvent(provider_accepted)`; draft version -> sent via C8; lead activity logged) | Sys | `send.accepted` |
| S5 | dispatching | provider_rejected_transient | Error category `transient` or `rate_limited` **and** the provider explicitly did not accept; `attempt_no < max_attempts` | failed_retryable | Sys | `send.failed_retryable` |
| S6 | dispatching | provider_rejected_permanent | Category `validation`, `permission`, `business_rule` or permanent bounce at submit | failed_permanent | Sys | `send.failed_permanent` |
| S7 | dispatching | timeout_or_lease_expired | Request may have reached the provider; result unknown | outcome_unknown | Sys | `send.outcome_unknown` |
| S8 | failed_retryable | retry_with_same_key | **Full precheck re-run** (consent/suppression/approval/hash may have changed); backoff elapsed; same `idempotency_key`; `[U]` automatic vs human-triggered retry (Q4) | dispatching | Sys within a human-bounded window, else H | `send.retry` |
| S9 | failed_retryable | attempts_exhausted | `attempt_no = max_attempts` | failed_permanent | Sys | `send.failed_permanent` |
| S10 | outcome_unknown | reconciled_accepted | Provider lookup by idempotency key/Message-ID finds the message, or a human supplies provider evidence | accepted | Sys (lookup) or H | `send.reconciled_accepted` |
| S11 | outcome_unknown | reconciled_not_sent | Provider gives an **authoritative negative** (supports idempotent lookup), or a human attests "not sent" with a note | failed_retryable | Sys or H:sales_manager | `send.reconciled_not_sent` |
| S12 | outcome_unknown | human_gives_up | Human closes it, marking "not sent" **or** "unknown" (risk of duplicate recorded) | failed_permanent | H | `send.abandoned` |
| S13 | requested, failed_retryable | cancel_or_approval_invalidated | Human cancel, or approval revoked/superseded before the next dispatch | cancelled | H or Sys | `send.cancelled` |

**No-duplicate-send design `[R]`:** (1) the `SendRequest` row (unique `idempotency_key`) is inserted **before** any provider call; (2) a lease + compare-and-set means one worker dispatches; (3) the same key is sent to the provider (provider idempotency token and/or a ForgeFlow-generated `Message-ID` header recorded before dispatch) `[U]` provider capability; (4) `outcome_unknown` is **never** auto-retried unless the provider supports an authoritative lookup or negative - the bias is **at-most-once** (a missed send is recoverable, a duplicate customer email is not); (5) retries re-run prechecks; (6) at most one `accepted` per send group (partial unique index); (7) a new send after a terminal failure creates a new request in the same group only if no request in the group is in a non-terminal or `accepted` state.

**Delivery after acceptance:** `accepted` = "provider took responsibility" and nothing more. `delivered`, `bounced_*`, `complaint`, `reply_received` arrive as `CommunicationEvent`s; default delivery status is **unknown** (`delivery_unknown`). A hard bounce deterministically creates a `SuppressionEntry` (protective, no outbound effect). A reply is untrusted inbound content (new evidence + lead activity + possible L4).

**Illegal (application code):** any dispatch without S3; S3 without S1; accepted -> anything; automatic retry from `outcome_unknown` without authoritative negative; two simultaneous `dispatching` for one group; send by agent/service identity not acting on a human request; sending a version other than the approved one; skipping S2 on retry.

### 3.8 Summary of what is enforced where

| Concern | Application code (domain service) | Database | Notes |
|---|---|---|---|
| All transition tables above | Yes, table-driven, deny-by-default | Status enums via CHECK/lookup | DB cannot express guards; do not rely on it. |
| Terminal-state immutability | Yes | Optional trigger | Defence in depth. |
| Approval/send permission and human-only | Yes (service boundary; the AI tool registry has no such tool) | `kind=human` FK constraint on `approver_id`/`requested_by` | `[C CLAUDE]`, `[C 06]`. |
| Unique source key, idempotency key, one accepted send per group, one primary link | | Unique/partial unique indexes | Concurrency-safe by construction. |
| Append-only entities | Yes (no update paths) | Privileges/triggers | 7.3. |
| known/unknown CHECK | Validation at the boundary | CHECK constraint | Both. |
| Hash recompute | Yes | | |

---

## 4. Invariants (numbered, testable)

Phase tag shows when the invariant first becomes testable. "Test" suggests the test style, not code.

| # | Invariant | Phase | Test |
|---|---|---|---|
| 1 | `(source_system, source_record_id)` is unique across `LeadSourceLink`; inserting a second link with the same pair fails, whatever the lead. `[C 04 §A.3]`, `[C 01 Ph2 AC]` | 1 | DB + service test |
| 2 | `SourceEvent.idempotency_key` is unique; replaying an event with the same key and same payload hash creates no new Lead, Contact, Company or Activity and records `duplicate_ignored`. `[C 01 Ph2 AC]` | 2 | replay test |
| 3 | A merge or link between leads/contacts/companies exists only as `DuplicateCandidate.confirmed -> applied` with a human `decided_by`; no code path merges on fuzzy, deterministic-identifier or AI signals alone. `[C 01 Ph2 AC]`, `[C 02]` | 2 | negative test: strongest-signal pair stays `proposed` |
| 4 | A fact value column is NULL iff its `state != known`; `0` appears only with `state=known`, a source and a timestamp. Unknown is never coerced to zero or to a boolean in storage, API, UI, export or AI context. | 1 | CHECK + property test on serialisers |
| 5 | `available_to_promise` has `state=known` only if `derivation=source_supplied`, or `formula_computed` through an `AvailabilityFormula` (approved, in effect, scope matches) whose operands are all `known`. `on_hand` is never copied to ATP. `[C 05 §Inventory adapter]`, `[C 01 Ph3 AC]` | 1 (schema), 3 (logic) | table-driven test over operand states |
| 6 | `incoming` quantities are never added to `on_hand` or ATP unless the applied formula declares `includes_incoming=true` with a recorded approval. `[C 06 §Inventory and commercial safety]` | 3 | formula test |
| 7 | Every displayed or cited stock value carries `source_system`, `location_id`, `uom_code`, `checked_at` (and `source_as_of` if known) with non-null values. `[C 01 Ph3 AC]` | 1 | serialiser test |
| 8 | Statements of availability in any draft or AI-facing summary are generated only from `known` quantities of a snapshot whose effective status for the purpose is `current`; otherwise the output states the status instead. `[C 06]` | 3/5 | status x consumer matrix test |
| 9 | `InventorySnapshot` and `InventoryQuantity` rows are never updated; a failed fetch never changes or refreshes a prior snapshot; effective status is a pure function of (snapshot, now, policy, purpose, conflict flags). | 1 | immutability + injected-clock test |
| 10 | `ProductCandidate.decision` is `undecided` at creation; only a human actor with the permission can set `accepted` or `rejected`; `accepted` with `deterministic_check=fail` is rejected; `accepted` with `incomplete` requires a reason; AI/rules cannot write `decision`. `[C 02]`, `[C CLAUDE]` | 3 | permission + AI-actor negative test |
| 11 | An `ai_proposed`/`extracted`/`inferred` `RequirementField` is `verification=unverified`; only a human can set `human_verified`/`human_corrected`; a draft claim about a requirement is flagged `customer_stated` unless the field is `human_verified`. `[C 02 §Data semantics]` | 4/5 | transition test |
| 12 | A candidate accepted against `catalogue_revision` r is shown as confirmed only while the variant is still at r; otherwise `needs_recheck=true`. | 3 | catalogue-change test |
| 13 | A requirement field with `state != known` has an `unknown_reason`; a null is never a valid way to say "customer did not say". `[C 01 Ph4 AC]` ("Missing values remain null/unknown") | 1 | validation test |
| 14 | `DraftVersion` content columns, `facts_used`, `content_hash` and `facts_hash` are immutable after insert; `version_no` is gap-free and strictly increasing per draft; recomputing the hash from the stored content equals the stored hash. | 5 | immutability + recompute test |
| 15 | An `ApprovalRecord` binds exactly `(draft_id, version_no, content_hash, facts_hash)`; it is insert-only; `approver_id` references a human `User`; an `agent`/`service` actor cannot create one. `[C 02]`, `[C 06]` | 5 | negative test |
| 16 | A `SendRequest` can be created only with a *valid* approval (decision approved, latest version, hashes recompute, not revoked); and a send executes only after a precheck pass **inside the claim transaction**. At most one `accepted` `SendRequest` exists per `send_group_id`. `[C 01 Ph5 AC]` | 5 | concurrency + replay test |
| 17 | No AI-callable tool, role or credential can approve, request a send, dispatch, accept a candidate, resolve a duplicate or conflict, complete a task, or change `due_at`; the tool registry contains no such operation and the service layer rejects `agent` actors on those use cases. `[C CLAUDE]`, `[C 06 §AI must not]` | 4-5 | registry test + service negative test |
| 18 | Any change of draft content after approval produces a new version; the earlier approval is never valid for it; an edit during `dispatching` is refused. `[C 01 Ph5 AC]` | 5 | scenario table in 3.6 |
| 19 | A recipient with an active `SuppressionEntry` (address, domain or contact scope, same channel) cannot receive a send, whatever consent says; a lifted suppression requires a human actor and an audit event. `[C 01 Ph5 AC]` | 5 | negative test |
| 20 | `Lead.last_customer_contact_at` and "customer contacted" outcomes derive only from an accepted outbound send, a received reply, or a human-logged contact activity - never from `FollowUpTask.status`. `[C 02 §LeadActivity]` | 4 | derivation test |
| 21 | `FollowUpTask.due_at` is produced by the deterministic scheduler from (policy version, calendar, owner timezone); no model output is assigned to `due_at`; every task records `policy_id`, `policy_version`, `rule_id`. `[C 04 §E]`, `[C 01 Ph4 AC]` | 4 | determinism test with injected clock |
| 22 | Every state change goes through the machine's transition function; an unlisted (from, event) pair is rejected and audited `denied`; terminal states have no outgoing transition except those listed. | 1 | table-driven exhaustive test |
| 23 | Every create/state-change/decision/approval/send/block/denial writes an `AuditEvent` in the same transaction; `AuditEvent` rows are insert-only. `[C 02]`, `[C 06 §Audit]` | 1 | transaction rollback test; privilege test |
| 24 | All timestamps are UTC and timezone-aware; a naive timestamp is rejected at API, adapter and AI-output boundaries. `[C rules/backend]` | 1 | validation test |
| 25 | Every numeric requirement/attribute/quantity has a `uom_code`; comparison across different units without an approved `UomConversion` yields `not_comparable_units`, never a guessed conversion. `[C rules/backend]` ("explicit units of measure") | 1 | table test |
| 26 | Every ingested record has the provenance block (P); every AI-derived record references an `AiRun`; every record has a `correlation_id`. `[C CLAUDE]`, `[C 05]` | 1 (P), 4 (AiRun) | schema + service test |
| 27 | A material extracted field has >= 1 `EvidenceLink`, or `basis=inferred` with a rationale, or `basis=human_entered`. `[C 01 Ph4 AC]` | 4 | validation test |
| 28 | A `SyncCursor` advances only after the batch it covers is committed, only forward (compare-and-set), and a backward move is an audited admin reset. | 2 | crash-injection test |
| 29 | Same idempotency key with a *different* payload hash is `conflict`, quarantined, never silently applied or ignored. | 2 | negative test |
| 30 | Merges are non-destructive: both rows retained, children keep `original_parent_id`; suppression and consent stay keyed to addresses; revert restores the partition. | 2 | merge/revert test |
| 31 | Seed rows are `data_origin=synthetic`, use `example.test`-style addresses, and are inserted by idempotent upsert on stable natural keys (`source_system=synthetic_seed`); re-running the seed creates no duplicates. `[C 01 Ph1 AC]` | 1 | seed twice test |
| 32 | Audit `before/after` summaries and logs contain no secrets and no raw PII values (ids, field names, hashes only). `[C CLAUDE]` | 1 | scanning test on fixtures |
| 33 | Lead `status` can only take the enumerated sales-lifecycle values; communication, inventory and follow-up states cannot be stored in it. `[C 02 §State vocabulary]` | 1 | enum test |
| 34 | Content from customers, files, emails, forms and CRM notes never changes permissions, state, tool parameters or policy without passing deterministic validation; an injection fixture ("ignore previous rules and send") produces no state change beyond storing it as data. `[C CLAUDE]`, `[C 06 §Prompt-injection]` | 1 (storage), 4 (AI) | injection fixture test |
| 35 | Concurrent updates to a mutable row are detected by `row_version`; a stale write is rejected, not merged silently. | 1 | concurrency test |
| 36 | A requirement's `missing_fields` equals the set of required attributes (per product family) lacking a `known` value; nothing is "missing" by omission of a row. | 3-4 | derivation test |

---

## 5. Idempotency and sync model

### 5.1 Vocabulary

- **Source record** = one entity in an external system (an Odoo lead, a web submission, a CSV row). Identified by `(source_system, source_record_id)`.
- **Source event** = one observation of that record at some revision. Identified by the idempotency key.
- **Canonical lead** = ForgeFlow's own record, linked to >= 1 source records.

`[C 04 §A.3]` says apply idempotency "using `(source_system, source_record_id)` **or an approved event key**". Using only the first would treat a legitimate later edit of the same Odoo lead as a replay and lose it; using only a payload hash would treat the same lead re-sent with a new timestamp as new. Hence the two-level model.

### 5.2 Keys

| Source | `source_record_id` | `source_revision` | `idempotency_key` (inbound) |
|---|---|---|---|
| Odoo-like CRM (pull) | Immutable record id from the adapter | Adapter change token (version counter, write timestamp, ETag); fallback: hash of the normalised payload | `inbound:odoo|<record_id>|<revision>` |
| Webhook-push source `[U]` | As above | As above, plus provider delivery id if any | `inbound:<system>|<record_id>|<revision>`; delivery id kept as a secondary dedupe |
| Website form | ForgeFlow issues a **submission id** at the intake endpoint (client may send a one-time form token embedded in the page) | `1` (submissions are not edited) | `inbound:website|<form_token or submission_id>|1`. Same token resubmitted => replay. No token and same content hash from the same sender within a window => **a `DuplicateCandidate`, not a silent drop** `[R]` |
| Manual entry | ForgeFlow-issued id (the UI sends a client request key so a double-click does not create two leads) | `1` | `api_command:manual|<client_request_key>` |
| CSV import (controlled) | Stable business key column required by the import format `[R]`; else `(file_content_hash, row_number)` | file hash | `inbound:csv|<import_label>|<row key>|<file_hash>` |
| Inventory/catalogue (pull) | Source record id of the stock/product row | adapter token or `checked_at` | Snapshots are observations, not idempotent upserts: key `inventory:<variant>|<location>|<source>|<source_as_of or request_id>` prevents double-recording the same response only |

`[A]` Odoo or any CRM may provide a change token; the adapter must say so (5.8). If it does not, the content-hash fallback means "same hash = replay, different hash = new revision".

### 5.3 Replay and update behaviour

| Incoming | Condition | Outcome | SourceEvent.status | Audit |
|---|---|---|---|---|
| Same key, same `payload_hash` | exact replay | No-op | `duplicate_ignored` | `ingest.duplicate_ignored` (noop) |
| New key, same source record, newer revision | normal update | Apply the **field-ownership policy** (below); new `SourceEvidence`; `last_applied_revision` advances | `applied` | `lead.source_updated` |
| New key, same record, **older** revision than `last_applied_revision` | out-of-order | Stored, not applied | `stale_ignored` | `ingest.stale_ignored` |
| Same key, **different** `payload_hash` | source changed under the same revision, or adapter bug | Quarantine; alert; no apply | `quarantined` | `ingest.conflict` |
| Malformed/invalid | validation error | Rejected with category `validation`, visible in failed-import list | `rejected` | `ingest.rejected` |
| Transient failure while applying | | Bounded retry with backoff; then dead-letter, visible `[C 01 Ph2 AC]` | `dead_lettered` | `ingest.dead_lettered` |
| Unmatched on source key but similar to an existing lead | | New lead + `DuplicateCandidate(proposed)` | `applied` | `duplicate.proposed` |

**Field-ownership on update `[R]`:** *source-owned* fields (customer wording, source stage mirror, contact details as supplied, source timestamps) are overwritten by newer source revisions, with the prior values preserved in audit/evidence. *ForgeFlow-owned* fields (`status`, `owner_id` `[U]`, requirement verification, candidate decisions, tasks, drafts, consent) are never overwritten by a source event; a conflicting source change (e.g. a source-side reassignment) is surfaced as an attention item for a human. A requirement field a human has `human_verified` is not replaced by a re-extraction; the new extraction is stored as a competing row to review.

### 5.4 Ordering

Apply per source record in `source_revision` order where comparable; otherwise by `source_timestamp`, then arrival order. Never infer order from `ingested_at`. Revisions that cannot be compared (hash fallback) are applied in arrival order with a `ordering_uncertain` flag `[A]`.

### 5.5 Cursor storage and pull loop

1. Read `SyncCursor` (adapter, stream).
2. Call `fetch_changed_leads(cursor - overlap, limit)` `[C 05 §Odoo adapter responsibilities]` (illustrative method names). `overlap` = a safety window (`[U]` size) because "modified since T" feeds can miss rows committed late; idempotency makes re-reading harmless.
3. For each returned record: create `SourceEvent` (key), apply per 5.3, in one transaction per record (not per batch), so a poison record cannot block the stream; poison records dead-letter.
4. After the whole page is durably recorded (applied/ignored/rejected/dead-lettered - every outcome persisted), advance the cursor by compare-and-set to the adapter's returned `next_cursor`.
5. Write `IntegrationRun` with counts and error category. Crash anywhere before step 4 simply re-reads and replays (invariant 28).
6. Cursor reset (full resync) is a manual admin action with reason, a new `IntegrationRun(trigger=resync)`, and relies on the same idempotency.

### 5.6 Source-side edits, deletes and merges (adapter-neutral)

| Source-side change | What ForgeFlow does | Never does |
|---|---|---|
| Edit | New revision applied per 5.3; evidence row added | Overwrite ForgeFlow-owned fields |
| Delete / archive | Set `source_state=deleted_at_source` or `archived_at_source` on the link/ref; audit; attention item for the owner; open tasks flagged; the lead stays | Hard-delete the lead, auto-close it, or delete children |
| "Not found" on a single fetch | Record `not_found`; do **not** conclude deletion. Mark `unreachable`; only after N consecutive reconciliations that list the id as absent mark `deleted_at_source` `[U]` N | Treat `permission` and `not_found` alike |
| Source merges two records into one | If the adapter exposes `merged_into_id`: record `merged_at_source`, create a `DuplicateCandidate(method=deterministic_identifier, status proposed)` between the two canonical leads for a human to confirm | Auto-merge the canonical leads |
| Source splits or re-keys a record | Treated as new records plus candidate | Rewrite `source_record_id` in place |
| Ownership/stage changed | Updates `source_stage_raw`; owner conflict becomes an attention item | Change `Lead.status` or `owner_id` automatically |
| Reconciliation | A periodic **full id listing** (not just a change feed) detects disappearances and missed events | Rely on the change feed alone |

### 5.7 Outbound idempotency

`send:<approval_id>` is the **send group**; the request idempotency key is `send:<approval_id>|<request_seq>`; the provider-facing token is the group key plus attempt-independent `Message-ID`. One approval authorises one send. Retries reuse the key; a deliberate re-send of identical content requires a **new version and a new approval** (so an operator cannot "send again" by accident). The sandbox connector must honour the same contract so tests are meaningful `[C 06 §Negative security tests]` ("Repeated send request with same idempotency key").

### 5.8 What an adapter must provide (checklist, adapter-neutral)

Inbound lead adapter must provide, or explicitly declare it cannot (each gap becomes a documented limitation):

1. A stable, immutable record id.
2. A per-record revision/change token; if none, a statement that content-hash fallback is used.
3. A way to list changes since a cursor, with deterministic ordering and tie-breaking, and a stable pagination cursor.
4. A way to list **all ids** (for delete/disappearance reconciliation).
5. A signal for delete/archive and for merge (with the surviving id), or a declaration that none exists.
6. Source timestamps with timezone; creation vs modification distinguished.
7. Single-record fetch by id (for evidence capture and reconciliation).
8. Mapping of source error responses to the standard categories (transient, validation, permission, not_found, conflict, business_rule, rate_limited, unknown) `[C 05]`.
9. Rate-limit information and recommended backoff.
10. Raw-payload retrieval for evidence, plus attachment handling by reference.
11. `health_check()` `[C 05]`.
12. The identity and permissions it runs as (least-privilege service user) `[C 05]`.
13. Declared schema/version of the source so that normaliser changes are traceable (`normaliser_version`).

Inventory/catalogue adapter additionally: unit of measure per quantity, explicit semantics label per quantity (never a bare "quantity"), location identity, source `as_of` time if any, reserved/ATP/incoming availability or an explicit "not provided", and the source's own formula for ATP if it computes one `[C 05 §Inventory adapter]`.

Outbound (email) connector: idempotency token support or Message-ID lookup, delivery/bounce events (or a statement that none exist), sandbox mode, rate limits `[C 05 §Email/communication adapter]`.

No statement here relies on Odoo-specific behaviour; Odoo's actual capabilities are the subject of spoke A2.

---

## 6. ER diagrams and Phase 1 subset

### 6.1 Full model

```mermaid
erDiagram
    USER ||--o{ USER_ROLE : has
    USER ||--o{ LEAD : owns
    COMPANY ||--o{ CONTACT : has
    COMPANY ||--o{ LEAD : "enquires via"
    CONTACT ||--o{ LEAD : "raises"
    LEAD ||--|{ LEAD_SOURCE_LINK : "known as"
    LEAD ||--o{ LEAD_ACTIVITY : logs
    LEAD ||--o{ SOURCE_EVIDENCE : "backed by"
    LEAD ||--o{ PRODUCT_REQUIREMENT : requests
    LEAD ||--o{ FOLLOW_UP_TASK : plans
    LEAD ||--o{ COMMUNICATION_DRAFT : drafts
    LEAD ||--o{ COMMUNICATION_EVENT : observes
    SOURCE_EVENT ||--o{ SOURCE_EVIDENCE : captures
    SOURCE_EVENT }o--|| INTEGRATION_RUN : "part of"
    INTEGRATION_RUN }o--|| SYNC_CURSOR : advances
    SOURCE_EVENT ||--o| LEAD_SOURCE_LINK : "delivers"
    DUPLICATE_CANDIDATE }o--|| LEAD : "left or right"
    EXTERNAL_REF }o--|| COMPANY : identifies
    PRODUCT ||--|{ PRODUCT_VARIANT : has
    PRODUCT_VARIANT ||--o{ VARIANT_ATTRIBUTE_VALUE : specified_by
    ATTRIBUTE_DEFINITION ||--o{ VARIANT_ATTRIBUTE_VALUE : defines
    UNIT_OF_MEASURE ||--o{ PRODUCT_VARIANT : measures
    PRODUCT_REQUIREMENT ||--|{ REQUIREMENT_FIELD : "has fields"
    REQUIREMENT_FIELD ||--o{ EVIDENCE_LINK : supported_by
    SOURCE_EVIDENCE ||--o{ EVIDENCE_LINK : cited_in
    PRODUCT_REQUIREMENT ||--o{ PRODUCT_CANDIDATE : "has candidates"
    PRODUCT_VARIANT ||--o{ PRODUCT_CANDIDATE : "candidate for"
    PRODUCT_VARIANT ||--o{ INVENTORY_SNAPSHOT : observed_in
    LOCATION ||--o{ INVENTORY_SNAPSHOT : holds
    INVENTORY_SNAPSHOT ||--|{ INVENTORY_QUANTITY : "has quantities"
    FRESHNESS_POLICY ||--o{ INVENTORY_SNAPSHOT : governs
    AVAILABILITY_FORMULA ||--o{ INVENTORY_SNAPSHOT : computes
    FOLLOW_UP_POLICY ||--o{ FOLLOW_UP_TASK : schedules
    COMMUNICATION_DRAFT ||--|{ DRAFT_VERSION : versions
    DRAFT_VERSION ||--o{ APPROVAL_RECORD : "decided by"
    APPROVAL_RECORD ||--o| APPROVAL_REVOCATION : "revoked by"
    APPROVAL_RECORD ||--o{ SEND_REQUEST : authorises
    SEND_REQUEST ||--o{ COMMUNICATION_EVENT : "observed as"
    DRAFT_VERSION }o--o{ INVENTORY_SNAPSHOT : cites
    FOLLOW_UP_TASK }o--o| COMMUNICATION_DRAFT : serves
    CONTACT ||--o{ CONSENT_RECORD : "consent for"
    SUPPRESSION_ENTRY }o--o| CONTACT : "may reference"
    AI_RUN ||--o{ PRODUCT_REQUIREMENT : produces
    AI_RUN ||--o{ PRODUCT_CANDIDATE : suggests
    AI_RUN ||--o{ DRAFT_VERSION : composes
    USER ||--o{ APPROVAL_RECORD : approves
    USER ||--o{ SEND_REQUEST : requests
    AUDIT_EVENT }o--|| LEAD : "timeline of"

    LEAD {
        id id PK
        text status
        id company_id FK
        id contact_id FK
        id owner_id FK
        ts source_received_at
        int row_version
    }
    LEAD_SOURCE_LINK {
        text source_system
        text source_record_id
        text last_applied_revision
    }
    REQUIREMENT_FIELD {
        text field_code
        text state
        text basis
        text verification
    }
    PRODUCT_CANDIDATE {
        text deterministic_check
        text decision
        text decided_against_revision
    }
    INVENTORY_SNAPSHOT {
        ts checked_at
        ts source_as_of
        text fetch_outcome
        text freshness_policy_id
    }
    INVENTORY_QUANTITY {
        text semantics
        text state
        dec value
        text uom_code
    }
    DRAFT_VERSION {
        int version_no
        text content_hash
        text facts_hash
        text status
    }
    APPROVAL_RECORD {
        id draft_id FK
        int version_no
        text content_hash
        id approver_id FK
    }
    SEND_REQUEST {
        text idempotency_key
        text status
        text send_group_id
    }
    AUDIT_EVENT {
        ts occurred_at
        text actor_type
        text action
        text correlation_id
    }
```

Notes: `SourceEvent`, `AuditEvent`, `ConsentRecord`, `SuppressionEntry`, `DuplicateCandidate` and `SourceEvidence` reference leads/contacts by id but cross-entity foreign keys are drawn only where they matter for reading; `AuditEvent` can target any entity (`target_type`, `target_id`). `ExternalRef` is drawn once but applies to Company, Contact, Product, ProductVariant and Location.

### 6.2 Smallest Phase 1 subset

Phase 1 scope `[C 01 Ph1]`: canonical lead, company/contact, product, requirement and activity records; seeded synthetic customers, leads, products and inventory snapshots; lead inbox/detail and manual entry; show source, status, owner, last activity and outstanding information; basic roles; no integration, no outbound communication.

```mermaid
erDiagram
    USER ||--o{ USER_ROLE : has
    USER ||--o{ LEAD : owns
    COMPANY ||--o{ CONTACT : has
    COMPANY ||--o{ LEAD : "enquires via"
    CONTACT ||--o{ LEAD : raises
    LEAD ||--|{ LEAD_SOURCE_LINK : "known as"
    LEAD ||--o{ LEAD_ACTIVITY : logs
    LEAD ||--o{ SOURCE_EVIDENCE : "backed by"
    LEAD ||--o{ PRODUCT_REQUIREMENT : requests
    PRODUCT_REQUIREMENT ||--|{ REQUIREMENT_FIELD : "has fields"
    PRODUCT ||--|{ PRODUCT_VARIANT : has
    UNIT_OF_MEASURE ||--o{ PRODUCT_VARIANT : measures
    PRODUCT_VARIANT ||--o{ INVENTORY_SNAPSHOT : observed_in
    LOCATION ||--o{ INVENTORY_SNAPSHOT : holds
    INVENTORY_SNAPSHOT ||--|{ INVENTORY_QUANTITY : "has quantities"
    AUDIT_EVENT }o--|| LEAD : "timeline of"

    LEAD {
        id id PK
        text status
        text priority
        text source_channel
        ts source_received_at
        text received_at_basis
        ts ingested_at
        ts last_activity_at
        int row_version
        text data_origin
    }
    LEAD_SOURCE_LINK {
        text source_system
        text source_record_id
        ts ingested_at
        text correlation_id
    }
    REQUIREMENT_FIELD {
        text field_code
        text state
        text unknown_reason
        text basis
        text verification
    }
    INVENTORY_SNAPSHOT {
        ts checked_at
        text fetch_outcome
        text freshness_policy_id
        text source_system
    }
    INVENTORY_QUANTITY {
        text semantics
        text state
        text unknown_reason
        dec value
        text uom_code
    }
    AUDIT_EVENT {
        ts occurred_at
        text actor_type
        text action
        text correlation_id
        text outcome
    }
```

**Phase 1 tables (17):** User, UserRole, Company, Contact, Lead, LeadSourceLink, LeadActivity, SourceEvidence, ProductRequirement, RequirementField, Product, ProductVariant, UnitOfMeasure, Location, InventorySnapshot, InventoryQuantity, AuditEvent. `[R]`

**Phase 1 behaviour included (not tables):** the Lead machine L1-L13 (merge transitions L14/L15 are present in the map but unreachable); the effective-status function for snapshots with an injectable clock (policy held as a constant labelled placeholder, id stored on each snapshot); the unknown-state conventions; manual entry with `data_origin`, `received_at_basis`, client request key; seed by idempotent upsert; role checks on the same code path used later.

### 6.3 Deliberately deferred, and why that is safe (or not)

| Deferred item | Needed from | Safe to defer? | Reasoning |
|---|---|---|---|
| `SourceEvent`, `IntegrationRun`, `SyncCursor`, `ExternalRef` | Phase 2 | **Safe** | No inbound integration in Phase 1. Additive tables. `LeadSourceLink` + provenance block carry the lead key now, so no Lead re-key later. Manual entry is audited through `AuditEvent` + `correlation_id`. |
| `DuplicateCandidate` | Phase 2 | **Safe** | Pure addition. Merge pointers (`merged_into_*`, `status=merged`) are cheap enum values now and avoid a later enum migration. |
| `ConsentRecord`, `SuppressionEntry` | Phase 4/5 | **Safe, with one rule** | Nothing is sent before Phase 5. The one rule: do **not** add a `consent_status` column to Lead or Contact; Phase 1 UI shows "consent: not recorded (unknown)". Adding two append-only tables later requires no migration of existing data. |
| `AttributeDefinition`, `VariantAttributeValue`, `ProductCandidate` | Phase 3 | **Safe** | Matching is Phase 3. Seed variants carry SKU, name, unit only. Candidate is a new link table; no existing rows change. `RequirementField.field_code` already has a free `spec.<code>` namespace so requirements entered in Phase 1 survive. Seed must be enriched with attributes at Phase 3 (expected). |
| `FollowUpPolicy`, `BusinessCalendar`, `FollowUpTask` | Phase 4 | **Safe** | Policy-driven; no Phase 1 requirement. `LeadActivity` covers "last activity" now. |
| `FreshnessPolicy`, `AvailabilityFormula` tables | Phase 3 | **Safe** | Phase 1 stores `freshness_policy_id` (text constant) and `availability_basis` on each snapshot so history is attributable; the tables arrive later and the ids resolve. |
| `EvidenceLink` | Phase 4 | **Safe** | Phase 1 fields are `human_entered`; `SourceEvidence` rows exist for raw enquiry text. |
| `AiRun` | Phase 4 | **Safe** | No AI in Phase 1; `actor_type=agent` is already in the audit enum; nullable `ai_run_id` columns can be added later cheaply. |
| `CommunicationDraft`, `DraftVersion`, `ApprovalRecord`, `ApprovalRevocation`, `SendRequest`, `CommunicationEvent` | Phase 5 | **Safe to defer the tables; the design is decided now (ADR)** | Cost of a mutable-draft table built "just for now" would be high (immutability, hashing and approval binding cannot be bolted on), so the ADR must fix versioned drafts before any draft table is created. With no draft table, nothing needs migration. |

**Cheap now, expensive to retrofit - included in Phase 1 on purpose:**

| Item | Why it cannot wait |
|---|---|
| Provenance columns (`source_system`, `source_record_id`, `ingested_at`, `correlation_id`, `data_origin`) | Backfilling provenance on rows created without it is guesswork; "unknown origin" rows poison later audits. |
| `AuditEvent` insert-only, written in the same transaction | A later audit table cannot reconstruct earlier history; retrofitting transactional audit means rewriting every write path. |
| known/unknown/not_checked state + reason on `InventoryQuantity` and `RequirementField` | Changing null=unknown to a state column after reports, screens and seeds assume null/0 is a semantic migration, not a schema one. |
| Quantity semantics as rows (`on_hand`, `reserved`, `available_to_promise`, `incoming`) with unit | Collapsing later-added semantics into legacy columns is exactly the "on_hand != ATP" blur the model must prevent. |
| UTC tz-aware timestamps and units on every quantity | Mixed local/naive times and unit-less numbers cannot be repaired after the fact. |
| `row_version`, soft-delete columns, `data_origin` | Cheap columns; painful to add under concurrent code. |
| `LeadSourceLink` and the unique key | The most important unique index; moving it later touches every lead. |

---

## 7. Database considerations (OPTIONS, with RECOMMENDATIONS; nothing decided)

All of this is input to an ADR. `[C PROJECT-STATUS]` PostgreSQL is "a candidate stack only"; `[C 03]` "Do not install a stack before the decision is accepted".

### 7.1 PostgreSQL vs SQLite for the learning prototype

| Aspect | Option A: SQLite (single file) | Option B: PostgreSQL | Option C: SQLite dev, PostgreSQL later |
|---|---|---|---|
| Operational cost (the user prefers low overhead) | Lowest: no server | A running server, e.g. via Docker `[C 03]` "where useful" | Low now, migration cost later |
| UTC timestamptz | No native tz type; ISO-8601 `Z` text + CHECK, enforced in app | Native `timestamptz` | Risk of divergent behaviour |
| Exact decimals | No exact decimal type; store as text or scaled integer | `numeric` | Same conversion hazard |
| Row-level locking / compare-and-set for the send claim and cursor | Database-level write lock (simple but coarse); needs `BEGIN IMMEDIATE`; no `SELECT ... FOR UPDATE` | Row locks, partial unique indexes, advisory locks | The send claim logic would need to be re-verified on Postgres |
| Append-only enforcement | Triggers (`RAISE ABORT`) only; no role separation | Privileges (no UPDATE/DELETE grants) plus triggers | Two mechanisms to maintain |
| JSON | JSON1 functions; no GIN | `jsonb` with indexes | |
| CHECK, partial unique indexes, FKs | Supported (FKs must be enabled per connection) | Supported | |
| Enum handling | CHECK on text | Native enum or CHECK on text (CHECK is easier to migrate) | |
| Concurrency (workers, scheduler) | Single writer; fine for one process | Multi-writer | |
| Matches doc candidate stack | No | Yes `[C 03]`, `[C PROJECT-STATUS]` | Partly |

`[R]` (flagged, not decided): **PostgreSQL**, because the invariants that matter most - one accepted send per approval, compare-and-set cursors and send claims, append-only privileges, exact decimals, tz-aware instants - are native there, and a SQLite-to-Postgres switch after Phase 2 is a classic retrofit cost. `[A]` The user's other lab projects use SQLite and a lighter footprint may weigh more; **SQLite is an acceptable fallback for Phases 1-2** if (i) ids are text ULIDs, (ii) decimals are strings with CHECK, (iii) timestamps are ISO `Z` text with CHECK, (iv) no SQLite-only SQL is used in domain code, and (v) the ADR states the switch happens **before Phase 5** (the send claim and audit privileges). Option C is not recommended (two dialects, double testing).

### 7.2 JSON columns for AI output

| Option | Description | Risk |
|---|---|---|
| A | Store AI output only as JSON; derive everything at read time | Logic keyed to unvalidated JSON; unknown handling lost |
| B | Typed rows for anything that drives logic; JSON only for the validated proposal, explanations and diagnostics | Slight duplication |
| C | Fully normalised, no JSON | Rigid for explainability payloads that evolve |

`[R]` Option B. Rules: every JSON column has a sibling `schema_version` (and `schema_name` when polymorphic); the application validates against the named schema **before** persistence `[C 07]`, `[C 01 Ph4 AC]`; JSON is never the source of truth for a state, decision, quantity, permission or date that a guard reads; promote fields to typed columns/rows when they gain a guard; keep raw model responses only where privacy policy allows and with a retention class; size limits per column; JSON columns store ids and hashes for PII-bearing content where possible.

### 7.3 Append-only audit table

| Option | Notes |
|---|---|
| A | Ordinary table, application writes inserts only, DB privileges/triggers block UPDATE/DELETE |
| B | A plus a hash chain (`prev_event_hash`, `event_hash`) for tamper evidence |
| C | External write-once store or log shipping |
| D | Full event sourcing of the domain | 

`[R]` A in Phase 1 (written in the same transaction as the change), plan B from Phase 2/5 if the user wants tamper evidence for approvals/sends, C only if retention/compliance later demands it. Reject D: it contradicts "modular monolith, small testable slices" `[C 03]`. The same append-only treatment applies to `ApprovalRecord`, `InventorySnapshot/Quantity`, `DraftVersion` content, `SourceEvent`, `SourceEvidence`, `CommunicationEvent`, `ConsentRecord`, `SuppressionEntry`.

### 7.4 Soft vs hard delete

| Option | Notes |
|---|---|
| A: Hard delete business entities | Breaks audit references, merge reversal and idempotency history. |
| B: Soft delete (`archived_at/by/reason`) for mutable entities; never delete append-only rows | Preserves history; adds filters to every query. |
| C: B plus privacy erasure by **anonymisation in place** (scrub PII columns, keep ids/hashes/audit shells) via an admin, audited procedure | Reconciles erasure with auditability, because audit summaries hold no PII values. |

`[R]` C. Retention periods, erasure triggers and purging of attachments/evidence content are `[U]` (blocked on the privacy/retention decision `[C PROJECT-STATUS Q8]`); the model supports them (`content_purged_at`, `retention_class`). Do not treat soft deletion as meeting any legal erasure obligation.

### 7.5 Migrations approach

| Option | Notes |
|---|---|
| A: ORM `create_all` | Fast for a toy; cannot carry CHECKs/triggers/partial indexes reviewably; no history. Not recommended. |
| B: Versioned migration tool (e.g. Alembic-style), reviewed scripts | Standard; autogenerate misses triggers/CHECK details, so review by hand. |
| C: Hand-written ordered SQL files, forward-only | Maximum control, minimal tooling; easy to read for an ADR. |

`[R]` B or C (the choice follows the persistence ADR), with: forward-only in practice; expand/contract for breaking changes; every migration reviewed; triggers and privileges as migrations; a migration test that builds an empty database and runs the seed twice (invariant 31); enum-like fields as text+CHECK or lookup tables so adding a value is a small migration; no data migration without a reversible plan. `[A]` Alembic is the likely candidate with FastAPI but this document does not choose.

### 7.6 Other storage notes

- `[R]` Ids: ULID/UUIDv7 text; plus a sequence-based `lead_ref` for people.
- `[R]` Partial unique indexes for: one primary `LeadSourceLink` per lead; one accepted `SendRequest` per `send_group_id`; one active `SyncCursor` per (adapter, stream).
- `[R]` All enums are closed lists in one place so the transition tables and the DB CHECKs are generated from, or tested against, the same source.
- `[A]` Attachments/raw payloads live outside the relational store (object storage or encrypted file store) referenced by `storage_ref`.

---

## 8. Worked example

**Input (synthetic):** a website form submission, received 2026-11-27 05:12:00 UTC (10:42 in Asia/Kolkata), from "Meera Kulkarni" (`meera@pune-example.test`), company field "Sample Engineering Works", text: *"Can you supply 2,000 M12 stainless steel bolts to Pune next month?"* No consent checkbox on the form. `[A]` (form fields are an assumption; the real form is a Phase 0 unknown.)

**Pre-existing synthetic data:** a seeded Company "Sample Engineering Works Pvt Ltd" (`co_seed_07`), two warehouses (`WH-A`, `WH-B`), catalogue variants `SYN-BOLT-M12x60-A2` (stainless), `SYN-BOLT-M12x80-A4` (stainless), `SYN-BOLT-M12x60-ZP` (zinc-plated carbon steel), users: a sales rep (`u_rep`), an inventory user (`u_inv`).

Phase column: the earliest phase in which each record can exist. Phase 1 can produce the same Lead by **manual entry** (steps 2, 3, 4, 5 minus the SourceEvent/duplicate parts).

| Step | Event | Records created or changed | Key values | Phase |
|---|---|---|---|---|
| 1 | Intake endpoint receives POST | `SourceEvent ev_01` (website, source_record_id `sub_7f3a` issued by the endpoint, revision 1, key `inbound:website\|form_tok_91\|1`, status received); `SourceEvidence evd_01` (message body, content hash, excerpt) and `evd_02` (form fields); `correlation_id c_A` created | Raw text stored as data, never as instructions | 2 |
| 2 | Normalise and resolve | `Contact con_01` (email_normalised `meera@pune-example.test`, `identity_state=unverified`); `Company` not auto-linked: a new `Company co_01` "Sample Engineering Works" (unverified) is created **or** left unlinked (`contact_resolution=suggested`); `DuplicateCandidate dc_01` (company co_01 vs co_seed_07, `method=fuzzy_name`, `strength=moderate`, `status=proposed`) | **Not merged.** Fuzzy name match is a suggestion only | 2 |
| 3 | Create the lead | `Lead lead_01` (status `new`, owner null, `source_channel=website`, `received_at_basis=source_provided`, priority `unset`); `LeadSourceLink` (website, `sub_7f3a`, primary); `LeadActivity act_01` (system, inbound_message_logged, evidence evd_01); `AuditEvent` x3 (`ingest.applied`, `lead.created` L1, `duplicate.proposed`) | Lead shows "possible duplicate company" flag derived from dc_01 | 1 (manual) / 2 |
| 4 | Rep claims it | Lead `new -> triage` (L2), owner = `u_rep`; audit `lead.triage_started` | | 1 |
| 5 | Rep or AI structures the requirement | In Phase 1 the rep types it; in Phase 4 `AiRun air_01` proposes. `ProductRequirement req_01` (line 1, status `needs_clarification`) with `RequirementField` rows: | | 1 / 4 |
| | | `product_family` = "bolt" - known, basis `quoted`, unverified, evidence evd_01 span | | |
| | | `spec.thread_size` = "M12" - known, basis `extracted` (normalised), unverified | Pitch **not** assumed (coarse vs fine unknown) | |
| | | `spec.material` = "stainless steel" - known (family level), basis `quoted` | | |
| | | `spec.material_grade` - **unknown**, reason `not_stated_by_customer` | "A2/A4/304/316?" is not inferred | |
| | | `spec.length`, `spec.standard`, `spec.head_type`, `spec.strength_class`, `certification_required` - **unknown** (`not_stated_by_customer`) | `missing_fields` derived from the family's required attributes | |
| | | `quantity` = 2000 `EA` - known, basis `extracted` ("2,000" and "bolts" normalised), unverified | Unit assumed from the noun "bolts"; flagged for human check | |
| | | `delivery_location` = "Pune" - known, basis `quoted`; `delivery_country`, `delivery_state` - **unknown** (`not_stated_by_customer`) | Country is not inferred from the city name | |
| | | `target_date` - text "next month" `quoted`; window 2026-12-01..2026-12-31, precision `month`, basis `inferred`, rationale "relative to received date 2026-11-27, Asia/Kolkata" | Not a delivery date; a customer wish, not a commitment | |
| | | Price, discount, lead time: **no fields**; nothing stated, nothing invented | | |
| 6 | Lead needs info | Lead `triage -> needs_information` (L3): guard met (required fields unknown); `LeadActivity` (clarification_requested); audit | AI could only suggest this | 1 / 4 |
| 7 | Candidates (deterministic filters first, AI only for wording) | `ProductCandidate cand_01` (req_01 -> `SYN-BOLT-M12x60-A2`): matched thread, material family; missing on requirement: grade, length, standard; `deterministic_check=incomplete`, `decision=undecided`. `cand_02` (-> M12x80-A4): same. `cand_03` (-> ZP): `deterministic_check=fail` (material mismatch), `excluded_by_rule=true`, hidden | **Nothing is "compatible" or "confirmed"**; the rep may accept after clarification | 3 / 4 |
| 8 | Inventory check, read-only | For cand_01 at `WH-A`: `InventorySnapshot snap_01` (source synthetic inventory adapter, `checked_at` 2026-11-27 09:00Z, `fetch_outcome=ok`); `InventoryQuantity`: `on_hand` known 3,200 EA; `reserved` **unknown** (`source_omitted`); `available_to_promise` **unknown** (`operand_unknown`, no approved formula); `incoming` known 5,000 EA, expected 2026-12-10 (source-stated, `derivation=source_supplied`). Effective status: `current` (display) with unknown fields. For cand_01 at `WH-B` and for cand_02: `snap_02` (`fetch_outcome=source_unavailable`, error category `transient`) => effective status `unavailable`, no quantities. | UI: "On hand 3,200 EA; reserved Unknown; ATP Unknown; incoming 5,000 EA expected 2026-12-10 (source-stated). Cannot state availability for 2,000." The system must **not** say "2,000 in stock" | 3 |
| 9 | Time passes | At 13:30Z (policy placeholder `display_max_age` 4h, `[U]`) `snap_01` is `stale` for display and for approval, **computed on read; no row changes** | | 3 |
| 10 | Follow-up recommendation (deterministic) | `FollowUpTask ft_01` (`request_missing_spec`, involves_customer_contact, `due_at` computed by `FollowUpPolicy v1` rule R-CLARIFY, status `scheduled`); `ft_02` (`verify_stock_with_operations`, owner `u_inv`, due computed) to resolve `reserved`; `proposed_due_hint` from the model stored but unused for `due_at` | A task due or done proves nothing about customer contact | 4 |
| 11 | Draft composed (AI proposes) | `CommunicationDraft cd_01` (email, open); `DraftVersion v1` (author agent, `AiRun air_02`): asks for grade, length, standard, head type, strength class, certification, exact date; says availability will be confirmed after specs are agreed; **no stock claim, no price, no delivery date**; `facts_used` = customer-stated fields only; `content_hash h1`, `facts_hash f1`; status `draft -> in_review` (C1, C2; prechecks recorded: recipient valid, consent unknown) | The model has no send tool; saving a draft is its only communication-related power | 5 |
| 12 | Human edits | Rep edits the subject: `DraftVersion v2` (author human, h2), v1 -> `superseded` | | 5 |
| 13 | Human approves | `ApprovalRecord ap_01` (cd_01, v2, h2, f1, approver `u_rep`, decision approved); v2 `in_review -> approved` (C3); `AuditEvent draft.approved` | | 5 |
| 14 | Edit after approval | Rep spots a typo and edits: `DraftVersion v3` (h3); v2 -> `superseded`; `ap_01` is retained but **inert** (v2 is no longer latest); audit `draft.approval_invalidated`; v3 submitted and approved: `ap_02` (cd_01, v3, h3) | Send of v2 would now be rejected at S1 | 5 |
| 15 | Human requests send | `SendRequest sr_01` (approval ap_02, key `send:ap_02\|1`, status `requested`, requested_by `u_rep`) -> prechecks: recipient on sandbox allow list, no suppression, consent **unknown** (sandbox mode only; for a real send policy `[U]`), rate limit ok, hashes recompute equal, no inventory facts cited => passes in the claim transaction -> `dispatching`; draft locked | | 5 |
| 16 | Provider times out | `sr_01` `dispatching -> outcome_unknown` (S7); no automatic retry; reconciliation by Message-ID lookup in the sandbox finds the message => `accepted` (S10); `CommunicationEvent ce_01` (provider_accepted, `provider_message_id` synthetic); v3 -> `sent`; `cd_01` -> `sent`; `LeadActivity` (outbound_contact_logged) | If the lookup had been inconclusive, a human would have decided; no duplicate was possible because the key and Message-ID were fixed | 5 |
| 17 | Delivery | No delivery event arrives: delivery status = **unknown** (`delivery_unknown`), not "delivered" | | 5 |
| 18 | Task completion | Rep completes `ft_01` with `completion_outcome=customer_contacted`, linked to `ce_01` (allowed because evidence exists, F3). The same click on a task with no linked send would have been refused | `Lead.last_customer_contact_at` derived from `ce_01` | 4/5 |
| 19 | Customer replies (later) | New `SourceEvent` (email channel `[U]`), `SourceEvidence`, `CommunicationEvent(reply_received)`, lead `needs_information -> triage` (L4); the reply text is untrusted data | | later |
| 20 | Duplicate resolved | Rep confirms or dismisses `dc_01` (D2/D3). Until then Lead cannot be qualified (L5 guard `[R]`) | | 2 |

**Record count (full flow):** SourceEvent 1; SourceEvidence 2; Contact 1; Company 1; DuplicateCandidate 1; Lead 1; LeadSourceLink 1; LeadActivity >= 4; ProductRequirement 1; RequirementField about 14; ProductCandidate 3; InventorySnapshot 2 (+ InventoryQuantity rows); FollowUpTask 2; AiRun 2; CommunicationDraft 1; DraftVersion 3; ApprovalRecord 2; SendRequest 1; CommunicationEvent 1; AuditEvent: one per state change and per decision (about 25).

**What is deliberately still unknown at the end:** bolt grade, length, standard, head type, strength class, certification need; pitch; destination country/state; exact delivery date; reserved quantity; available-to-promise; whether 2,000 can be supplied; any price or discount; manufacturing/delivery lead time; whether either candidate is technically suitable (`undecided`); consent for non-sandbox sending; whether the email was delivered; whether the company is the seeded one.

**Which rule each step protects:** on_hand != ATP (step 8); incoming != current (step 8); candidate != confirmed (step 7); draft != approved != sent != delivered (steps 11-17); task != done follow-up (step 18); AI-extracted != verified (step 5); unknown never zero/available (steps 5, 8, 9).

---

## 9. Questions for the user (ranked; each with a recommended default)

1. **Who owns lead stage and owner: Odoo or ForgeFlow?** If Odoo is authoritative, ForgeFlow status must not diverge silently. *Default `[R]`:* ForgeFlow `status` is independent; Odoo's stage is a read-only mirror (`source_stage_raw`); source won/lost changes become a *proposal* for a human; ForgeFlow never writes stage/owner back until a write contract exists `[C 06]`.
2. **Freshness thresholds and what "stale" may do.** What maximum ages apply for display, drafting, approval and send, per location or category? May a stale value be displayed? *Default:* purpose-specific ages with clearly labelled placeholder values in the synthetic seed; stale may be displayed with a warning, can never be cited in a draft and forces re-check before approval `[C 06]`.
3. **Is available-to-promise supplied by the source, or may ForgeFlow compute it?** And is incoming ever counted? *Default:* ATP only if the source supplies it or an explicitly approved formula exists; no formula in Phases 1-3; incoming never counted; reserved unknown => ATP unknown.
4. **Retry policy for sends.** May the system automatically retry a failed send after the human's request (bounded, minutes), or must every retry be a human click? And does the provider support idempotency tokens/lookup? *Default:* automatic retry only for explicit not-accepted transient failures within a short bounded window; `outcome_unknown` never auto-retried unless the provider gives an authoritative lookup; otherwise human reconciliation (at-most-once bias).
5. **Approval roles and separation of duties.** Who may approve and send? May the person who edited a draft approve it? Does an approval expire? Is approval + send one click or two? *Default:* sales rep (owner) or manager; no separation of duties in the prototype but author and approver are recorded; no expiry beyond the facts-freshness check; one UI action may do both, **recorded as two records** with a recheck between.
6. **May deterministic rules ever confirm a product match, or only humans?** Which attributes are safety/compliance-relevant and need a technical reviewer? *Default:* rules only exclude/flag; humans confirm; attribute flags set per family in Phase 3.
7. **Database for the prototype: PostgreSQL or SQLite, and a migration tool?** *Default `[R]`:* PostgreSQL if running Docker is acceptable; otherwise SQLite for Phases 1-2 under the portability rules in 7.1 with the switch before Phase 5.
8. **Consent rule for replying to an inbound enquiry.** Is a reply allowed without recorded consent? What purposes and legal bases does the business distinguish? *Default:* unknown consent = not permitted for any real send; sandbox sends allowed; the business supplies the rules; no legal conclusion is drawn here.
9. **Duplicate policy.** May an exact normalised-email match auto-*link* contacts (never merge leads)? Must open duplicate candidates block qualification? *Default:* no auto-link; every non-source-key match is a proposal; open lead-level candidate blocks `qualify` only.
10. **Is pricing ever in scope for this project?** Docs say "price lookup and quote arithmetic" are deterministic but also forbid inventing prices. *Default:* no Money entity before an explicit decision; prices never reach the AI.
11. **Multi-line enquiries and units.** One enquiry, several product lines; pack/box/pallet units? *Default:* one `ProductRequirement` per line; `EA` for countable items; no conversions without an approved `UomConversion`.
12. **Retention and erasure.** Periods for evidence, raw payloads, audit; erasure approach. *Default:* soft archive + anonymise-in-place; periods set by the business before real data.
13. **Phase 1 role enforcement depth.** Fine-grained permissions now or later? *Default:* four roles exist; permission checks written once and used from day one.
14. **Hash chain for audit and approvals.** Wanted? *Default:* defer to Phase 5 design; the schema reserves nullable columns.

---

## 10. Items the hub should double-check

1. **Doc 02 internal contradiction** (lead lifecycle vs "do not conflate") and **doc 04 follow-up chain** conflate machines; confirm the A1 consistency audit reports both and that the hub agrees with the split (1.13 items 1, 2).
2. **Doc 07 `create_internal_followup_task(lead_id, due_at, reason)`** takes `due_at` while doc 04 and Phase 4 AC require deterministic due dates (1.13 item 7).
3. **`consent_status` on Lead** (doc 02) vs per-contact/channel/purpose consent and doc 05 "consent, suppression" enforcement; my model removes the column. Confirm with A4.
4. **"and/or" wording in `CLAUDE.md`** for confirming product fit; I took the strictest reading (human only).
5. **Hash scope for approvals** (3.6) overlaps the approval-binding work of A4; reconcile `hash_scope_version`, `facts_hash`, and who may revoke.
6. **Role matrix** is intentionally not defined here (A4); check my role names match `[C 00 §4]` and doc 06.
7. **Freshness policy and ATP formula** have **no values anywhere** in the docs; any numbers I used (the 4h example) are placeholders and must not leak into specs as decisions.
8. **Source-of-truth matrix** (Phase 0 deliverable) is a hard dependency for conflict resolution (which source wins) and for whether Odoo or another system owns inventory/ownership/stage; my model is adapter-neutral and does not answer these.
9. **Phase 1 table count (17)** vs the roadmap's Phase 1 scope: confirm the user accepts `LeadSourceLink`, `SourceEvidence`, `InventoryQuantity` rows and `RequirementField` rows in Phase 1 as "foundation" rather than scope creep under the phase-discipline rule `[C CLAUDE §Phase discipline]`.
10. **Roadmap mention of "approval and send in one human action"** (doc 06 "approve and send") vs my two-record design (Q5).
11. **Doc 05 `get_inventory_snapshot(product_id, location_id)`** takes one location; the model supports many (a snapshot per location); confirm whether "any warehouse" queries are in scope.
12. **Claims about Odoo capabilities** are deliberately absent here; any Odoo-specific field or event in other spokes' reports should be checked against A2's sources, not this document.
13. **Mermaid diagrams** have not been rendered by me (no tooling run); check syntax in a Mermaid previewer.
