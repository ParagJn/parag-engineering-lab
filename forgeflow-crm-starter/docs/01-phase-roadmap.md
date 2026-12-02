# 01 — Phased Delivery Roadmap

## Delivery rule

Deliver one phase at a time. Each phase has a goal, explicit scope, acceptance criteria and a human gate. Do not begin the next phase because the current phase is "mostly done". Record accepted scope and evidence in `docs/PROJECT-STATUS.md`.

## Phase 0 — Discovery, process mapping and architecture decisions

**Goal:** Remove critical unknowns before implementation.

**Activities**
- Map the current lead-to-order process and who owns each step.
- Identify Odoo version, edition, hosting model, enabled CRM/inventory/sales modules and external API entitlement.
- Identify the actual source of truth for contacts, products, price lists, stock, reservations and delivery lead times.
- Identify website form ownership and direct channels required for the first release.
- Gather redacted example leads, product requirements, catalogue rows, inventory records and current follow-up templates.
- Define lead statuses, duplicate rules, follow-up SLAs, consent rules and approval roles.
- Agree the first user roles, data retention requirements and deployment constraints.
- Compare candidate technical stacks and create ADRs. Do not implement yet.

**Deliverables**
- Current-state and target-state workflow.
- Prioritised functional requirements and non-functional requirements.
- Confirmed source-of-truth matrix.
- Initial domain model and data dictionary.
- Integration feasibility notes, including Odoo API/version/plan checks.
- Architecture decision records for stack, persistence, background jobs and integration approach.
- Phase 1 backlog with testable acceptance criteria.

**Exit gate**
- Business owner confirms the workflow and roles.
- Odoo and inventory source assumptions are confirmed or explicitly marked as blockers.
- Human approval boundary is agreed.
- Architecture and Phase 1 scope are accepted.

## Phase 1 — Foundation and synthetic-data demonstration

**Goal:** Prove the basic product experience without connecting real external systems.

**Scope**
- Create the application skeleton and local development environment.
- Implement canonical lead, company/contact, product, requirement and activity records.
- Seed synthetic customers, leads, products and inventory snapshots.
- Build a lead inbox/detail view and a manual lead-entry form.
- Show source, status, owner, last activity and outstanding information.
- Add basic authentication/roles only to the extent agreed in Phase 0.

**Acceptance criteria**
- A user can create, view, search and update a synthetic lead.
- Lead source and external source reference fields are retained.
- Validation rejects malformed or incomplete required fields.
- Seed data is repeatable and contains no real customer information.
- Core unit and API tests pass.
- No external integration or outbound communication occurs.

## Phase 2 — Unified lead intake and CRM integration

**Goal:** Bring enquiries from agreed sources into one canonical lead pipeline.

**Scope**
- Implement adapter interfaces for Odoo CRM, website forms and manual/direct entry.
- Start with read-only Odoo synchronisation if that is the approved integration boundary.
- Implement a secure website intake endpoint or form adapter.
- Add controlled CSV/import or salesperson-entered intake for direct enquiries.
- Normalize records, preserve source IDs and implement idempotency.
- Add duplicate candidate detection and human-confirmed linking/merge.
- Implement retry/backoff, dead-letter or failed-import visibility, and integration health status.

**Acceptance criteria**
- Equivalent test leads from each enabled channel map to the same canonical schema.
- Replaying an event does not create duplicate leads.
- Source ID, source system and received time are preserved.
- Ambiguous duplicate candidates are flagged, not auto-merged.
- Transient and permanent failures are distinguishable and observable.
- Odoo access is through an approved supported external interface, not direct database access.

## Phase 3 — Product catalogue and inventory intelligence

**Goal:** Give sales users trustworthy product-match and availability context.

**Scope**
- Connect to the authoritative product catalogue and inventory source through adapters.
- Map SKU, variant, unit of measure, specification attributes and warehouse/location.
- Retrieve on-hand, reserved/allocated, available-to-promise (if authoritative), inbound and lead-time fields where available.
- Clearly distinguish known, unavailable, stale and conflicting data.
- Suggest candidate products based on requirements; explain matching and missing attributes.
- Keep inventory integration read-only. Do not reserve stock or confirm delivery dates.

