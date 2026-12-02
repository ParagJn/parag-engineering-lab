---
paths:
  - "**/tests/**/*.py"
  - "**/*_test.py"
  - "**/*.spec.ts"
  - "**/*.test.ts"
  - "**/*.test.tsx"
---

# Testing rules

- Test behaviour and business invariants, not merely that a function executes without throwing.
- Inspect existing tests and fixtures before adding coverage; reuse established fixtures.
- Include positive, negative, boundary, missing-data and failure cases.
- Test that duplicate source events are idempotent.
- Test that inventory unknown/stale values are never represented as available stock.
- Test that no communication can be sent without human approval for the exact draft version.
- Do not weaken or delete a test simply to make an implementation pass. If a test is invalid, explain the evidence and request review.
- For AI behaviour, use labelled fixtures and evaluate by field, source channel and scenario class.
