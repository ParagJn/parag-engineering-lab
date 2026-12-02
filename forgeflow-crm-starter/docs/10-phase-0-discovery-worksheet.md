# 10 — Phase 0 Discovery Worksheet

Use this worksheet with the business owner, sales representative, inventory/operations owner and Odoo administrator. Do not fill unknown fields with guesses.

## A. Company and sales process

- Company profile and manufacturing segments:
- Main product families:
- Typical customer types:
- Typical enquiry-to-order stages:
- Who owns a new lead?
- What makes a lead qualified?
- What is the expected first-response SLA?
- What follow-up cadence is currently used?
- What conditions stop or suppress follow-up?
- What commercial exceptions require manager approval?

## B. Lead channels

| Channel | Required in Phase 2? | System/owner | Data available | Authentication/event method | Open questions |
|---|---|---|---|---|---|
| Odoo CRM | TBD | TBD | TBD | TBD | Version, edition, hosting, API plan, fields |
| Website enquiry | TBD | TBD | TBD | TBD | Form platform, spam protection, attachment handling |
| Manual sales entry | TBD | TBD | TBD | TBD | Required fields, duplicate search |
| CSV/import | TBD | TBD | TBD | TBD | Template, data quality, idempotency |
| Email inbox | Later/TBD | TBD | TBD | TBD | Mail provider, consent, attachment/privacy |
| WhatsApp/SMS/phone | Later/TBD | TBD | TBD | TBD | Provider, opt-in, retention, policy |

## C. Odoo discovery

- Odoo version/build:
- Hosting: Online / Odoo.sh / self-hosted / unknown
- Edition/subscription:
- External API access entitlement confirmed? Yes / No / Unknown
- CRM modules and customisations:
- Relevant lead/opportunity fields:
- Stage and ownership model:
- Contact/company identity fields:
- Product/Sales/Inventory modules enabled?
- Integration user available? Permissions?
- API limits, webhook options and integration constraints:
- Test/sandbox instance available?

Check the versioned Odoo documentation before choosing an API. Odoo's version 19 documentation describes External JSON-2 and a deprecation path for older external RPC interfaces. External API access is plan-dependent. Do not assume an API or subscription feature is available until confirmed.

## D. Product catalogue and inventory

- Authoritative product catalogue system:
- Authoritative stock system:
- SKU and variant structure:
- Units of measure and conversions:
- Required technical attributes:
- Warehouse/location model:
- Meaning of on-hand:
- Meaning/source of reserved or allocated quantity:
- Is available-to-promise supplied or calculated?
- Approved availability calculation:
- Inbound stock and expected arrival source:
- Stock freshness threshold:
- What must be checked by a human?
- Are price lists and lead times in scope? Where are they authoritative?

## E. Human review and communication

- Who may review drafts?
- Who may approve and send?
- Which channels are approved for first release?
- Email provider and sandbox/test mailbox:
- Consent and suppression source:
- Required legal/commercial disclaimers:
- What phrases/commitments must drafts never make?
- How are edits, rejection and re-approval recorded?
- What is the process when inventory becomes stale before sending?

## F. Data, security and operations

- Data classification and personal data categories:
- Hosting region/environment constraints:
- Authentication/SSO requirements:
- Role matrix:
- Retention/deletion requirements:
- Attachment storage and malware scanning:
- Audit requirements:
- Backup/restore expectations:
- Support owner and operational hours:
- Production deployment/change approval:

## G. Architecture decision checklist

- [ ] Modular monolith versus separate services.
- [ ] Frontend and backend stack.
- [ ] Application database.
- [ ] Background job/queue approach.
- [ ] Odoo adapter approach and API version.
- [ ] Inventory adapter/source of truth.
- [ ] AI provider/runtime boundary.
- [ ] Email provider and human send boundary.
- [ ] Local development and deployment model.

Each selected approach must have an ADR with alternatives, rationale, trade-offs and validation plan.

## H. Phase 1 acceptance criteria

Write measurable criteria before implementation:

1.
2.
3.
4.
5.

## I. Discovery outcome

- Confirmed facts:
- Assumptions retained:
- Decisions accepted:
- Decisions deferred:
- Blockers:
- Phase 1 backlog approved by:
- Approval date:
