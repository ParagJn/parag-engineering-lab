# ForgeFlow — Project Status and Session Handoff

> Update this file at the end of every substantial Claude Code session. Treat it as the durable project memory; do not rely on conversation history alone.

## Current status

- **Active phase:** Phase 0 — Discovery, process mapping and architecture decisions
- **Phase status:** In progress. Step P0-A (analysis, six spoke reports) done 2026-11-27; P0-B (hub synthesis and question round) written, awaiting the user's answers. See `docs/PROGRESS.md` and `docs/analysis/00-synthesis.md`.
- **Last updated:** 2026-11-27
- **Accepted phases:** None
- **Current implementation status:** No application code has been approved or created by this starter pack.

## Confirmed decisions

- Product concept: manufacturing sales copilot.
- Lead source families: Odoo CRM, website and direct channels.
- Initial business posture: AI understands/recommends/drafts; human reviews and initiates external communication.
- Inventory is read-only initially; no stock reservation or promise.
- Delivery approach: incremental phases with explicit human acceptance gates.

## Open discovery questions

1. Which Odoo version, edition, hosting model and subscription are in use? Is external API access available?
2. Is Odoo the source of truth for inventory, or does inventory live in another ERP/WMS?
3. Which product attributes are essential for determining technical fit?
4. Which channels are required in the first release: website form, manual entry, CSV, email inbox, WhatsApp, phone notes?
5. What does the sales follow-up process look like today? What SLAs and escalation rules apply?
6. Who may approve customer communication and commercial exceptions?
7. Which email provider and test/sandbox environment are available?
8. What are data retention, privacy, hosting and deployment constraints?

## Assumptions not yet validated

- React/TypeScript + FastAPI + PostgreSQL is a candidate stack only.
- A modular monolith is the starting architecture preference.
- Website enquiries can be routed to an intake API.
- Direct channel intake can start with manual entry or controlled import.
- Real production data and credentials are not available for the learning prototype.

## Decisions / ADRs

- None yet. Create an ADR for each material architecture or integration decision.

## Work completed

- Created the initial Claude Code instruction pack and project brief.

## Next actions

1. Run `/phase-discovery`.
2. Produce current-state and target-state workflow maps.
3. Confirm Odoo and inventory system facts.
4. Agree first-release channels and human approval process.
5. Create architecture ADRs and the Phase 1 backlog.

## Blockers

- Business process, Odoo deployment/version/plan and inventory system are not yet confirmed.

## Session handoff format

At each handoff, record:
- What changed.
- Files created/modified.
- Tests/evaluations run and their results.
- Decisions made and ADR links.
- Outstanding assumptions, questions and risks.
- Exact next action and active phase.
