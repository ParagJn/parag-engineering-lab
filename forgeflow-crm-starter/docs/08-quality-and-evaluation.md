# 08 — Quality, Testing and Evaluation Strategy

## Test layers

1. **Unit tests:** deterministic rules, state transitions, stock arithmetic, follow-up calculation, duplicate detection and approval checks.
2. **Contract tests:** Odoo/web/inventory/email adapter schemas, idempotency, pagination, rate limits and error mapping.
3. **AI evaluation tests:** requirement extraction, ambiguity detection, product candidate suggestions, follow-up recommendations and draft quality.
4. **Workflow integration tests:** lead intake through inventory check and draft approval using synthetic providers.
5. **Security tests:** role checks, prompt injection, suppression, secret handling and send-gate enforcement.
6. **Operational tests:** retries, timeouts, partial failures, restart/resume, audit completeness and duplicate-send prevention.

## Golden evaluation dataset

Create a synthetic, labelled set that includes:
- clear product enquiries;
- incomplete specifications;
- multiple product candidates;
- unusual units and quantities;
- no matching SKU;
- stale or missing inventory;
- conflicting inventory source values;
- duplicate leads from different channels;
- customer explicitly asking for a human;
- policy exception requests;
- prompt-injection attempts in uploaded enquiry text;
- missing or suppressed email addresses;
- cases where the correct next action is to ask a question rather than draft a sales promise.

Store expected outputs and evaluation rubric in version control. Do not tune prompts only against a handful of happy-path examples.

## Suggested metrics

- Lead normalization accuracy and duplicate false-positive/false-negative rate.
- Field-level extraction precision/recall or exact-match accuracy.
- Missing-field detection accuracy.
- Product-candidate precision at top-k and human acceptance rate.
- Inventory fact freshness and discrepancy rate.
- Follow-up recommendation acceptance rate.
- Draft edit distance or acceptance/edit/rejection rate, supplemented by human quality rubric.
- Unsupported factual claim rate in drafts (target zero).
- Approval bypass rate (target zero).
- Duplicate send rate (target zero).
- Integration success, retry and dead-letter rates.

## Required evaluation principles

- Evaluate by segment: channel, product family, document type, language and field.
- Sample high-confidence as well as low-confidence outputs.
- Separate structural validity from semantic correctness.
- Track false positives and false negatives for classifications.
- Use human-labelled examples for confidence calibration.
- Keep a holdout evaluation set so prompt changes are not judged only on examples used to tune them.
- Evaluate every material prompt, model, schema or tool change before release.

## Draft quality rubric

A human reviewer should assess:
- Correct recipient and context.
- Correct product/variant references.
- No invented stock, price, discount, specification or delivery commitment.
- Clear statement of what is known versus pending confirmation.
- Appropriate tone and concise call to action.
- Correct treatment of missing information and uncertainty.
- No disclosure of internal notes, other customers' data or confidential facts.

## Release gate

A phase is not accepted solely because the UI looks complete. Demonstrate its acceptance criteria, test results, known limitations and safety controls. Record the evidence in `docs/PROJECT-STATUS.md`.
