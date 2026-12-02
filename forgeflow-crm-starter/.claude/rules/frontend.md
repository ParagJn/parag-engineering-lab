---
paths:
  - "frontend/**/*.ts"
  - "frontend/**/*.tsx"
  - "**/*.tsx"
---

# Frontend engineering rules

- Make the lead lifecycle and communication approval state visible; do not hide status transitions.
- Clearly distinguish draft, awaiting review, approved, sent and failed states.
- Show inventory source, warehouse/location and checked timestamp beside availability claims.
- Show missing facts, unresolved requirements and warnings before a draft can be approved.
- Require an explicit user action to approve and send. Do not auto-submit after draft generation.
- Disable approval/send when the user's role, recipient, consent, draft version or inventory freshness checks fail.
- Make uncertainty visible. Never display an unknown quantity as zero or available.
- Provide accessible labels, keyboard navigation, loading states, empty states and actionable error messages.
