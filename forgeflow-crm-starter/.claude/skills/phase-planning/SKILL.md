---
name: phase-planning
description: Turn an accepted ForgeFlow phase into a small, testable implementation plan with dependencies, acceptance criteria and verification.
context: fork
---

# Phase Planning

1. Read the roadmap, active phase, relevant domain/workflow docs and `docs/PROJECT-STATUS.md`.
2. Confirm the previous phase is accepted and the target phase is authorised. If not, stop and report the gate that is missing.
3. Identify the smallest end-to-end vertical slice that proves useful business value.
4. List assumptions, dependencies, data contracts, affected modules and files.
5. Define acceptance criteria, automated tests, manual checks, security cases and rollback considerations.
6. Identify deterministic logic versus AI responsibilities.
7. Identify where provenance, idempotency, error handling and audit events are required.
8. Estimate complexity qualitatively and identify risks; do not manufacture precise effort estimates without evidence.
9. Present the plan for human review before implementation.

Do not implement during this skill unless the user explicitly asks to proceed after reviewing the plan.
