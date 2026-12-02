---
name: phase-gate-review
description: Independently evaluate whether a ForgeFlow phase has met its acceptance criteria and is safe to close.
context: fork
---

# Phase Gate Review

Review the target phase against `docs/01-phase-roadmap.md` and the approved phase plan.

1. List every acceptance criterion and mark pass, fail or not demonstrated.
2. Inspect test results and distinguish automated evidence from claims in documentation.
3. Check negative cases, error paths, permissions, idempotency and audit evidence.
4. Verify that no out-of-scope later-phase behaviour was introduced.
5. Check human approval and no-autonomous-send boundaries where relevant.
6. Review known limitations, unresolved assumptions and operational support needs.
7. Identify defects that block closure versus improvements that can be backlog items.
8. Recommend exactly one outcome: ACCEPT, ACCEPT WITH RECORDED FOLLOW-UPS, or REJECT / REMEDIATE.
9. Do not change code during the review. Report evidence and file/test references.
10. Update the status file only with the review outcome; a human owner must confirm acceptance.
