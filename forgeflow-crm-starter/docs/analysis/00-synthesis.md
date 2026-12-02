# ForgeFlow — Phase 0 analysis: hub synthesis

Written by the hub (main session), 2026-11-27, from the six spoke reports in this folder. Nothing here is a decision. Everything marked RECOMMENDATION is waiting for the user.

Label key: **CONFIRMED** = checked by the hub against a source (file, command output, official URL); **SPOKE-CLAIM** = a spoke said so and the hub has not re-checked it; **RECOMMENDATION**; **UNKNOWN**.

## 1. What was produced

| File | Lines | Hub check |
|---|---|---|
| A1-doc-consistency-audit.md | 226 | 41 findings. Spot-checked A1-04, A1-06, A1-09 against the source docs: all hold |
| A2-odoo-integration-research.md | 422 | Re-fetched the official 19.0 page: JSON-2 "New in version 19.0", "only available on Custom Odoo pricing plans", RPC endpoints "scheduled for removal in Odoo 22 (fall 2028)": all three CONFIRMED. `free_qty` semantics: SPOKE-CLAIM (the docs page the hub fetched did not contain the stock fields) |
| A3-domain-and-data-model-draft.md | 1,595 | Structure checked, 8 Mermaid blocks, NOT rendered. The "17 Phase 1 tables" figure is a SPOKE-CLAIM |
| A4-security-threat-model.md | 812 | 56 threats counted. Approval-binding and tool-argument gaps CONFIRMED against docs 06 and 07 |
| A5-ai-contracts-and-evaluation-plan.md | 1,040 | The SDLC ICA client has no tool/JSON-mode code: CONFIRMED by grep of `llm/` and `llm/providers/`. Whether ICA itself supports them is UNKNOWN |
| A6-delivery-process-and-step-plan.md | 606 | Port clash, no Docker/PostgreSQL, status mismatch: all three CONFIRMED |

## 2. The findings that matter most (where several spokes agree)

1. **The model must not set recipients, due dates or record IDs.** `docs/07` lists `create_internal_followup_task(lead_id, due_at, reason)`, and a recipient proposal in the draft output. A1, A3 and A4 each flagged this on their own; A5's answer is the structural fix: in Phases 4 to 5 the application gathers facts and the model returns JSON only, with no model-facing tools. CONFIRMED against `docs/07` line 49.
2. **"Approval binds to a version or content hash" is under-specified** (A1-11, A3 §3.6, A4 §3). The approval must also bind recipient, subject, attachments, and the inventory snapshot IDs used, and say what is rechecked at send time. The docs disagree on when stock is rechecked (06 "before approval", 04 "before send", 01 "immediately before sending").
3. **Two sentences in the pack weaken a safety rule.** `README.md` line 19 allows an "explicitly approved deterministic business workflow" as an alternative to a human; `CLAUDE.md` says "deterministic rules and/or a human" may confirm technical fit. Both conflict with the strict reading in `docs/00` and `docs/06`. CONFIRMED (README line 19). Proposed fix: one reviewed edit before Phase 1 planning. The hub has NOT edited these files.
4. **State machines are mixed.** `docs/02` and `docs/04` put lead, draft, send and inventory states in one lifecycle while saying "do not conflate" (A1-01, A3). A3 provides the split.
5. **Odoo facts that change the design (A2, official docs):**
   - JSON-2 exists only from Odoo 19.0; 17 and 18 have only XML-RPC/JSON-RPC, scheduled for removal in Odoo 22.
   - External API access is a Custom-plan feature (the 19.0 docs say so). Entitlement is therefore a real blocker to check first.
   - Odoo has no read-only CRM role, so read-only has to come from a customer-made access group plus a strict allowlist in the adapter.
   - Odoo has no available-to-promise field. SPOKE-CLAIM: `free_qty` is on hand minus reserved only, so it is not safe to call ATP.
   - SPOKE-CLAIM: merged leads are deleted, so the planned idempotency key `(source_system, source_record_id)` is not enough on its own. A3's two-level key (record plus revision) addresses this.
6. **Roadmap order.** A1 recommends: structured requirements need a producer before Phase 3, and auth plus audit belong in Phase 1 because they are costly to retrofit. A5 recommends Product Candidate and Follow-up start as rules, and no coordinator/sub-agent design before Phase 6. These agree, and neither re-orders the roadmap's AI phases much; they pull a manual structured-requirement entry, auth, audit and consent data into Phase 1.
7. **Cheap now, expensive later (A3 and A4 agree):** provenance, an append-only audit table, UTC timestamps, an explicit "unknown" state for quantities, versioned immutable drafts, and a consent/suppression table. A3 keeps these in the Phase 1 subset.

