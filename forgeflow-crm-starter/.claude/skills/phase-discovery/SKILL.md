---
name: phase-discovery
description: Conduct Phase 0 discovery for ForgeFlow. Use before implementation or when key business, integration, data or security assumptions are unknown.
context: fork
---

# Phase 0 Discovery

Work in discovery mode. Do not write application code, install packages, connect to live services or perform external side effects.

1. Read the product brief, roadmap, domain model, workflows, integrations and security documents.
2. Use `docs/10-phase-0-discovery-worksheet.md` as the interview and evidence checklist. Inspect the current repository and status file; do not assume an implementation exists.
3. Build a discovery matrix with columns: question, why it matters, evidence needed, owner, status and impact if unanswered.
4. Map current-state and target-state lead-to-follow-up workflows.
5. Separate confirmed facts, assumptions, recommendations and unknowns.
6. Investigate Odoo version, edition, hosting, API entitlement, modules and source-of-truth ownership. Use current official documentation and cite URLs in the discovery report.
7. Identify inventory semantics, channels, consent rules, follow-up SLAs, commercial approval roles and data retention needs.
8. Compare architecture options only against evidenced requirements. Record material decisions as ADRs.
9. Produce a Phase 1 backlog with small vertical slices, testable acceptance criteria, dependencies and risks.
10. Update `docs/PROJECT-STATUS.md` with findings and next actions.

Ask only questions that cannot be answered responsibly from available evidence. Do not invent business policy, Odoo capabilities, product facts or integration access.

Deliverables: discovery report, workflow map, source-of-truth matrix, risk/assumption log, proposed ADRs and Phase 1 backlog.
