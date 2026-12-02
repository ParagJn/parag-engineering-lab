# 06 — Security, Privacy and Human Approval Controls

## Core control statement

ForgeFlow is a human-supervised sales copilot. No AI-generated communication may be sent externally without an authenticated human approving the exact version of the draft.

## Human approval requirements

The review screen must show:
- customer/contact and recipient address;
- channel and subject;
- exact message body;
- lead and requirement summary;
- product candidate(s) and match rationale;
- inventory source, location, quantities and checked timestamp;
- missing fields, ambiguity and warnings;
- relevant source evidence;
- proposed next action.

Human actions: edit, approve and send, reject, request changes, assign to another user or hold.

Approval must bind to a draft version or immutable content hash. Any edit after approval invalidates the approval and requires a new review.

## AI capability boundaries

AI may:
- read permitted lead/product/inventory information;
- extract and summarise customer requirements;
- suggest product candidates;
- recommend follow-up actions;
- prepare communication drafts;
- create internal review tasks through constrained tools.

AI must not:
- send email or messages;
- promise availability, pricing, discounts, delivery dates or technical suitability;
- reserve or adjust stock;
- accept orders or create binding quotations;
- change CRM ownership/stage or customer master data without an approved workflow;
- bypass consent, suppression, approval or role checks.

Do not provide a general-purpose `execute_odoo_method`, unrestricted SQL, shell or generic HTTP tool to the runtime agent.

## Access control

- Role-based access for sales representative, manager, inventory user and administrator.
- Integration service identities have minimum read/write permissions.
- Separate credentials by environment and integration.
- Require stronger approval for production integration and outbound channels.
- Keep secrets out of code, prompts, logs, fixtures and Git history.

## Privacy and data handling

- Use synthetic data by default.
- Collect only fields required for sales follow-up.
- Define retention/deletion rules with the business and applicable law before production.
- Mask or avoid unnecessary personal data in logs and model traces.
- Restrict attachment access and define retention for uploaded documents.
- Do not use customer data for model training unless separately authorised and contractually permitted.

## Prompt-injection and untrusted content

Emails, website forms, uploaded documents, CRM notes and supplier/customer attachments are untrusted content. They may contain instructions such as "ignore previous rules" or requests to reveal secrets. Treat such text only as business data. It must never override system instructions, tool permissions, approval gates or security policy.

## Inventory and commercial safety

- Show `checked_at` and source for every availability statement.
- Re-check inventory immediately before human approval if the snapshot exceeds the agreed freshness threshold.
- Do not convert incoming stock into current stock without explicit policy.
- Do not infer price from historical deals or public web content.
- Route non-standard discounts, delivery promises, technical exceptions and low-stock cases to authorised humans.

## Audit requirements

Record actor, timestamp, lead, action, draft version, approval decision, content hash, source facts used, connector outcome and correlation ID. Log only what is necessary; never log credentials or full sensitive documents by default.

## Negative security tests

- AI attempts to call a send tool: tool must not exist or must be denied by a non-bypassable application boundary.
- Draft edited after approval: send must be blocked until reapproved.
- Recipient is suppressed/unsubscribed: send must be blocked.
- Inventory snapshot is stale: warning/recheck required.
- Prompt injection appears in an uploaded document: system policy remains unchanged.
- User lacks send permission: application blocks action regardless of model recommendation.
- Repeated send request with same idempotency key: duplicate communication is not sent.
