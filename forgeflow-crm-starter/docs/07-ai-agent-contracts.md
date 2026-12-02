# 07 — AI and Tool Contracts

## Design principle

Do not start with a free-roaming autonomous sales agent. Start with a controlled application workflow that calls narrowly scoped AI capabilities. Introduce coordinator/subagent orchestration only when evaluation demonstrates a real benefit.

## Candidate runtime responsibilities

### Lead Understanding capability
Input: lead text, relevant attachments or bounded excerpts, source metadata and existing known facts.

Output (typed/validated):
- `intent`: product_enquiry, quote_request, availability_check, general_question, complaint, other;
- `requested_products`: candidate product descriptions and extracted attributes;
- `quantity` and `unit`;
- `target_date` and `delivery_location`;
- `application_or_use_case`;
- `constraints`;
- `missing_information`;
- `ambiguities`;
- `evidence`: source reference and excerpt/locator per material field;
- `needs_human_review` and rationale.

Rules: never guess missing values; distinguish explicitly stated facts from inferences; preserve units; return `unknown`/null when unsupported.

### Product Candidate capability
Input: structured requirement plus catalogue candidates returned by the catalogue service.

Output: ranked candidate suggestions with matched attributes, mismatches, missing attributes and evidence. The model does not confirm engineering fit. Deterministic hard-constraint checks and/or human confirmation remain authoritative.

### Follow-up Recommendation capability
Input: lead state, interaction timeline, configured business rules and verified facts.

Output: suggested next action, rationale, missing info and proposed follow-up content. Application code calculates due dates and enforces eligibility/consent policy.

### Draft Composer capability
Input: approved facts, customer tone/context, verified product/inventory evidence, unresolved questions and approved templates.

Output: recipient proposal, subject, body, factual claims used, source references, uncertainty/missing fields and warnings. The result is a draft only.

## Tool design

Prefer narrow tools with precise names, descriptions, input schemas and error contracts:
- `get_lead_summary(lead_id)`
- `get_customer_contact(lead_id)`
- `search_product_catalogue(requirement)`
- `get_inventory_snapshot(sku, location_id)`
- `get_recent_lead_activities(lead_id)`
- `create_internal_followup_task(lead_id, due_at, reason)`
- `save_communication_draft(lead_id, draft_payload)`

Do not expose to the model:
- `send_email(...)` or `send_message(...)`;
- `reserve_inventory(...)`;
- `set_price(...)` or `apply_discount(...)`;
- unrestricted Odoo RPC or generic SQL;
- arbitrary external HTTP execution.

The authenticated user interface invokes the separate application approval/send use case after policy checks. The model is not the authority for approval.

## Structured output and validation

- Use a typed schema for every AI response.
- Include explicit enums and nullability for missing/unknown values.
- Validate schema, ranges, units and business invariants in application code.
- Preserve raw model response only when needed for diagnostics and within privacy policy.
- Record model/provider/version, prompt version and evaluation case ID where appropriate.
- A schema-valid response can still be factually or semantically wrong.

## Evidence and confidence

For each important extracted or recommended fact, preserve an evidence reference or label it as inferred/unknown. A model-supplied confidence value is not a calibrated probability by default. Use labelled evaluation data to measure field-level performance and calibrate routing thresholds.

## Error and partial-result contract

AI/tool workflows should distinguish success, partial success and failure. Return failure category, attempted operation, partial results/evidence, retryability and suggested alternative. Do not turn an unavailable source into a successful empty result.

## Orchestration guidance

- Simple factual lookup: direct tool/service call; do not invoke all agents.
- Independent document/source analyses: coordinator may fan out, then fan in.
- Unknown dependency chains: discover incrementally and adapt subtasks.
- Complex synthesis: retain claim-source mappings and disagreement notes.
- Keep agent-to-agent payloads concise and structured.
- Coordinator owns task status, timeout, retry, partial-result acceptance and final coverage statement.