## 3. Conflicts between spokes, and how the hub proposes to resolve them

| # | Conflict | Proposed resolution (RECOMMENDATION) |
|---|---|---|
| C1 | **Approval lifetime.** A1: expires after ~30 min. A4: TTL 4 business hours. A3: no expiry beyond facts freshness | Make it one configurable policy value with a labelled synthetic placeholder. Decide the number with the owner, not now |
| C2 | **Stale stock.** A1: hard block. A3: may be displayed with a warning, never cited in a draft. A4: hard block at send | Compatible if split by purpose: display = warning allowed; cite in a draft or approve/send = hard block. Needs the user's confirmation |
| C3 | **Database and Docker.** A3: PostgreSQL if Docker acceptable, else SQLite. A6: SQLite for Phases 1 to 2. A2: local Docker Odoo for tests. Docker and PostgreSQL are NOT installed (CONFIRMED) | SQLite for Phases 1 to 2 behind portable-SQL rules. Defer the local Odoo test instance to Phase 2 planning, and make installing Docker an explicit user decision then |
| C4 | **Where ForgeFlow lives.** A6: private repo. A5: assume the lab repo may be public | Both point the same way: a private repo, separate from the lab repo, as was done for the SDLC Workbench. User decision |
| C5 | **Draft composer.** A5: template-first ("render, don't generate"). The starter reads as LLM-first | Present as a learning-vs-safety choice. Contracts support both. User decision |
| C6 | **Manual structured-requirement entry in Phase 1.** A1 asks for it (A1-04). A6's slices S01 to S12 create the requirement table only as an "empty shell" in P1-S02 and have no slice to enter or edit one. CONFIRMED by the hub in A6 §6 | Real gap. Phase 3 matching needs structured requirements and nothing before Phase 4 produces them. Add a slice (for example P1-S09b, manual structured-requirement entry and edit, with evidence kind "stated by sales rep") or accept the gap knowingly. Part of question 8 |
| C7 | **Consent.** `docs/02` has `Lead.consent_status`; A3 replaces it with append-only consent/suppression records, A4 wants one authority on the Contact | Compatible. Adopt A3's model. Needs the user's agreement because it departs from `docs/02` |
| C8 | **Ports.** A6 proposes 8100/5280 because ClearFrame (launcher config) and the SDLC Workbench both claim 8090/5270 | Use A6's. The existing clash is outside ForgeFlow's scope; noted only |

## 4. What is still unknown and cannot be answered from here

- Whether any real Odoo, business or sales team exists behind this study (A1 Q1, A6 Q2). Everything below depends on it.
- The Odoo version, hosting, plan and API entitlement; webhook availability; rate limits (A2: not documented).
- Whether the SDLC Workbench repo is private now (its own `CLAUDE.md` still says "public"; the git remote is `ParagJn/sdlc-workbench`; visibility not checked). Whether the lab repo is public.
- What "CCAR-F" means (A1). The hub does not need it to proceed.
- How ICA behaves for tool calling and JSON mode (A5 offers a one-call opt-in check; not run).
- Whether the Mermaid diagrams in A3 render.

## 5. Questions for the user — merged and ranked

Each has a default so work can proceed if you answer "all defaults", as you did in the SDLC Workbench.

**Gate questions (needed to close Phase 0)**

1. **Real or synthetic?** Is there any real business or Odoo behind this, or is it fully synthetic with you as stand-in owner? *Default:* fully synthetic; you are the stand-in owner; every business-policy value is tagged SIMULATED-OWNER so it cannot be read as a client fact.
2. **Repo location.** Private repo at `/Users/paragjain/dev-works/ForgeFlow` (as for the SDLC Workbench), or a folder inside the lab repo? *Default:* private repo.
3. **Python environment.** `/Users/paragjain/dev-works/myenv` (your global preference) or a project `.venv` as the SDLC Workbench uses? *Default:* project `.venv` for isolation, if you agree to override the global line for this project; otherwise `myenv`. (The hub does not pick for you; the global instruction says `myenv`.)
4. **Who approves and who sends.** One action by the lead owner, or risk-tiered (owner for standard drafts, manager for exceptions)? Separation of duties? *Default:* risk-tiered; AI and service identities never; admin has no send right.
5. **Stale stock.** Warning for display, hard block for citing in a draft or approving/sending? *Default:* yes (C2).
6. **Edit the pack's wording now?** Fix README line 19, CLAUDE.md "and/or", the tool signatures in `docs/07` and the `consent_status` field in one reviewed edit before Phase 1 planning? *Default:* yes, as a single reviewed edit you approve line by line.
7. **No model-facing tools in Phases 4 to 5.** The application gathers facts; the model returns JSON only. *Default:* yes.
8. **Roadmap re-slice.** Pull manual structured-requirement entry, auth/roles, audit writer and consent data into Phase 1; split Phase 2 and Phase 5. *Default:* yes (this edits `docs/01`, so it needs your approval).

