# A2 - Odoo integration research (read-only CRM + product/stock)

Spoke A2 of the ForgeFlow hub-and-spoke analysis. Planning-only. No Odoo instance, account or application was contacted. Only public documentation and public source code were read.

Labels used throughout:
- **CONFIRMED** = read in official Odoo documentation or in the official source (github.com/odoo/odoo, github.com/odoo/documentation) on the date below. Citation and version given.
- **INFERENCE** = a conclusion I derived from confirmed source code; the reasoning is stated.
- **ASSUMPTION** = not verified in this pass; do not build on it without checking.
- **UNKNOWN** = could not be established from official public material.

Date accessed for everything below: 2026-11-27. Source branches were read as they exist on that date.

---

## 1. Sources consulted

Documentation (text read from the documentation repo, which is the source of the odoo.com/documentation pages):

| # | URL | Version | Used for |
|---|---|---|---|
| D1 | https://www.odoo.com/documentation/19.0/developer/reference/external_api.html (source: https://github.com/odoo/documentation/blob/19.0/content/developer/reference/external_api.rst) | 19.0 | JSON-2 request/response, API keys, bot users, transactions, RPC deprecation |
| D2 | https://github.com/odoo/documentation/blob/master/content/developer/reference/external_api.rst (identical to branch 20.0) | master / 20.0 | Updated RPC removal schedule |
| D3 | https://www.odoo.com/documentation/18.0/developer/reference/external_api.html (source branch 18.0) | 18.0 | XML-RPC-only page, plan note |
| D4 | https://www.odoo.com/documentation/17.0/developer/reference/external_api.html and .../howtos/web_services.html (branch 17.0) | 17.0 | XML-RPC/JSON-RPC page, plan note |
| D5 | https://github.com/odoo/documentation/blob/19.0/content/administration/standard_extended_support.rst | 19.0 branch | Version support table |
| D6 | https://github.com/odoo/documentation/blob/19.0/content/administration/odoo_online.rst | 19.0 | Online limits, duplicate/test DB, audit-log rate limit |
| D7 | https://www.odoo.com/pricing-plan | live page | Custom plan lists External API |
| D8 | https://github.com/odoo/documentation/blob/19.0/content/applications/studio/automated_actions.rst | 19.0 | Webhook trigger/action wording |
| D9 | https://github.com/odoo/documentation/blob/19.0/content/applications/inventory_and_mrp/inventory/warehouses_storage/reporting/forecast.rst and .../shipping_receiving/reservation_methods.rst | 19.0 | Forecast report labels, reservation methods |
| D10 | https://github.com/odoo/documentation/blob/19.0/content/developer/reference/cli.rst | 19.0 | `--without-demo`, `--database`, `--db-filter` |
| D11 | https://hub.docker.com/_/odoo and https://raw.githubusercontent.com/docker-library/official-images/master/library/odoo | live | Official image tags |
| D12 | https://runbot.odoo.com | live | Runbot branch list |

Source code (github.com/odoo/odoo, branches 17.0, 18.0, 19.0, 20.0 where noted; paths under `addons/` unless stated):

| # | File | Used for |
|---|---|---|
| S1 | `rpc/controllers/json2.py` (19.0, 20.0) | What `/json/2` really does |
| S2 | `crm/models/crm_lead.py`, `crm_stage.py` (17/18/19, 20 spot-checked) | Lead and stage fields, lost/won semantics, merge |
| S3 | `crm/security/ir.model.access.csv`, `crm_security.xml`, `sales_team/security/*` | CRM ACL and record rules |
| S4 | `website_crm/controllers/website_form.py`, `models/crm_lead.py`, `data/ir_model_data.xml` (+ `website/controllers/form.py` 19.0) | Website form to lead |
| S5 | `mail/models/mail_activity.py`, `mail_message.py`, `mail/security/*` | Activities and chatter |
| S6 | `product/models/product_template.py`, `product_product.py`, `product/security/ir.model.access.csv` | Product model |
| S7 | `stock/models/product.py`, `stock_quant.py`, `stock_warehouse.py`, `stock_location.py`, `stock/security/*` | Stock quantity semantics, ACL |
| S8 | `sale_stock/models/sale_order_line.py` (19.0) | How Odoo itself reads stock for a sale |
| S9 | `base_automation/models/base_automation.py`, `odoo/addons/base/models/ir_actions.py` (17/18/19) | Webhook trigger and webhook action |
| S10 | `odoo/orm/models.py`, `odoo/orm/fields_temporal.py`, `odoo/sql_db.py` (19.0) | `write_date`, datetime serialisation, `search_read` |
| S11 | `odoo/addons/base/models/res_partner.py` (17/18/19) | Partner structure |

Not reachable or not useful: WebSearch tool errored in this environment (no search results used). The rendered HTML documentation pages were truncated by the fetch tool at about 100k characters, so the raw `.rst` sources were used instead.

---

## 2. Findings by topic

### 2.1 External API options by version

**Matrix (CONFIRMED unless stated)**

| Interface | 17.0 | 18.0 | 19.0 | 20.0 / master | Evidence |
|---|---|---|---|---|---|
| XML-RPC (`/xmlrpc/2/...`) | Yes | Yes (and saas-18.x) | Yes, deprecated | Yes, deprecated; `db` service removed | D3, D4, D1, D2; S: 17.0 `odoo/addons/base/controllers/rpc.py` routes `/xmlrpc`, `/xmlrpc/2`, `/jsonrpc` |
| JSON-RPC (`/jsonrpc`, service/method envelope) | Yes | Yes | Yes, deprecated | Yes, deprecated | D4 ("Examples can be easily adapted from XML-RPC to JSON-RPC"), D1 |
| JSON-2 (`POST /json/2/<model>/<method>`) | **No** | **No** (also absent from saas-18.1 to 18.4 docs; 18.0 `addons/rpc/controllers.py` has no `/json/2` route) | **Yes** (`.. versionadded:: 19.0`) | Yes | D1; S1; `saas-18.x` doc pages checked: no JSON-2 text |

Consequence: **JSON-2 is only available if the customer is on 19.0 or later (including Online "saas" 19.x).** On 17.0 and 18.0 the only options are XML-RPC and JSON-RPC.

**Deprecation / removal timeline**
- D1 (19.0 docs), quote: "Both the XML-RPC and JSON-RPC APIs at endpoints ``/xmlrpc``, ``/xmlrpc/2`` and ``/jsonrpc`` are scheduled for removal in Odoo 22 (fall 2028) / Odoo Online 21.1 (winter 2027). ... All three services are deprecated." (services: common, db, object). CONFIRMED.
- D2 (master / 20.0 docs) is **narrower and newer**: "The db service was removed in Odoo 20 (fall 2026) and Online 19.1 (winter 2025). The common and object services are scheduled for removal in Odoo 22 (fall 2028) and Online 21.1 (winter 2027)." CONFIRMED. The two doc versions disagree on the db service; the master text is later. The "Online 19.1 (winter 2025)" string is as published and looks internally inconsistent with the 19.1 release date of January 2026 in D5; treat the Online date as UNKNOWN-precise.
- 17.0 and 18.0 doc pages carry no deprecation notice (CONFIRMED by reading D3/D4 text and grepping the `.rst`).
- Other controllers `@route(type='jsonrpc')` (known as `type='json'` until 18) are "not subject to this deprecation notice" (D1). That refers to Odoo's own web-client routes, not the external RPC.

