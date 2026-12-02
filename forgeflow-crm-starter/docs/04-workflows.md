# 04 — Core Business Workflows

## Workflow A: Lead intake and normalisation

1. Receive a lead event from an approved adapter.
2. Validate minimum fields and source identity.
3. Apply idempotency using `(source_system, source_record_id)` or an approved event key.
4. Normalise company/contact/product enquiry fields.
5. Search for possible duplicate leads using deterministic identifiers first and fuzzy matching only as a suggestion.
6. Create a new lead or attach the event to the existing lead after safe resolution.
7. Save raw source reference, received time, normalized values and audit event.
8. Mark incomplete or ambiguous records for human review.

## Workflow B: Requirement extraction

Input: enquiry text, attachments or CRM notes plus lead metadata.

Output should include:
- requested product family and optional candidate SKU;
- quantity and unit;
- required technical attributes and units;
- application/use case;
- delivery location and requested date;
- customisation, certification or compliance needs;
- missing fields and ambiguous statements;
- evidence references for each extracted field;
- values explicitly marked as inferred versus directly stated.

The system must not invent specifications or silently convert ambiguous language into a hard requirement. Unknowns remain null/unknown and become clarification questions.

## Workflow C: Product matching

1. Retrieve catalogue candidates from the authoritative catalogue.
2. Apply deterministic filters for hard constraints (dimensions, rating, material, certification, variant, etc.).
3. Use AI only to interpret unstructured wording and suggest likely candidates.
4. Return candidate list with matched attributes, mismatches and missing attributes.
5. Require human confirmation where technical fit is uncertain or safety/compliance relevant.

Do not describe a candidate as compatible merely because its name or description is semantically similar.

## Workflow D: Inventory check

1. Retrieve a fresh read-only snapshot for the candidate SKU/variant and relevant warehouse/location.
2. Preserve on-hand, reserved, incoming and available-to-promise as separate fields.
3. Apply an approved formula only if the source system does not supply an authoritative available-to-promise value.
4. Record snapshot ID, source and `checked_at`.
5. Mark stale, unavailable or conflicting data explicitly.
6. Present stock as an observation at a point in time, not as a reservation or guarantee.

## Workflow E: Follow-up recommendation

Use deterministic business rules for:
- lead inactivity thresholds;
- agreed response SLAs;
- open clarification requests;
- previous contact attempts;
- consent/suppression rules;
- business hours and holidays;
- ownership and escalation.

The AI may explain context and suggest a message, but the due date and eligibility decision should be calculated by application code from configured policy.

Possible actions:
- request missing specification;
- confirm product candidate with technical team;
- verify stock with operations;
- prepare availability response;
- remind owner to follow up;
- route to manager for exception.

## Workflow F: Draft and human approval

1. Gather approved facts: lead, contact, requirement, confirmed product, inventory snapshot and follow-up context.
2. Generate draft with source/evidence references and unresolved items.
3. Run deterministic pre-send checks: recipient, consent, suppression, mandatory fields, stale stock warning, draft status and policy constraints.
4. Present exact recipient, subject, body, supporting facts and inventory timestamp to a human.
5. Human may edit, reject, request regeneration or approve.
6. Bind approval to the exact draft version/content hash.
7. Revalidate approval, recipient, consent and relevant facts immediately before send.
8. A human action invokes the sender connector. The model itself never sends.
9. Record outcome, provider message ID and audit event. Handle retries idempotently.

## Follow-up state machine

`not_due → due → draft_prepared → awaiting_review → approved → sent → response_received`

Possible branches: `cancelled`, `suppressed`, `blocked`, `failed`, `overdue`, `needs_human_attention`.

A draft is not a send. An approval is not a send. A send attempt is not a delivered message. Keep these states separate.
