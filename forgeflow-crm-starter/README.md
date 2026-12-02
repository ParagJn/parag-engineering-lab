# ForgeFlow — Manufacturing Sales Copilot

A phased, human-supervised AI case study for a small manufacturing company's lead intake, product-requirement understanding, inventory-aware follow-up and sales-draft preparation.

**This repository is a Claude Code instruction and project-planning starter pack.** It is not an implemented application. Start with discovery; do not ask Claude to build every phase at once.

## The business idea

ForgeFlow brings enquiries from three source families into one workflow:

1. **Odoo CRM** — existing leads, opportunities, customer records and sales activities.
2. **Web channel** — website contact forms, product enquiry forms and other website submissions.
3. **Direct channels** — initially sales-entered/manual enquiries and controlled imports; email ingestion can follow. WhatsApp, telephony and other channels require separate discovery and approval.

For each lead, ForgeFlow should understand the customer's product requirements, identify missing information, compare the request with the product catalogue, retrieve current inventory facts, recommend a next action and prepare a communication draft. A human sales representative reviews, edits, approves and sends the communication.

## Non-negotiable operating principle

**AI may understand, recommend and draft. It must not independently send external communications, promise stock, reserve inventory, confirm prices, commit delivery dates or make binding commercial offers.** Those actions require an authorised human or an explicitly approved deterministic business workflow. The initial case-study scope keeps outbound sending behind an explicit human action.

## How to use this pack

1. Copy this folder into a new Git repository or use it as the project root.
2. Open the folder in Claude Code.
3. Ask Claude to read `CLAUDE.md`, `docs/00-product-brief.md`, `docs/01-phase-roadmap.md` and `docs/PROJECT-STATUS.md`.
4. Start with `/phase-discovery`. Do not ask Claude to implement Phase 1 until Phase 0 has been reviewed and accepted.
5. Use `/phase-planning` to prepare a small, reviewable implementation plan for the accepted phase.
6. Implement one vertical slice at a time with `/implementation-slice`.
7. Use `/phase-gate-review` before moving to the next phase.
8. Use `/security-review` before any integration that reads customer data or prepares outbound communication.

### Suggested first prompt to Claude Code

> Read `CLAUDE.md` and the product, roadmap and status documents. We are starting ForgeFlow as a learning case study. Execute Phase 0 discovery only. Do not write application code, install packages, create external services, connect to Odoo, or send anything. Identify business questions and assumptions, propose a domain model and architecture options, create decision records for unresolved choices, and produce the Phase 0 deliverables listed in the roadmap. Ask only the highest-value questions that cannot be answered safely from the brief. Clearly separate confirmed facts, assumptions and recommendations.

## Suggested learning path

| Phase | Business outcome | Main CCAR-F concepts exercised |
|---|---|---|
| 0. Discovery & architecture | Validated requirements, decisions and phase backlog | Plan mode, decomposition, context management, provenance |
| 1. Foundation & synthetic demo | Working CRM shell with canonical leads and sample data | CLAUDE.md, Skills, structured outputs, tests |
| 2. Unified lead intake | Odoo/web/manual leads enter one normalized pipeline | API/tool design, MCP evaluation, idempotency, error handling |
| 3. Product & inventory intelligence | Requirements matched against products and stock facts | Tool contracts, retrieval, provenance, validation |
| 4. Lead intelligence & follow-up | Lead qualification, next action and follow-up recommendations | Agentic orchestration, prompt design, evaluation |
| 5. Human-approved communications | Draft, review, edit, approve and send through controlled UI | Human handoff, approval gates, audit, CI/CD |
| 6. Reliability & advanced orchestration | Hardened workflows, optional multi-agent/MCP expansion | Context/state, parallelism, error propagation, evaluation |

## Important design notes

- Keep the first implementation a **modular monolith** unless Phase 0 proves a separate service is necessary.
- Prefer deterministic code for identity matching, stock arithmetic, policy enforcement, permissions, scheduling and sending. Use the model for language understanding, extraction, classification suggestions and drafting.
- Integrate with Odoo through its supported external interfaces. Never connect directly to the Odoo production database or bypass its access controls.
- Do not assume an Odoo version, hosting plan or external API entitlement. Confirm them in Phase 0.
- Store the source and timestamp for every inventory fact used in a draft.
- All generated drafts must identify missing facts and must not invent product availability, pricing, lead times, certifications or delivery commitments.
- Use synthetic data until privacy, access and integration approvals are complete.

## Reference documentation to verify during discovery

- [Anthropic Claude Code documentation](https://docs.anthropic.com/en/docs/claude-code/overview)
- [Anthropic prompt engineering guidance](https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/overview)
- [Odoo External API documentation](https://www.odoo.com/documentation/19.0/developer/reference/external_rpc_api.html)
- [Odoo External JSON-2 API documentation](https://www.odoo.com/documentation/19.0/developer/misc/api/odoo.html)

Odoo's API options and availability depend on the installed version, hosting and subscription. Its documentation states that the External JSON-2 API was introduced in Odoo 19, and that older external RPC interfaces are deprecated on the documented migration path. External API availability is also plan-dependent. Treat these as discovery checks, not as an assumption that a particular customer's Odoo instance supports a given API.

## Repository contents

- `CLAUDE.md` — concise, always-relevant project instructions.
- `docs/` — business brief, roadmap, domain model, workflows, architecture, integrations, AI contracts, controls, evaluation, CCAR-F capability labs and a Phase 0 discovery worksheet.
- `.claude/rules/` — path-scoped engineering rules.
- `.claude/skills/` — reusable Claude Code workflows for discovery, planning, implementation and reviews.

## Status

The initial status is **Phase 0 — Not started**. Update `docs/PROJECT-STATUS.md` after every accepted work session. Do not advance a phase without satisfying its exit gate.