**Authentication**
- JSON-2: header `Authorization: bearer <API key>` (D1: "Required, ``bearer`` followed by an API key"). `X-Odoo-Database` is "Optional" but "required when a single Odoo server hosts multiple databases and the dbfilter wasn't configured to use the Host header". `Content-Type: application/json` required. `User-Agent` recommended. CONFIRMED 19.0.
- Keys are created per user via "Preferences > Account Security > New API Key". CONFIRMED 19.0. "it is not possible to create keys that last for more than three months" and the key value "is displayed only once". CONFIRMED 19.0 (D1). Not stated in 17/18 docs (UNKNOWN there).
- Programmatic key management: `res.users.apikeys.generate` / `revoke`, restricted by default to users with the *Settings* administration right unless `base.enable_programmatic_api_keys` is set; default limit 10 keys per user (`base.programmatic_api_keys_limit`). CONFIRMED 19.0.
- Key scope: "The `rpc` scope is the generic scope used for RPC access through controllers with `auth='bearer'`... Unscoped keys use `null`." CONFIRMED 19.0.
- XML-RPC/JSON-RPC (17/18): login + database + password; an API key is used "by simply replac[ing] your password by the key. The login remains in-use." API keys: `.. versionadded:: 14.0`. CONFIRMED 18.0 and 17.0 docs. D4 (17.0 web_services how-to) does not mention API keys at all; the 17.0 `external_api.rst` does.
- Bot user: D1 (19.0): "For extended automated usage, such as an integration with another software, it is recommended to create and use dedicated bot users", with a minimal-permissions benefit, an empty password to disable password login, and the log-access fields (`create_uid`, `write_uid`) using the bot account. CONFIRMED 19.0 only. No such passage found in the 17.0 or 18.0 pages.
- Each JSON-2 call runs "in their own SQL transaction"; "it is not possible to chain multiple calls inside a single transaction" (D1). `search_read` is cited as the safe single-transaction example. CONFIRMED 19.0.
- JSON-2 body is named arguments only: "there is no way in JSON-2 to call a function with positional arguments", plus `ids` and `context` (D1). CONFIRMED.
- Error shape: 4xx/5xx with JSON `{name, message, arguments, context, debug}`; example 401 "Invalid apikey". CONFIRMED (D1). From S1: unknown model -> 404 NotFound; unknown/non-public method -> 404; `ids` given to an `@api.model` method -> 422; bad arguments -> 422.
- S1 CONFIRMED: `/json/2/<model>/<method>` accepts **any public method** of any model (`get_public_method`). It is not limited to read methods. The route chooses a read-only DB cursor only when the method is decorated `readonly`. There is no built-in "read-only API key". Read-only-ness comes from the user's ACLs (section 2.5) and from an allowlist in ForgeFlow's own adapter.
- No signature/HMAC concept exists for API calls; the API key is the only credential. INFERENCE from S1.

**Rate limits**
- D1 states **no rate limit** for JSON-2, XML-RPC or JSON-RPC. A search of the 17/18/19 external API sources for "rate", "throttle", "quota" found nothing. Status: **UNKNOWN** (not documented). The only rate-limit text found is for a different endpoint: D6 audit-log retrieval "must not be performed more than once every 5 minutes". Self-hosted worker limits (`--workers`, `--limit-request`, `--limit-time-*`) exist (D10) but are server-operator settings. Odoo Online/Odoo.sh limits for external calls: UNKNOWN. ForgeFlow's `rate_limited` error category in `05-integrations.md` therefore has no documented Odoo signal; a 429 would have to come from a proxy.

**Plan / hosting dependence**
- Same note in 17.0, 18.0 and 19.0 docs, quote: "Access to data via the external API is only available on *Custom* Odoo pricing plans. Access to the external API is not available on *One App Free* or *Standard* plans." CONFIRMED (D1, D3, D4).
- D7 (pricing page): Custom plan lists "External API" as a feature and "Odoo Online / Odoo.sh** / On-premise"; footnote "Cost for Odoo.sh hosting not included". CONFIRMED live page.
- Whether a self-hosted Community install is technically gated: the 19.0 source `json2.py` contains no plan check (it only requires `auth='bearer'`). So the gate is a **commercial/contractual** statement, enforced (if at all) on Odoo-hosted systems. Whether an on-premise Community database is "entitled" is a licensing question: UNKNOWN. Do not conclude from code that it is allowed.
- Odoo Online restrictions: "Odoo Online is incompatible with custom modules or modules from the Odoo Apps Store" (D6). This matters for creating a custom read-only security group (section 2.5): on Online it would have to be done through the UI/technical menus; feasibility on a given plan is UNKNOWN.
- Version support (D5, 19.0 branch, read 2026-11-27): 20.0 released Sept 2026, 19.0 Sept 2025 (standard support to Sept 2028), 18.0 Oct 2024 (to Sept 2027), 17.0 Nov 2023 (standard support ended Sept 2026; Online not supported; Odoo.sh/on-prem extended support at extra fee). SaaS 19.3 and 19.4 are live on Online; 19.1 and 19.2 are not supported. CONFIRMED.

### 2.2 CRM data

**crm.lead** (CONFIRMED from source, `crm/models/crm_lead.py`). `_name = 'crm.lead'`, `_order = "priority desc, id desc"`. Inherits `mail.thread.cc`, `mail.thread.blacklist`, `mail.thread.phone`, `mail.activity.mixin`, `utm.mixin`, `format.address.mixin`. Lead and opportunity are the **same model**, separated by `type` (`'lead'` / `'opportunity'`, required, indexed). The default type is `'lead'` only if the group `crm.group_use_lead` ("Show Lead Menu") is enabled for the user, otherwise `'opportunity'`. So many databases never contain `type='lead'` records.

| Field | Type | Notes (version differences marked) |
|---|---|---|
| `name` | Char | computed/stored, editable |
| `type` | Selection lead/opportunity | see above |
| `active` | Boolean | archived records are hidden by default |
| `stage_id` | Many2one crm.stage | computed/stored; stage domain uses `team_id` (17, 18: `crm.stage.team_id` M2O) vs `team_ids` (19: `crm.stage.team_ids` M2M) |
| `user_id` | Many2one res.users | owner / salesperson |
| `team_id` | Many2one crm.team | |
| `company_id` | Many2one res.company | **multi-company tenant, not the customer company** |
| `partner_id` | Many2one res.partner | optional; "Usually created when converting the lead" (field help) |
| `partner_name` | Char | "Company Name", name of the future company partner |
| `contact_name` | Char | |
| `function` | Char | job position |
| `email_from` | Char | computed + stored + inverse (editable). Semantics: lead-level value that is synchronised with the linked partner when `partner_id` is set. Exact sync rule is an INFERENCE from `_compute_email_from` / `_inverse_email_from`; treat as not independent of the partner. |
| `email_normalized` | Char | from `mail.thread.blacklist` |
| `phone` | Char | computed + stored + inverse; `phone_sanitized` also stored |
| `mobile` | Char | **exists in 17.0 and 18.0; absent in 19.0 `crm_lead.py` and absent in 19.0 `res_partner.py`** (and in 20.0 `crm_lead.py`). Whether another module defines it in 19: UNKNOWN. |
| `title` | M2O res.partner.title | 17, 18 only; not in 19.0 |
| `website`, `street`, `zip`, `city`, `state_id`, `country_id`, `lang_id` | various | |
| `description` | Html ("Notes") | untrusted free text; also the target of website form messages |
| `priority` | Selection '0'..'3' (Low, Medium, High, Very High) | CONFIRMED in 19.0 `crm_stage.AVAILABLE_PRIORITIES` |
| `probability` | Float | stored, editable; `automated_probability` separate |
| `won_status` | Selection won/lost/pending | **19.0 only** (computed, stored). In 17/18 won = `stage_id.is_won`, lost derived from `active`/`probability`. |
| `kanban_state` | Selection | 17.0 only; not in 18/19 listing |
| `lost_reason_id` | M2O crm.lost.reason | |
| `date_closed`, `date_open`, `date_conversion`, `date_last_stage_update`, `date_deadline`, `expected_revenue` | Datetime/Date/Monetary | |
| `campaign_id`, `medium_id`, `source_id` | M2O utm.* | from `utm.mixin` (CONFIRMED `utm/models/utm_mixin.py`) |
| `tag_ids`, `referred`, `calendar_event_ids`, `duplicate_lead_ids` | | Odoo computes its own potential-duplicate set (`_compute_potential_lead_duplicates`, `active_test=False`) |
| `create_date`, `write_date`, `create_uid`, `write_uid` | automatic log-access fields | see 2.3 |

Lost/won semantics: 19.0 `action_set_lost` docstring: "Lost semantic: probability = 0 AND active = False" (it calls `action_archive()` then writes `probability: 0`). The 17.0 and 18.0 docstrings say "probability = 0 **or** active = False". CONFIRMED. A lost lead therefore disappears from default searches (archived). A reader must pass `active_test: false` to see lost leads.