**Acceptance criteria**
- Every displayed stock value has source, location and checked timestamp.
- Available quantity is calculated only from agreed authoritative fields and formulas.
- Missing reservation or inbound data is not silently treated as zero.
- Candidate matches show supporting attributes and unresolved constraints.
- Human can mark a candidate as accepted/rejected.
- Stale or conflicting stock data is visibly flagged.

## Phase 4 — AI lead understanding and follow-up recommendations

**Goal:** Turn raw enquiries into structured requirements and useful next actions.

**Scope**
- Extract product, variant, specification, quantity, unit, target date, delivery region and constraints.
- Return missing information and ambiguity explicitly.
- Classify enquiry intent and urgency using explainable criteria.
- Recommend a next action: clarify, check stock, request technical review, prepare response, schedule follow-up or route to salesperson.
- Apply follow-up rules using deterministic code and configurable SLAs.
- Generate internal follow-up tasks; do not send customer communication.
- Evaluate extraction and recommendation quality against a labelled synthetic/golden dataset.

**Acceptance criteria**
- AI results conform to typed schemas and are validated before persistence.
- Missing values remain null/unknown; the model does not fill gaps with guesses.
- Each extracted requirement is traceable to the source message/document or marked as inferred.
- Recommendation includes rationale and evidence.
- Follow-up scheduling is deterministic and respects consent, suppression and business rules.
- Evaluation reports precision/recall or field-level accuracy for key extraction tasks.

## Phase 5 — Human-reviewed communication drafts and controlled sending

**Goal:** Create useful customer communication while preserving human control.

**Scope**
- Generate email drafts and internal call/contact notes from verified lead, product and inventory facts.
- Display recipient, subject, body, facts used, inventory snapshot time, unresolved questions and proposed next action.
- Allow human edit, approve, reject, regenerate and assign.
- On explicit approval, execute sending through an application-controlled connector.
- Require revalidation of recipient, consent/suppression, draft version and approval immediately before sending.
- Record approver, timestamp, exact approved content, connector result and message ID.
- Use a sandbox/test mailbox until production mail integration is separately approved.

**Acceptance criteria**
- AI cannot invoke an outbound-send tool directly.
- A communication cannot be sent without a valid human approval record for the exact draft version.
- Any edit after approval invalidates the previous approval.
- Stale inventory facts trigger a warning or re-check before approval.
- Suppressed, unsubscribed or invalid recipients are blocked.
- Send failures are visible and safely retryable without duplicate sends.
- Audit log records the complete approval and send chain.

## Phase 6 — Reliability, advanced orchestration and operational readiness

**Goal:** Demonstrate production-quality reliability and only add agentic complexity where evidence justifies it.

**Scope**
- Evaluate whether a coordinator/subagent pattern materially improves complex enquiries.
- Add MCP servers only where a stable external capability boundary is useful.
- Add structured error propagation, partial-result handling and recovery manifests.
- Add context summaries/scratchpads for long-running investigations.
- Add observability, evaluation dashboards, rate limits, alerting, backup/restore and operational runbooks.
- Perform security, privacy and failure-injection testing.
- Define release, rollback and support procedures.

**Acceptance criteria**
- Each agent/tool has a narrow contract, owner and permission scope.
- Coordinator can identify task status, errors, partial results and source provenance.
- Independent work is parallelised only when subtasks are genuinely independent.
- Recovery does not repeat completed idempotent work unnecessarily.
- Human approval and no-autonomous-send controls pass negative tests.
- Operational runbooks and release/rollback evidence are reviewed.

## Phase execution checklist

Before starting a phase:
- [ ] Previous phase is accepted.
- [ ] Scope and out-of-scope items are explicit.
- [ ] Dependencies and data access are confirmed.
- [ ] Acceptance criteria are testable.
- [ ] Security and human-impact review is complete.

Before closing a phase:
- [ ] Acceptance criteria demonstrated.
- [ ] Tests and evaluation evidence recorded.
- [ ] Known limitations and residual risks documented.
- [ ] ADRs updated where needed.
- [ ] `docs/PROJECT-STATUS.md` updated.
- [ ] Human owner accepts the phase gate.
