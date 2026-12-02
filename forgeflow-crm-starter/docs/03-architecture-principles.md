# 03 — Architecture Principles

## Recommended starting shape

Start with a **modular monolith**. A small manufacturing business is unlikely to benefit from microservices at the beginning. Keep internal modules and integration boundaries clear so that components can be separated later if scale or operational needs justify it.

Candidate reference stack for Phase 0 evaluation (not a binding decision):
- Web UI: React + TypeScript.
- Backend API: Python + FastAPI.
- Primary application database: PostgreSQL.
- Background scheduling/worker: choose a lightweight queue after comparing operational complexity.
- Local development: Docker Compose where useful.
- AI provider/runtime: isolate behind an application service interface; do not spread provider-specific calls through domain logic.

The final stack must be recorded in an ADR after Phase 0 discovery. Do not install a stack before the decision is accepted.

## Logical modules

1. **Lead Management** — canonical leads, companies, contacts, ownership and lifecycle.
2. **Intake** — source adapters, normalisation, idempotency and duplicate candidates.
3. **Product Catalogue** — SKU, variant and technical attributes.
4. **Inventory** — read-only snapshots, freshness, availability semantics and discrepancy handling.
5. **Requirement Understanding** — AI extraction, ambiguity and missing-field detection.
6. **Sales Guidance** — qualification signals, next-action recommendations and follow-up policy.
7. **Communications** — draft generation, review, approval and human-triggered sending.
8. **Integrations** — Odoo, website, email and future channel adapters.
9. **Audit & Observability** — events, traces, integration health, evaluations and operational metrics.

## Layering

- **Presentation:** web UI and API request/response models.
- **Application:** use cases and workflow orchestration.
- **Domain:** business entities, invariants and deterministic rules.
- **Infrastructure:** database, Odoo/API adapters, email provider, AI provider, queue and file storage.

Domain logic must not depend directly on Odoo SDKs, email-provider SDKs or model-provider response shapes.

## Deterministic code versus AI

Use deterministic code for:
- Inventory calculations and stock semantics.
- Identity matching thresholds and duplicate decisions.
- Permissions, consent, suppression and approval enforcement.
- Follow-up dates, SLA calculation and state transitions.
- Idempotency, retry policy and send execution.
- Price lookup and quote arithmetic.

Use AI for:
- Extracting a customer's language into structured requirements.
- Classifying enquiry intent and suggesting priority.
- Summarising conversation history while preserving facts.
- Suggesting product candidates with evidence and uncertainty.
- Recommending a next action with rationale.
- Drafting human-reviewable communication.

AI output is a proposal. Validate it before persistence or action.

## Integration pattern

Use ports/adapters (or an equivalent boundary):
- `LeadSourcePort` for inbound lead sources.
- `CustomerLookupPort` for customer/contact lookup.
- `ProductCataloguePort` for products and variants.
- `InventoryReadPort` for stock snapshots.
- `CommunicationDraftPort` for draft storage.
- `HumanApprovedSendPort` for human-triggered sending only.

Each adapter translates provider-specific models into canonical application contracts.

## Agentic architecture — add only when justified

Begin with a deterministic application workflow plus narrowly scoped AI calls. Do not create four autonomous agents just because the project is a learning case study.

A possible later coordinator design:
- Coordinator: selects required work, tracks state, handles errors and synthesises results.
- Requirement Analyst: extracts requirements and identifies ambiguity.
- Product Researcher: proposes catalogue matches with evidence.
- Sales Assistant: recommends a next action and prepares a draft.

Inventory truth, stock arithmetic, policy gates and sending remain deterministic services, not autonomous model decisions.

Use parallel agents only for independent investigations. Keep direct coordinator visibility over task status, outputs and errors. Avoid nested agent hierarchies unless measured complexity requires them.

## Reliability patterns

- Every source event has an idempotency key/correlation ID.
- Every external call has timeout, bounded retry policy and structured error classification.
- Preserve partial results and source metadata.
- Do not retry permanent validation, permission or business-policy errors blindly.
- Persist long-running workflow state and a resumable status manifest.
- Keep model requests bounded; use concise summaries and relevant evidence references.