**crm.stage**: `name`, `sequence`, `is_won`, `fold`, `requirements`; 17/18 `team_id`; 19 `team_ids`, `rotting_threshold_days`, `color`. CONFIRMED. Stages are per team and customer-configurable, so ForgeFlow's lead state vocabulary must map from `(stage_id, is_won, active, probability)`, never from stage names.

**Website form to lead** (CONFIRMED, S4):
- Model `crm.lead` is registered for website forms: `website_form_key = 'create_lead'`, `website_form_label = "Create an Opportunity"`, `website_form_default_field_id = description`, `website_form_access = True`.
- Whitelisted form fields: `contact_name, description, email_from, name, partner_name, phone, team_id, user_id` (+ `lead_properties` in 19.0; absent in 17.0).
- Server side (`website_crm` controller/model): phone is reformatted to international; state may be set from GeoIP; `company_id` set from the website's company; `lang_id` set; `partner_id` is set **only if** the website visitor already has a partner whose normalised email matches the submitted email (phone-conflict rules apply); `medium_id` defaults to a utm medium named "website"; `team_id` / `user_id` default to the website's CRM default team/user; `type` is `'lead'` if the chosen team has `use_leads` else (no team) per the `crm.group_use_lead` feature flag.
- Non-model ("custom") form fields and, if `website_form_enable_metadata` is set, request metadata are **concatenated into `description`** under an "Other Information:" header (from `website/controllers/form.py`). Uploaded files become `ir.attachment` records; ones not mapped to a field are logged as a message on the lead.
- Consequence: the structured requirement (product, quantity) typed into a custom website form field is usually **free text inside `crm.lead.description`**, not a field. ForgeFlow's requirement extraction (Workflow B) must parse that text. Which custom fields a given customer form has: UNKNOWN (discovery).
- UTM source/medium/campaign normally come from tracking cookies through `utm.mixin` defaults (CONFIRMED mapping `utm_campaign -> campaign_id` etc. in `utm_mixin.py`).

**res.partner structure** (CONFIRMED 17/18/19 `res_partner.py`): one model for companies and contacts. `is_company`, `parent_id` ("Related Company"), `child_ids`, `type` selection `contact | invoice | delivery | other` (default `contact`), `commercial_partner_id` (computed: the topmost company), `commercial_company_name`, `company_name`, `company_type`, `name`, `complete_name`, `email`, `phone`, `function`, `vat`, `ref`, `street/zip/city/state_id/country_id`, `website`, `lang`, `active`, `user_id` (salesperson), `category_id` (tags), `company_id`. `mobile`: present in 17.0, 18.0 `res_partner.py`; absent in 19.0 `res_partner.py`. A lead's `partner_id` may be the person contact or the company; resolve the customer company via `commercial_partner_id`. Do not treat `partner_name` (free text on the lead) as an identity.

**Activities (mail.activity)** (CONFIRMED, S5): `res_model`, `res_id`, `res_name`, `activity_type_id`, `summary`, `note` (Html), `date_deadline`, `user_id` (assignee), `state` (overdue/today/planned/done, computed), `date_done`, `active`, `automated`, `create_uid`, `create_date`. Version differences:
- `request_partner_id`: 17, 18 only. `feedback` (Text): 19 only. `user_tz`: 18, 19.
- **Completion behaviour differs.** 17.0 and 18.0: when an activity is marked done it is **unlinked** (deleted) unless its activity type has `keep_done`; 19.0 (and 20.0): marked done = **archived** (`action_archive()`), `date_done` set, `feedback` stored. In every version a message with subtype `mail.mt_activities` ("Activities", internal) is posted to the record's chatter on completion. So on 17/18 an open-activity poller cannot see completed activities; the chatter message is the only trace.
- Open activities are those with `active = True`. Reading done ones in 19 requires `active_test: false`.
- `crm.lead` also exposes computed `activity_ids`, `activity_state`, `activity_date_deadline` (store=False) from `mail.activity.mixin`, restricted to `base.group_user`.

**Chatter (mail.message)** (CONFIRMED, S5): `model`, `res_id`, `body` (Html), `subject`, `date`, `message_type` (`email`, `comment`, `email_outgoing`, `notification`, `auto_comment`, `out_of_office`, `user_notification`), `subtype_id` (`mail.mt_comment` "Discussions" public, `mail.mt_note` "Note" internal, `mail.mt_activities` internal), `is_internal`, `author_id`, `email_from`, `partner_ids`, `attachment_ids`, `tracking_value_ids` (field/stage change history), `message_id`, `parent_id`. `_order = 'id desc'`. A "chatter note" is `message_type='comment'` with `subtype_id = mail.mt_note`. Stage and owner changes are `notification` messages with tracking values. Bodies are untrusted HTML (email content, notes).

### 2.3 Incremental sync

- **`write_date`** is an automatic field on every model with log-access (CONFIRMED docs: "Stores when the record was last updated"; `odoo/orm/models.py` adds `create_date`, `write_date`, `create_uid`, `write_uid` when `_log_access`). It is set to `self.env.cr.now()` on write/create (lines ~4402, 4542).
- **`cr.now()` is the transaction's start time** (`odoo/sql_db.py`: `SELECT (now() AT TIME ZONE 'UTC')`, memoised per transaction; PostgreSQL `now()` is transaction start). INFERENCE with major consequence: a long transaction that commits late stamps rows with an **earlier** `write_date` than rows already committed by shorter later transactions. A strict "`write_date` > last max" cursor can **miss** such rows. Mitigation: re-read an overlap window (for example the last N minutes, N to be chosen from the customer's longest transactions: UNKNOWN) and deduplicate on `(id, write_date, content hash)`.
- **Second precision in JSON.** `DEFAULT_SERVER_DATETIME_FORMAT` is `%Y-%m-%d %H:%M:%S` and `Datetime.to_string` uses it (`fields_temporal.py`), so values returned over the API carry **no microseconds**, while the database column does. INFERENCE: a cursor taken from a returned value is truncated; use `>=` (not `>`) against the truncated value and dedupe, so rows in the same second are re-read rather than lost. Datetimes are naive strings in **UTC**.
- **Does chatter/activity activity bump the lead's `write_date`?** Not verified. INFERENCE only: posting a message or creating an activity writes to `mail.message` / `mail.activity`, not to the lead row. ASSUMPTION: a note or activity alone does not change `crm.lead.write_date`. Therefore **poll `mail.message` and `mail.activity` separately** (messages by `id` ascending plus `write_date`; activities by `write_date`), not only leads. Tracked field changes (stage, owner) do write the lead and so bump its `write_date`.
- **Ordering and pagination.** `search_read(domain, fields, offset, limit, order)` is the single-transaction read (D1; signature S10). The docstring of `search_read` says `order` "Defaults to no sort", but `search_fetch` uses `order or self._order` (S10 line ~1421), so the default is the model `_order` (`crm.lead`: `priority desc, id desc`, which is useless for a cursor). Always pass an explicit `order`, e.g. `write_date asc, id asc`. Offset pagination is unstable while rows change; prefer keyset: `['|', ['write_date','>',X], '&', ['write_date','=',X], ['id','>',Y]]` (with the second-precision caveat above, an overlap and dedupe is still required). `limit` has no documented maximum (UNKNOWN).
- **Archiving**: `active=False` (including lost) is excluded by default. Pass context `{"active_test": false}` or include `active` in the domain, otherwise archived/lost leads vanish silently and look like deletions. Archiving writes the record, so `write_date` moves. CONFIRMED (`active_test` usage in S2/S10).
- **Hard deletion** leaves no trace in `write_date` queries. Leads can be deleted by users and by the merge function. Detection options: periodic id reconciliation (`search` all ids for the polled model and diff), or an automation rule on deletion (trigger `on_unlink` exists in 17/18/19, S9). UNKNOWN whether the customer has any `mail.message` trace for deletions.
- **Merged leads** (CONFIRMED 19.0 `_merge_opportunity`): the merged data is written into the "head" lead; tail leads are **deleted** (`opportunities_tail.sudo().unlink()` when `auto_unlink=True`, the default); messages and activities of the tail are re-pointed to the head (`res_id` rewritten, subject prefixed "From <name>"). Result: a tail lead's `source_record_id` disappears and its history reappears under the head. A merge is limited to groups of 5. ForgeFlow's idempotency key `(source_system, source_record_id)` (Workflow A) will see a "disappeared" record; it must not treat that as `not_found` error without reconciliation, and must expect messages and activities to **move** between leads (so activity/message cursors keyed by lead are not append-only).
- **Webhooks / automation rules** (CONFIRMED, S9):
  - Inbound trigger `on_webhook` ("On webhook") exists in `base_automation` in 17.0, 18.0, 19.0: the rule exposes a URL `<base>/web/hook/<webhook_uuid>`, with `action_rotate_webhook_uuid`. This is Odoo receiving a webhook, not sending one.
  - Outbound: server action state `webhook` ("Send Webhook Notification") exists in 17.0, 18.0, 19.0 (`ir.actions.server`: `webhook_url`, `webhook_field_ids`, `webhook_sample_payload`). Payload is JSON: `_model`, `_id`, `_action`, plus selected fields (read with `load=None`). Trigger options on automation rules include `on_create`, `on_create_or_write`, `on_write` (marked deprecated in 17/18; 19 lists `on_create`, `on_create_or_write`, and still `on_write` flagged deprecated), `on_unlink`, `on_stage_set`, `on_archive`, `on_user_set`, `on_message_received`, `on_message_sent`, `on_time*`.
  - **Delivery guarantees: effectively none.** The POST is "send and forget": `requests.post(..., headers={'Content-Type': 'application/json'}, timeout=1)`; a timeout is only logged ("it may or may not have failed"); any failure is only logged; there is **no retry, no queue, no signature, no authentication header** (the only header set is Content-Type). In 17.0 and 18.0 the call is made **inside the transaction** (a later rollback does not cancel it, so a "phantom" event is possible). In 19.0 it is registered `postcommit` and cancelled on rollback ("cancelled due to a rollback"). So 19.0 is at-most-once after commit; 17/18 can emit events for changes that never committed. CONFIRMED by reading `_run_action_webhook` in each version.
  - Plan/hosting dependence of automation rules and webhook actions on Odoo Online vs Standard vs Custom: D8 says nothing about plans for these; it only warns that misconfigured webhooks "may disrupt the Odoo database" and recommends a technical role. UNKNOWN whether Online/Standard allows them. D8 also states code maintenance "is not included in the Standard or Custom pricing plans" for "Execute Code" actions, which is a separate feature.
  - Consequence: a webhook can be at most a **hint to poll sooner**; the poller with overlap and reconciliation remains the source of truth. Because Odoo cannot sign or add auth headers, a ForgeFlow receiver would have to rely on a secret path/token and must never trust the payload content.