**Design questions (can take defaults and be revisited in an ADR)**

9. Rows visible to a rep: own leads plus an unowned queue; managers see their team. *Default:* yes.
10. Lead stage and owner: Odoo is the system of record; ForgeFlow keeps an overlay and never writes back in v1. *Default:* yes.
11. Prices, lead times, delivery dates in drafts: none in v1; availability only as "as of <time> at <location>, source <system>". *Default:* yes.
12. First release sends: approve-and-copy plus "mark as sent manually"; a sandbox connector later; production mail needs separate approval. *Default:* yes.
13. LLM provider and data: IBM ICA behind one gateway; synthetic data only until a provider review. May generic gateway code be copied from the SDLC Workbench (check its visibility first)? *Default:* ICA, synthetic only, copy generic modules only.
14. Languages: English plus code-mixed Hinglish as an evaluated class. *Default:* yes.
15. Draft composer: template-first (code fills typed facts, the model words around them) or LLM-first? *Default:* template-first.
16. Product matching: rules may exclude or flag; only humans confirm. *Default:* yes.
17. Database: SQLite for Phases 1 to 2 (Docker and PostgreSQL are not installed). *Default:* yes.
18. Who writes and labels the first 30 golden cases. *Default:* you, re-read after 48 hours.
19. Spoke use at build time: the A6 spoke catalogue (contracts author, backend, frontend, test author, adversarial reviewer, security reviewer), with the hub verifying every claim by running the tests. *Default:* yes.
20. Do the starter's own skills (`phase-planning`, `implementation-slice`, `phase-gate-review`, `security-review`) stay as they are, with the SDLC step-spec template added on top? *Default:* yes.

## 6. Proposed ADR list (from A6, 19 items)

001 architecture style · 002 backend runtime and venv · 003 frontend · 004 persistence · 005 migrations · 006 local auth and roles · 007 audit and redaction · 008 idempotency, provenance, correlation IDs · 009 background jobs · 010 Odoo integration approach and access mode · 011 AI runtime boundary and "no side-effect tools" · 012 test and evaluation strategy · 013 approval binding · 014 inventory semantics and freshness · 015 email send boundary · 016 repo location · 017 local run model and ports · 018 observability and PII redaction · 019 orchestration and MCP (Phase 6 only).
`docs/01` requires four of these before Phase 1: stack, persistence, background jobs, integration approach.

## 7. Proposed remaining Phase 0 steps (from A6)

P0-A analysis (this) → P0-B this synthesis and the question round → P0-C stand-in owner pack → P0-D requirements list → P0-E data dictionary v1 → P0-F Odoo feasibility note → P0-G ADRs → P0-H Phase 1 backlog → P0-I gate review (the starter's `phase-gate-review` skill) and your acceptance.

## 8. Phase 1 backlog (draft, from A6; C6 gap still to be closed)

S01 scaffold and guards (forbidden-tool-name test, secret/PII scan, network blocker, import boundary) · S02 DB and seed · S03 read API and inbox UI (first visible value) · S04 roles · S05 audit · S06 create API · S07 entry form · S08 update and status · S09 activities and outstanding info · S10 product/stock view (optional) · S11 UI roles · S12 hardening and gate.

## 9. Hub caveats

- The spokes' ratings (severity, likelihood) are judgement, not measurement. The thresholds in A5 are placeholders.
- The hub read the decisions pages and spot-checked claims. It did not read all ~5,700 lines of the six reports line by line. Before an ADR relies on a specific claim, read the cited section.
- Nothing was run, installed, committed or contacted. No existing file was edited by the spokes.
