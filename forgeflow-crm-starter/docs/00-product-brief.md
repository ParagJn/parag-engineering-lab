# 00 — Product Brief

## 1. Product concept

**ForgeFlow** is an AI-assisted sales operations workspace for a small manufacturing company. It helps sales staff respond consistently to incoming product enquiries by consolidating leads, understanding requested products and quantities, checking inventory facts, recommending next actions and preparing customer communication drafts.

ForgeFlow is a sales copilot, not an autonomous salesperson. Humans retain control over commercial commitments and outbound communication.

## 2. Business problem

A small manufacturer may receive enquiries through Odoo CRM, website forms, email, phone calls, messaging channels and direct salesperson contacts. Information is fragmented. Salespeople may not know whether a product is in stock, what information is missing, whether the customer has already been contacted, or when a follow-up is due.

This leads to slow responses, duplicated effort, missed follow-ups, inaccurate availability statements and inconsistent customer communication.

## 3. Goals

1. Consolidate leads from Odoo CRM, web forms and direct channels into a consistent internal lead view.
2. Preserve source identity and prevent duplicate ingestion.
3. Extract product requirements into a structured, reviewable form.
4. Identify missing or ambiguous specifications and prompt sales staff for clarification.
5. Match requirements to catalogue items and show candidate matches with reasons; do not silently confirm technical compatibility.
6. Retrieve inventory facts from an authoritative inventory system and show stock semantics, location and freshness.
7. Recommend a next action and follow-up timing based on configurable rules and the lead's context.
8. Draft personalised emails or contact notes using verified facts.
9. Require human review, editing and explicit approval before any outbound communication is sent.
10. Record evidence, decisions, approvals, sends and integration events for auditability.

## 4. Users and roles

- **Sales representative:** Owns leads, reviews requirements, edits drafts and initiates approved communication.
- **Sales manager:** Views pipeline, handles escalations, approves exceptions and tunes follow-up policy.
- **Inventory/operations user:** Maintains or verifies product and stock information; may resolve availability discrepancies.
- **Administrator:** Configures integrations, access roles, products, policies and retention.
- **System/integration identity:** Reads or writes only the minimum records needed by an approved connector.

## 5. Primary user journey

1. An enquiry enters from Odoo, the website or a direct channel.
2. ForgeFlow records the source ID and normalises the enquiry.
3. Duplicate detection links or flags possible existing leads; it does not automatically merge ambiguous records.
4. The lead is enriched with customer and product context available from authorised sources.
5. AI extracts requirements, quantities, requested timing, constraints and missing information into a structured result with evidence.
6. ForgeFlow looks up catalogue candidates and obtains an inventory snapshot.
7. Deterministic rules calculate availability status from verified inventory fields; unknown values remain unknown.
8. ForgeFlow proposes a next action: ask a clarification question, prepare a product response, request inventory verification, schedule a follow-up task or route to a salesperson.
9. AI prepares an email draft or internal contact note using only supported facts.
10. A human reviews the recipient, subject, content, evidence, inventory timestamp and missing details; edits or rejects the draft; and explicitly approves sending.
11. The application sends only after the explicit human action, then records the outcome and audit event.

## 6. Scope boundaries

### In scope
- Lead intake and normalisation.
- Customer and company identity matching suggestions.
- Product catalogue lookup.
- Read-only inventory visibility initially.
- Requirement extraction and missing-information detection.
- Configurable follow-up recommendations and internal tasks.
- Communication draft generation.
- Human review, approval and sending through an application-controlled action.
- Integration health, error visibility and audit history.

### Out of scope initially
- Autonomous outbound email, WhatsApp, SMS or social messaging.
- Autonomous pricing, discount negotiation, quotation commitments or order acceptance.
- Automatic inventory reservations or stock adjustments.
- Production database access to Odoo.
- Replacing Odoo as the system of record for CRM or ERP data.
- Predictive revenue forecasting before reliable historical data and evaluation exist.
- Voice bots or autonomous calling.
- Multi-agent complexity where a deterministic workflow is sufficient.

## 7. Working assumptions to validate in Phase 0

- Odoo may be the CRM system of record, but the installed version, edition, hosting model, enabled modules and API entitlement are unknown.
- Inventory may live in Odoo Inventory or in another ERP/WMS. The authoritative system must be identified.
- Web enquiry forms can be adapted to post to a ForgeFlow intake endpoint, subject to website ownership and security review.
- Direct channels initially include salesperson-entered records and/or controlled CSV import. Email ingestion and messaging integrations are later decisions.
- The company has a product catalogue with SKUs and some technical specifications, but data quality is unknown.
- Follow-up timing, consent rules and escalation policies must be supplied by the business.
- Synthetic data will be used until real-data access is approved.

## 8. Success measures

Baseline and targets must be agreed in Phase 0. Candidate measures:
- Lead ingestion success rate and duplicate rate.
- Time from enquiry receipt to first human-reviewed draft.
- Percentage of leads with required product fields extracted correctly.
- Product-match acceptance rate by sales staff.
- Inventory fact freshness and discrepancy rate.
- Follow-up tasks completed within the agreed SLA.
- Draft acceptance/edit/rejection rate.
- Unsupported claim rate in generated drafts (target: zero).
- External sends without recorded human approval (target: zero).
- Integration failure detection and recovery time.

## 9. Product principles

- Human-led, AI-assisted.
- Inventory-aware, but never inventory-inventing.
- Evidence-backed, not plausible-sounding.
- Source-preserving and auditable.
- Small-company usable: low operational overhead and clear screens.
- Incremental delivery: prove one end-to-end slice before adding more channels or agents.