### 2.4 Products and inventory

**Model structure** (CONFIRMED 17/18/19):
- `product.template` is the product; `product.product` is the variant (`product_variant_ids` one2many; `product_tmpl_id`). A product with no attributes still has exactly one variant. Variants carry `combination_indices`, `product_template_attribute_value_ids`, `barcode`, `default_code`; `_order = 'default_code, name, id'` (19.0).
- `default_code` ("Internal Reference") is the SKU concept. It exists on both `product.product` (indexed, stored) and `product.template` (19.0: computed + stored from the single variant with an inverse, so it is meaningful on the template only when there is one variant). **Not declared unique** in `product_product.py` (the only variant unique index found is `(product_tmpl_id, combination_indices) WHERE active`). Whether the customer enforces unique SKUs: UNKNOWN. Barcodes are unique per company (`_check_barcode_uniqueness`).
- Name `name` (translated), `description_sale`, `categ_id` (M2O `product.category`), `uom_id` (default unit), `uom_po_id` (purchase unit; present 17/18, not in the 19.0 template field list), `uom_ids` ("Packagings", 19.0 only), `list_price`, `standard_price` (company-dependent; field-level group `base.group_user`), `sale_ok`, `active`, `barcode`, `weight`, `volume`, `company_id`. ForgeFlow must not read prices (CLAUDE.md rule "never invent price"; also reading `list_price`/`standard_price` is out of scope until approved).
- Product type: 17.0 `detailed_type` (`consu`, `service`, `product`="Storable Product") and `type`; 18.0/19.0: `type` is `consu | service | combo` and **`is_storable` (Boolean "Track Inventory") on `product.template`** (stock module) marks storable goods. In 20.0 `is_storable` is declared in `product_template.py` itself. CONFIRMED.
- Attributes and variants: `attribute_line_ids` on the template; values via `product.template.attribute.value`; the technical specifications ForgeFlow cares about (dimensions, material, ratings, certifications) have **no standard field** apart from attributes, `weight`, `volume`, free-text `description*`, or customer-made custom/Studio fields (`x_` prefix). UNKNOWN for this customer.
- Units: quantities are in the product's `uom_id`. UoM conversion on moves is internal; stock fields report in the product's default unit.

**stock.warehouse / stock.location / stock.quant** (CONFIRMED 19.0 source; same shape 17/18):
- `stock.warehouse`: `name`, `code` (<=5 chars), `company_id`, `active`, `partner_id`, `view_location_id` (the root virtual location), `lot_stock_id` (the main stock location), `reception_steps`, `delivery_steps`, input/QC/output/pack locations. Warehouse-scoped quantities use the **`view_location_id` subtree** (see below), not just `lot_stock_id`.
- `stock.location`: `name`, `complete_name`, `usage` (`supplier`, `view`, `internal`, `customer`, `inventory`, `production`, `transit`), `location_id` (parent), `child_ids`, `parent_path`, `company_id`, `warehouse_id` (computed, stored), `active`, `scrap`-related flags. Hierarchy is a tree.
- `stock.quant`: `product_id`, `location_id`, `lot_id`, `package_id`, `owner_id`, `company_id`, `warehouse_id` (related), `quantity` (physical, "in the default unit of measure of the product"), `reserved_quantity` ("reserved on a transfer"), `available_quantity` (computed = `quantity - reserved_quantity`, not stored), `in_date`, `inventory_quantity` (counted), `last_count_date`, `product_uom_id`. Quants can be negative. No explicit "as of" timestamp other than `in_date`; the freshness of a quantity is the time of **our** read (`checked_at` must be ForgeFlow's own timestamp, source = Odoo).

**Exact semantics of the product-level quantity fields** (CONFIRMED from `stock/models/product.py` `_compute_quantities_dict`, 17.0, 18.0, 19.0; field help texts are in the same file). These are **computed, not stored** fields on `product.product` (`compute_sudo=False`, so computed under the caller's ACL and record rules).

| Field | Computation (19.0 code) | Help text (19.0) | 17/18 difference |
|---|---|---|---|
| `qty_available` ("Quantity On Hand") | `sum(stock.quant.quantity)` over quants whose `location_id` is in the context location set (children included). If `to_date` is in the past, computed backwards from done moves. | "Current quantity of products." | same, rounded with `float_round(..., rounding)` instead of `uom.round()` |
| `free_qty` ("Free To Use Quantity") | `qty_available - sum(stock.quant.reserved_quantity)` over the same quants (19.0 additionally subtracts `expired_unreserved_qty` when context `with_expiration` is set) | "Available quantity (computed as Quantity On Hand - reserved quantity)" | 17/18: exactly `qty_available - reserved_quantity` |
| `incoming_qty` | `sum(stock.move.product_qty)` of moves **not done** in states `waiting, confirmed, assigned, partially_available` whose destination is inside the location set and whose source is outside it | "Quantity of planned incoming products." | same |
| `outgoing_qty` | same, for moves whose source is inside the set and destination outside it | "Quantity of planned outgoing products." | same |
| `virtual_available` ("Forecasted Quantity") | `qty_available + incoming_qty - outgoing_qty` (19.0: `- expired_unreserved_qty`) | "Forecast quantity (computed as Quantity On Hand - Outgoing + Incoming)" | 17/18 same formula |

Notes (CONFIRMED unless INFERENCE):
- `free_qty` exists on `product.product` only. On `product.template` only `qty_available`, `virtual_available`, `incoming_qty`, `outgoing_qty` exist (summed over variants). Read `free_qty` on the variant.
- Moves in `draft` state (for example a draft purchase order or an unconfirmed sale) are **not** counted in `incoming_qty` / `outgoing_qty`. Only confirmed/waiting/assigned/partially available moves are. INFERENCE from the state list.
- `incoming_qty` has **no arrival date** at product level. Expected dates are on `stock.move.date`, `stock.picking.scheduled_date`, or purchase order lines. ForgeFlow's InventorySnapshot "expected arrival" is not available from these fields.
- Services return 0 for every quantity field (the compute filters `type != 'service'` and zero-fills). A non-tracked consumable also returns 0 because it has no quants. **0 does not mean "none in stock"**; it can mean "stock not tracked". ForgeFlow must check `is_storable` (18/19) or `detailed_type == 'product'` (17) before reading any quantity as a fact.
- **Context changes the result.** Keys read in `_get_domain_locations` / `_compute_quantities_dict`:
  - `warehouse_id` (18.0, 19.0, 20.0; **`warehouse` in 17.0**), list or int; also `search_warehouse` (19.0).
  - `location` (and `search_location` in 19.0), int/list/name. With both warehouse and location, the location must lie inside the warehouse's `view_location_id` subtree (parent_path match); otherwise the result is empty (17.0 returns a FALSE domain, i.e. zero).
  - With **neither**, the code uses **all warehouses' `view_location_id` of the user's allowed companies** (`self.env.companies`). The field help text says "any Stock Location with 'internal' type", but the code builds the set from warehouse view locations only; internal locations outside any warehouse tree would not be counted. INFERENCE from the code vs the help string.
  - `strict` (exact location only, no children), `lot_id`, `owner_id` / `owners`, `package_id`, `from_date`, `to_date`, `allowed_company_ids`, `with_expiration`.
  - These can all be supplied in the JSON-2 body `context` object (D1: `context` is an object of additional values).
  - Because the fields are computed with `compute_sudo=False`, **record rules apply**: a bot user without the right companies silently sees smaller quantities (rules filter rows) rather than getting an error. INFERENCE.
- Odoo itself, on a sale order line, reads `qty_available`, `free_qty` and `virtual_available` in the context `to_date=<expected date>, warehouse_id=<warehouse>` (S8 `_read_qties`) and shows them as `qty_available_today`, `free_qty_today`, `virtual_available_at_date`. So Odoo has **three** per-date/warehouse figures and none is named "available to promise".

**Mapping to ForgeFlow's concepts**

| ForgeFlow (`02-domain-model.md`) | Odoo equivalent | Fit |
|---|---|---|
| `on_hand_quantity` | `qty_available` (product-level, per context) or `sum(stock.quant.quantity)` (per location) | Direct. Per-location detail is available from quants. |
| `reserved_quantity` | `sum(stock.quant.reserved_quantity)`; at product level it is a **derived value**, `qty_available - free_qty` (19.0 caveat: expiry term) | Available, but only as a difference at product level, or as a quant-level field. |
| `available_to_promise_quantity` | **No Odoo field with this name or meaning.** Candidates: `free_qty`, `virtual_available`, `free_qty_today`/`virtual_available_at_date` | Must be a ForgeFlow-defined formula, pending business approval. |
| `incoming_quantity` | `incoming_qty` (confirmed, not-done inbound moves) | Quantity only; no ETA at this level. |
| `checked_at` / `valid_until` | none | ForgeFlow's own read timestamp; Odoo supplies no data timestamp. |
| warehouse/location | `stock.warehouse`, `stock.location` via context | Must be passed explicitly, otherwise "all warehouses of the user's companies". |

**Is `free_qty` a safe "available to promise"? No.** Reasoning (INFERENCE from the confirmed formula):
1. `free_qty` = on hand minus **reserved** quantity only. A confirmed sales order whose delivery has not (yet) reserved stock still shows as an `outgoing_qty` move but does **not** reduce `free_qty`. With the reservation methods "Manually" or "Before scheduled date" (D9, `reservation_methods.rst`) the stock stays "free" while already committed to a confirmed order. So `free_qty` can **overstate** what can be promised.
2. `free_qty` ignores incoming stock entirely, so it can **understate** a future promise, and it carries no date.
3. `virtual_available` counts open demand but also adds incoming moves with no regard to arrival date or reliability, and it is not date-aware unless `to_date` is passed.
4. Reserved quantities include internal transfers, manufacturing component reservations and other operations, not just customer demand, and quants can be negative or held in non-sellable locations inside the warehouse tree.
5. D9 (docs forecast report) labels "Outgoing" as "quantities reserved for sales orders or other outgoing operations"; the code defines it as all not-done outgoing moves (reserved or not). The docs wording is looser than the code.
A conservative candidate (for the business to approve, not a given): `max(0, min(free_qty, qty_available - outgoing_qty))` evaluated per warehouse, with incoming excluded. This is a proposal, labelled ASSUMPTION until approved (see section 5, question 6).

### 2.5 Access control

CONFIRMED from `ir.model.access.csv` and `ir.rule` data, 19.0 (17.0/18.0 stock and CRM ACL lines checked: same grants):

| Model | Who can read by default | Write by default |
|---|---|---|
| `crm.lead` | `sales_team.group_sale_salesman` ("User: Own Documents Only") and up | salesman: read, write, create (no unlink); manager: all |
| `crm.stage` | every internal user (`base.group_user`) | managers only |
| `crm.team`, `crm.team.member` | internal users (read) | managers |
| `res.partner` | internal users (read) via base; CRM adds create/write for salesmen | |
| `product.template`, `product.product`, `product.category`, `product.attribute*` | internal users (`base.group_user`) read | `group_product_manager` |
| `stock.quant` | **all internal users read** (`access_stock_quant_all`, 1,0,0,0); `stock.group_stock_user` additionally has create/write | |
| `stock.warehouse`, `stock.location` | all internal users read | stock managers |
| `stock.move`, `stock.picking` | only `stock.group_stock_user` and up | stock user: read/write/create (picking: also unlink) |
| `mail.message` | `base.group_user` has create/read/write/unlink ACL, narrowed by `_check_access` | |
| `mail.activity` | `base.group_user` has all four ACL bits; a record rule limits **write/unlink** to assigned/creator; **read** is governed by `_check_access` ("access rule AND (assigned to user OR read rights on related documents)") | |

Record rules (CONFIRMED `crm_security.xml`): `Personal Leads` (salesman group): `['|',('user_id','=',user.id),('user_id','=',False)]`; `All Leads` (`group_sale_salesman_all_leads`, "User: All Documents"): `[(1,'=',1)]`; `CRM Lead Multi-Company`: `company_id in company_ids + [False]`. Partner multi-company rule: `partner_share = False or company_id parent_of company_ids or company_id = False`. Stock rules: warehouse/location/move multi-company by `company_ids`.

Implications:
1. **Odoo ships no read-only CRM role.** The lowest CRM group already has write and create ACL on `crm.lead`. To see all leads the user needs "User: All Documents", which still has write. A genuinely read-only integration identity therefore needs a **custom group with read-only ACL lines** (and a custom or global rule) on `crm.lead`, `mail.activity`, `mail.message` where possible, created by the customer admin. Feasibility on Odoo Online (no custom modules) is UNKNOWN.
2. The bot is an **internal user** (`base.group_user`), which by default already carries create/read/write/unlink ACL bits on `mail.message` and `mail.activity` (narrowed by `_check_access`), and read on products, quants, warehouses and locations. Whether an API-only user consumes a paid user licence: UNKNOWN (billing question).
3. Reading `stock.move` / `stock.picking` (needed for expected dates, section 2.4) requires the Inventory "User" group, which carries **write/create** (and for pickings, unlink). That is an elevated permission for a read-only need. ForgeFlow should not request it in Phase 1 unless ETA data is approved.
4. **Because JSON-2 exposes every public method (S1) and the ACL cannot express "read only", the allowlist must live in ForgeFlow's adapter**: fixed model list, fixed method list (`search_read`, `read`, `search_count`, `fields_get`, `search`, `context_get`, and `GET /web/version`), argument validation, no passthrough. Also keep the key out of the AI tool surface.
5. Minimal read set for scope "CRM + product + stock read only": `crm.lead`, `crm.stage`, `crm.team`, `res.users` (id/name only, needed to resolve `user_id` display names; read ACL for internal users is UNKNOWN here), `res.partner`, `mail.activity`, `mail.message` (+ `mail.message.subtype`, `mail.tracking.value` for stage history; ACL for tracking value UNKNOWN), `utm.source/medium/campaign` (read, internal users have some write bits by default), `product.template`, `product.product`, `product.category`, `uom.uom`, `product.template.attribute.*`, `stock.warehouse`, `stock.location`, `stock.quant`. No access to `sale.order`, `account.*`, `purchase.*`.
6. Visible-company scoping: set the bot user's allowed companies to exactly the relevant company(ies); otherwise leads/stock of other companies are either invisible or (if the user is given all companies) aggregated into `qty_available`.

### 2.6 Safe local test strategy (documentation only; nothing was run)

| Option | Versions | What is needed | Verdict |
|---|---|---|---|
| **Official Docker image + PostgreSQL** (Community) | Official tags `20.0` (also `latest`), `19.0`, `18.0` (docker-library list read 2026-11-27); **no `17.0` tag** in the list | Docker, a PostgreSQL container named `db` (hub example: Postgres 15, `POSTGRES_USER=odoo`, `POSTGRES_PASSWORD=odoo`, `POSTGRES_DB=postgres`), Odoo on port 8069; env `HOST`/`PORT`/`USER`/`PASSWORD` (D11). Hub states "there is no official Odoo Enterprise Docker image". | **Recommended.** Everything is local, synthetic, disposable. Modules needed (`crm`, `stock`, `website_crm`, `sale_crm`, `sale_stock`, `base_automation`) are all in the Community repo (CONFIRMED present in github.com/odoo/odoo `addons/`). |
| Demo data | n/a | D10: `--without-demo`: "don't install demo data ... this is the default" (19.0 CLI docs). Demo data is chosen when creating a database (database-manager `demo` input; `create_database(... demo ...)` in D1 migration section). | Demo data is Odoo's own fictional data and acceptable, but small and untypical of a manufacturer. Prefer a purpose-built synthetic seed created through the local API. |
| Odoo Online free trial | current SaaS | A real account and registration (personal details) | **Do not use** for this project: requires an account and data entry; external API on trial is plan-gated (UNKNOWN). Violates the "no accounts" posture of Phase 0. |
| Shared demo `demo.odoo.com` | current | none | D6: "each database is only available for a few hours"; shared; no durable state; API access UNKNOWN. Fine for eyeballing the UI; not for tests. |
| Runbot (runbot.odoo.com) | master, 20.0, saas-19.x, 19.0, 18.0, 17.0, 16.0 branches; builds "With demo" / "No demo" (D12) | a browser | Public CI builds: whether an external user can log in and for how long, and whether data is public/reset: UNKNOWN. Treat as public and ephemeral; never place anything real. Not a CI dependency. |
| Duplicate of the customer's database ("for testing purposes", D6; `neutralize_database` in D1) | customer's own | customer admin | **Contains real customer PII.** Only with explicit authorisation and the data-handling plan; contradicts the "synthetic data by default" rule. Prefer asking for `fields_get` schema output instead of data. |

Version matrix to support, based on D5 and the customer's real version (UNKNOWN today): primary 19.0 (JSON-2), and if the customer is on 18.0 or 17.0 the same adapter interface over XML-RPC/JSON-RPC. Because 17.0 has no official Docker tag, testing a 17.0 customer needs a build from source (github.com/odoo/odoo branch 17.0) or a community image; effort and safety of that: ASSUMPTION.

**What a contract-test / mock adapter should replicate** (derived from CONFIRMED behaviour above unless noted):
1. Transport: `POST /json/2/<model>/<method>`, bearer key, optional `X-Odoo-Database`, body = named args + `ids` + `context`; `GET /web/version` returns `{"version_info":[19,0,0,"final",0,""],"version":"19.0"}` (D1). XML-RPC variant for 17/18: `common.authenticate(db, login, key, {})` then `object.execute_kw(db, uid, key, model, method, args, kwargs)`.
2. Errors: 401 `Invalid apikey` with the `{name,message,arguments,context,debug}` envelope; 404 for unknown model or method; 422 for bad arguments or `ids` on an `@api.model` method; 403/AccessError for ACL denial (ASSUMPTION on the exact status code for ACL errors). `debug` contains a traceback: the adapter must **strip it** before logging (contract rule from `05-integrations.md`: no sensitive payload in errors).
3. Empty values: unset Char/Many2one/Date come back as `false`, not `null` (ASSUMPTION: long-standing ORM behaviour, not re-verified in this pass). Many2one as `[id, display_name]` by default; with `load: null` as a plain id (ASSUMPTION; the migration example in D1 passes `"load": None`).
4. Datetimes as naive UTC strings `YYYY-MM-DD HH:MM:SS` with no microseconds (CONFIRMED, S10); selection as the key string; `Html` as an HTML string; floats as JSON numbers.
5. Search semantics: archived excluded unless `active_test: false`; default order is the model `_order` unless `order` is given; `limit`/`offset`; a deleted record simply stops appearing; merged tail leads vanish while their messages/activities re-point to the head lead.
6. `write_date` cursor behaviour including **late-committing rows with older `write_date`** (a test fixture must include one) and same-second collisions.
7. Stock fields: computed per context; `warehouse_id` (18+/19) vs `warehouse` (17); 0 for non-storable; `free_qty` only on variants; location/warehouse mismatch gives 0; negative quants possible.
8. Webhook receiver (if ever built): payload `{_model,_id,_action,...fields}`, no signature, no retry, possible loss, possible duplicates/phantom events in 17/18.
9. Version drift: fields present or absent by version (`mobile`, `title`, `kanban_state`, `won_status`, `request_partner_id`, `feedback`, `team_id` vs `team_ids` on stages, `is_storable` vs `detailed_type`, `uom_po_id`, `uom_ids`). The adapter should call `fields_get` at startup and compare against its contract rather than assume.

---

## 3. Differences between the ForgeFlow documents and Odoo reality

| # | ForgeFlow statement | Odoo reality | Severity |
|---|---|---|---|
| 1 | `05-integrations.md` and `10-...worksheet` C: "The Odoo documentation for version 19 describes the External JSON-2 API, notes that older external RPC interfaces are deprecated on its published migration path, and states that external API access is plan-dependent." | Accurate. Add: the plan note is **also in the 17.0 and 18.0 docs** ("Custom" plan only), JSON-2 does **not exist before 19.0**, and the removal date is Odoo 22 (fall 2028) / Online 21.1; the master docs say the `db` service is already removed in 20. The worksheet should ask the version first because it decides the protocol. | Low (incomplete) |
| 2 | `05-integrations.md`: "Do not assume XML-RPC, JSON-RPC or JSON-2 availability." | Correct and necessary: JSON-2 is 19.0+, RPC is deprecated but present through 20. | None |
| 3 | `02-domain-model.md` InventorySnapshot has `available_to_promise_quantity` "only when supplied or computable from an agreed authoritative formula". | Odoo never supplies an ATP field. It will always be a ForgeFlow formula. `free_qty` is not a safe ATP (section 2.4). The "if source supplies it" branch is effectively dead for Odoo. | Medium |
| 4 | `05-integrations.md` Inventory adapter: "reserved/allocated quantity" as a readable input; "If reserved quantity is unavailable, mark available quantity as unknown". | Reserved quantity exists at **quant level** (`reserved_quantity`) and as a product-level **derived** figure (`qty_available - free_qty`). It is readable with the default internal-user ACL. Reserved does not equal committed demand (unreserved confirmed orders are not in it). | Medium |
| 5 | `04-workflows.md` D step 1: "Retrieve a fresh read-only snapshot for the candidate SKU/variant and relevant warehouse/location." | The warehouse/location must be passed as context (`warehouse_id`; `warehouse` in 17); omitted, the figure aggregates **all** warehouses of the user's companies. Non-storable and service products return 0 and must not be read as "out of stock". | High |
| 6 | `02-domain-model.md` Lead `company_id` and Company/Contact "Company has many Contacts". | Odoo `crm.lead.company_id` is the **multi-company tenant**. The customer company is `partner_id.commercial_partner_id` or the free-text `partner_name`. Company and contact are the **same model** `res.partner` (`is_company`, `parent_id`, `type`). Naming collision risk. | Medium |
| 7 | `02-domain-model.md` Lead `owner_id`, `status`, `priority`. | Owner is `user_id` (`res.users`, not a partner); status derives from `stage_id` (per-team, customer-defined), `is_won`, `active`, `probability` (and `won_status` from 19); priority is the 4-value selection `'0'..'3'`. A lost lead is **archived** and hidden by default. | Medium |
| 8 | `02-domain-model.md` LeadActivity: "due date, status and completion timestamp". | `mail.activity` rows are **deleted on completion in 17/18** (unless `keep_done`) and archived with `date_done` in 19+. Completed history on 17/18 exists only as chatter messages. | Medium |
| 9 | `04-workflows.md` A: idempotency on `(source_system, source_record_id)`. | Valid while the id lives, but **merged lead ids are deleted** and their messages/activities are moved; hard deletions are undetectable by `write_date`. Needs reconciliation. | Medium |
| 10 | `05-integrations.md`: "webhook/event options" (discovery) and adapter `fetch_changed_leads(cursor, limit)`. | Odoo can send webhooks via automation rules, but with **no retry, 1-second timeout, no signature** and (17/18) possible emission before commit. `write_date` cursors need an overlap window because of transaction-start timestamps and second-precision JSON. | High |
| 11 | `05-integrations.md` "Use a dedicated integration identity with least privilege." | Right goal, but Odoo has no read-only CRM role and the lowest CRM group can write; `/json/2` exposes all public methods. Read-only has to be enforced by ForgeFlow's allowlist **and** by a custom ACL group the customer admin creates. | High |
| 12 | `05-integrations.md` error category `rate_limited`: "retry only according to provider guidance". | Odoo documents no rate limit and no `Retry-After` convention. That category will only be produced by an intermediary. | Low |
| 13 | `02-domain-model.md` Contact "Consent and suppression state must be explicit". | Odoo has email blacklisting (`mail.thread.blacklist`: `partner_is_blacklisted`, `email_normalized`, `email_state`) but no consent record or source attribution in the CRM/partner source files read. Consent must come from elsewhere. | Medium |
| 14 | Worksheet D: "Meaning of on-hand", "Is available-to-promise supplied or calculated?" | Answerable now from the code: on-hand is quant `quantity` summed in context; ATP is not supplied; only the customer's reservation method, warehouse tree and incoming policy remain open. | Low (resolve in discovery) |

---

## 4. Field-mapping table (input to the adapter contract)

"Req" = needed in the first read-only slice. All are read-only. `[id,name]` = Many2one default read form. Version column shows differences between 17/18/19. Everything marked "untrusted" must be treated as data, never instructions (CLAUDE.md). Fields named "(optional)" can be omitted if the customer approves a smaller scope.

**crm.lead** (cursor: `write_date asc, id asc`; context `active_test:false`)

| Odoo field | Type | Req | Notes |
|---|---|---|---|
| `id` | int | yes | stable source id; vanishes on merge/delete |
| `write_date`, `create_date` | datetime (UTC, 1 s) | yes | cursor and provenance; see 2.3 |
| `active` | bool | yes | false = archived or lost |
| `type` | sel lead/opportunity | yes | may only ever be `opportunity` |
| `name` | char | yes | untrusted |
| `stage_id` | m2o crm.stage | yes | resolve via crm.stage |
| `probability` | float | yes | 0 with `active=false` means lost |
| `won_status` | sel won/lost/pending | 19+ only | else derive |
| `priority` | sel '0'-'3' | yes | |
| `user_id` | m2o res.users | yes | owner |
| `team_id` | m2o crm.team | yes | |
| `company_id` | m2o res.company | yes | tenant, not customer |
| `partner_id` | m2o res.partner | yes | may be empty on raw leads |
| `partner_name`, `contact_name`, `function` | char | yes | untrusted, free text |
| `email_from`, `email_normalized`, `phone` | char | yes | PII; mirrors partner (INFERENCE) |
| `mobile` | char | 17/18 only | absent in 19 |
| `street, zip, city, state_id, country_id` | char/m2o | optional | delivery region hint |
| `description` | html | yes | untrusted; website custom fields land here |
| `source_id`, `medium_id`, `campaign_id` | m2o utm.* | yes | channel provenance |
| `tag_ids` | m2m | optional | |
| `date_open`, `date_last_stage_update`, `date_closed`, `date_deadline`, `expected_revenue` | datetime/date/monetary | optional | `expected_revenue` is financial: confirm scope |
| `lost_reason_id` | m2o | optional | |
| `lead_properties` | properties | optional | customer-defined custom data |
| `x_*` / `x_studio_*` | any | unknown | customer custom fields; discover with `fields_get` |

**crm.stage**: `id, name, sequence, is_won, fold, team_id (17/18) | team_ids (19), write_date`. **crm.team**: `id, name, active, user_id (leader)` plus `use_leads` if present (UNKNOWN field name per version: verify with `fields_get`).

**res.partner** (customer; read by id from `partner_id`): `id, write_date, name, is_company, parent_id, commercial_partner_id, type, email, phone, mobile (17/18), function, vat, ref, street, zip, city, state_id, country_id, lang, user_id, category_id, active, company_id`. PII; `vat` optional.

**mail.activity** (cursor `write_date`; `active_test:false` in 19): `id, res_model ('crm.lead'), res_id, activity_type_id, summary, note (untrusted html), date_deadline, date_done (19), user_id, state, active, create_date, write_date, create_uid`.

**mail.message** (cursor `id` plus `write_date`): `id, model ('crm.lead'), res_id, message_type, subtype_id, is_internal, date, author_id, email_from, subject, body (untrusted html), attachment_ids (names only), tracking_value_ids (stage history), parent_id, message_id`. Attachment binary content is out of scope.

**product.product** (variant; cursor `write_date`): `id, write_date, product_tmpl_id, default_code, barcode, active, display_name, product_template_attribute_value_ids, combination_indices, weight, volume`. 
**product.template**: `id, write_date, name, description_sale, categ_id, uom_id, type, is_storable (18/19) | detailed_type (17), sale_ok, active, company_id, attribute_line_ids, product_variant_ids`. Price fields (`list_price`, `standard_price`) deliberately excluded pending approval.
**product.category**: `id, name, complete_name, parent_id`. **uom.uom**: `id, name, category_id, factor, rounding` (exact fields to verify; ASSUMPTION).

**stock.warehouse**: `id, name, code, company_id, active, view_location_id, lot_stock_id`. **stock.location**: `id, complete_name, usage, location_id, parent_path, warehouse_id, company_id, active`.

**stock.quant** (per product/location detail): `id, product_id, location_id, warehouse_id, lot_id, quantity, reserved_quantity, available_quantity (computed), in_date, company_id, product_uom_id`.

**Product quantities** (computed on `product.product` with explicit `context={"warehouse_id": [W] (17: "warehouse"), "allowed_company_ids": [C], optional "to_date"}`): `qty_available, free_qty, incoming_qty, outgoing_qty, virtual_available`. Store all five raw, plus the context used, ForgeFlow `checked_at`, source `odoo`, and `is_storable`/type, so any ATP formula can be recomputed later.

---

## 5. Discovery questions for the real Odoo administrator (ranked)

1. **Exact version and build, and deployment** (Online with saas minor, Odoo.sh, or self-hosted; Community or Enterprise). Why: JSON-2 exists only on 19.0+; 17/18 mean XML-RPC/JSON-RPC and a different adapter transport; field sets differ by version (`mobile`, `won_status`, activity completion behaviour).
2. **Is External API access contractually included** (plan name: One App Free / Standard / Custom; or self-hosted licence terms)? Why: docs restrict API data access to "Custom" plans; without it the whole integration route is blocked.
3. **Can the admin create a dedicated, API-only integration user, and a custom read-only security group** (ACL read-only on `crm.lead`, `mail.activity`, `mail.message`, plus record rule "all leads")? On Online without custom modules, is this possible through the UI? Does an API-only user cost a paid seat? Why: Odoo has no read-only CRM role; the safety rule "no side-effects" depends on this plus ForgeFlow's allowlist.
4. **Which Odoo apps and customisations are installed**: CRM leads (`crm.group_use_lead` on/off), Sales, Inventory, Purchase, Manufacturing, website forms, Studio/custom `x_` fields, custom stages per team, custom modules. Why: determines which models exist and what a lead looks like (lead vs opportunity only).
5. **How do enquiries arrive and what does the website form contain?** Which custom form fields exist, what ends up in `description`, are attachments uploaded, which team/user defaults, which UTM sources? Why: the product requirement is mostly free text in `description`; Workflow B depends on it.
6. **Stock authority and the meaning of availability**: is Odoo Inventory authoritative; warehouses and location tree; reservation method on delivery operation types (At Confirmation / Manually / Before scheduled date); are confirmed-but-unreserved orders common; are inter-warehouse transfers, manufacturing orders and negative stock in use; what formula does the business accept as "available to promise" (`free_qty`, `qty_available - outgoing_qty`, a per-date `virtual_available`)? Who verifies by hand? Why: `free_qty` can overstate; the choice is a business rule, not a technical one.
7. **SKU and variant structure**: is `default_code` unique and populated on every sellable product; do variants/attributes carry the technical specifications (dimensions, material, rating, certification) or are they free text or custom fields; units of measure and conversions; storable vs consumable flags. Why: product matching and quantity correctness.
8. **Incoming stock**: is `incoming_qty` (confirmed receipts/MOs) trusted; where are expected arrival dates held; are RFQs in draft? Why: no ETA at product level; reading `stock.move` needs a write-capable Inventory group.
9. **Lead lifecycle behaviours**: how are leads marked lost (archived), are leads merged or deleted routinely, are duplicates created by the website, how long can a transaction run (cron, imports), and is there a changelog of deletions? Why: sync completeness (overlap window, reconciliation, idempotency on merge).
10. **Multi-company**: how many companies, which one(s) own the leads and stock; what companies will the bot user be allowed. Why: record rules silently filter quantities and leads.
11. **Rate limits and load**: any proxy or hosting limits, maintenance windows, allowed polling frequency, size of the lead/product/quant tables. Why: no documented limits; avoid impacting production.
12. **Webhooks**: are automation rules and webhook actions allowed on their plan, and would they accept a "poll hint" only? Why: webhooks are unreliable and unsigned; optional.
13. **Test environment**: is there a neutralised staging/test database (duplicate "for testing purposes"), and may the admin export schema only (`fields_get`) rather than data? Why: real customer data must not enter fixtures.
14. **Consent and suppression source** (Odoo blacklist only, or another system); who owns it. Why: CRM source has blacklist but no consent record.
15. **Data protection**: PII classification of lead/partner/chatter data, retention, region/hosting constraints, API key rotation process (3-month maximum key lifetime in 19.0). Why: key lifecycle and `05`/`06` security requirements.

---

## 6. Recommendation

All items here are **RECOMMENDATION** (design advice for the ADR), not facts.

### 6.1 Adapter approach

1. **One `OdooAdapter` port, two transports behind it.** Primary: JSON-2 (`/json/2`, bearer key) when `GET /web/version` reports 19.0+. Secondary, only built if discovery shows 17.0 or 18.0: XML-RPC `execute_kw` (and no JSON-RPC unless required) behind the same port. Do not write JSON-RPC and XML-RPC both. Keep the domain models free of Odoo names, as `05-integrations.md` already requires.
2. **Strict allowlist inside the adapter**: models (section 4 only), methods (`search_read`, `read`, `search_count`, `fields_get`, `context_get`, plus the version endpoint), argument shape validation, response size limits. Never expose a generic "call model/method" to the AI layer (matches the CLAUDE.md rule). Because Odoo itself cannot enforce read-only, also ask the customer admin for the custom read-only group (question 3) and, where self-hosted, optionally a reverse-proxy rule that only allows the allowlisted paths and methods (defence in depth).
3. **Schema guard at startup**: call `fields_get` for each allowlisted model; compare to the contract (section 4); degrade or stop on drift (missing `mobile`, `won_status`, etc.) and record the version in `source_system` metadata.
4. **Polling as the source of truth**: keyset by `write_date, id` with an overlap window, `>=` on the second-truncated cursor, dedupe by `(id, write_date, hash)`, explicit `order`, `active_test:false`; separate cursors for `mail.message` and `mail.activity`; scheduled id reconciliation to detect deletions and merges; explicit `merged_or_deleted` outcome rather than `not_found`. Webhooks, if the customer agrees, are an optional hint to poll sooner only; never a source of truth and never trusted for content.
5. **Inventory reads**: per candidate variant and per approved warehouse, read the five product quantity fields with an explicit `warehouse_id` (17: `warehouse`) and `allowed_company_ids` context, plus `stock.quant` rows for per-location detail. Persist raw values and context. Treat non-storable products, missing warehouse, and any ACL/company mismatch as `unknown`, never `0`. Label `available_to_promise` as `unknown` until the business approves a formula; implement the formula in application code with the formula id stored on each snapshot. A conservative starting candidate for discussion: `max(0, min(free_qty, qty_available - outgoing_qty))`, never including incoming stock.
6. **Do not request** `stock.move`/`stock.picking` access, price fields, or `sale.order` access in Phase 1.
7. **Key handling**: dedicated bot user, one key per environment, expiry at most 3 months (19.0), rotation runbook, keys only in the secret store; log redaction of `Authorization` and the Odoo `debug` traceback field.

### 6.2 Test-instance approach

1. **Local official Docker image (Community) of the same major version as the customer**, with PostgreSQL, created empty (no demo data by default per D10) and seeded by a ForgeFlow-owned synthetic seed script that calls the local API only (leads from a simulated website form, merged leads, archived/lost leads, activities done/undone, products with variants and SKUs, multi-warehouse stock with reservations, unreserved confirmed orders, negative quant, non-storable product). Database neutralisation is not needed because it is local and synthetic.
2. **Two test layers**: (a) fast contract tests in CI against a mock server that replays recorded, scrubbed responses (replicating the items in 2.6), including the late-commit/same-second cursor traps and merge/delete behaviours; (b) an opt-in "live local" suite run against the Docker instance, never against any customer system. Add one fixture set per supported version (19.0 mandatory; 18.0/17.0 only if the customer uses them).
3. **Do not use** Odoo Online trial accounts, shared demo, Runbot or a customer database duplicate for automated tests. A customer duplicate is only for a human-supervised, explicitly authorised schema check, and only `fields_get` output should leave it.

### 6.3 Trade-offs

| Choice | Benefit | Cost / risk |
|---|---|---|
| JSON-2 primary | Supported long-term (RPC removal scheduled 2028); simple REST/JSON, named args, easy to mock | Only 19.0+; if the customer is on 18/17 a second transport is needed |
| Add XML-RPC fallback | Covers 17/18 customers | More code and tests; deprecated; removal schedule means rework by Odoo 22 |
| Poll-first, webhook-optional | Correct under Odoo's no-retry/unsigned webhooks | Latency and load; needs overlap and reconciliation logic |
| Overlap window + dedupe | Avoids missed late-committing rows | Re-processing cost; needs idempotent ingestion (already a ForgeFlow principle) |
| Custom read-only ACL group | Real least privilege | Admin effort; may be impossible on Online; needs customer change approval |
| Allowlist in adapter only (if no custom group) | Works anywhere | Relies on ForgeFlow code; bot key could still call write methods if leaked, so key custody is critical |
| Conservative ATP candidate | Avoids over-promising | May understate availability; needs business sign-off; still not a reservation |
| Local Community Docker | Safe, free, reproducible, matches CLAUDE.md | Enterprise-only features and Online SaaS minors (19.1 to 19.4) are not reproduced; Studio fields absent; 17.0 has no official image |
| Recorded fixtures | Fast, deterministic CI | Can drift from real Odoo; mitigate with the schema guard and the live-local suite |

---

## 7. Open points that could not be verified (consolidated)

- Any documented Odoo rate limit or maximum `limit` for the external API (none found).
- Whether Odoo Online / Standard plans can create automation-rule webhooks, and whether a custom ACL group can be created on Odoo Online.
- Whether self-hosted Community is commercially entitled to the external API (the plan text addresses pricing plans).
- Whether an API-only user consumes a paid seat.
- Whether chatter notes and activities bump `crm.lead.write_date` (INFERENCE only).
- Exact HTTP status for ACL errors on JSON-2 (403 expected, not verified), and the exact `false` vs `null` and Many2one formats under `load: null` (ASSUMPTION).
- Whether `mobile` exists in 19.0 through another module.
- Read ACL of `res.users`, `mail.tracking.value` for a minimal user.
- Release behaviour and rendering of the 17.0 doc page for deprecation (none found), and the precise Online date for the db-service removal (published text inconsistent).
- Runbot login/data policy; official free-trial API availability.
