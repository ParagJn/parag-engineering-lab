# ForgeFlow — Progress log

Step-by-step record of how ForgeFlow is built, in the style of the SDLC Workbench `PROGRESS.md`.
`docs/PROJECT-STATUS.md` stays the short **phase-gate** page the starter pack asks for (active phase, accepted phases, ADR list). This file is the **step log**: what was done, by whom, what was verified, what is open. If the two disagree, fix `PROJECT-STATUS.md` first, then this file.

## Current (2026-11-27)

**Phase 0, step P0-A (analysis): DONE 2026-11-27. Step P0-B (synthesis and question round): written, WAITING FOR THE USER.** No application code, no packages, no external connections, nothing committed. Output is documents only, under `docs/analysis/`. Read `docs/analysis/00-synthesis.md` first: it has the merged findings, the conflicts between spokes, and 20 ranked questions with defaults (8 gate questions, 12 design questions).

## How we work (proposed; carried over from the SDLC Workbench, to be confirmed by the user)

1. One step at a time. Only the step marked IN PROGRESS is worked on; the next starts when the user says go.
2. Spec before code. Each step gets `docs/steps/Pxx-name.md` (goal, in scope, out of scope, tests, questions with defaults, manual check, done-when) and the user's OK before anything is built. Specs are written just in time.
3. Tests gate every step. Real pass/fail output is reported; nothing is marked done on a red or skipped suite without saying so.
4. The assistant does not run the app, servers or UI. The user tests; each finished step ends with a short manual-check list.
5. Honest labelling: anything simulated (Odoo, inventory, mail) is labelled simulated in UI and docs.
6. Commit only when asked. Branch: `inflight-Work`.
7. End of every step: update this file and `PROJECT-STATUS.md`, and say what to test and what to expect.
8. Starter-pack safety rules in `CLAUDE.md` (no autonomous send, no invented stock/price/dates, synthetic data only, no production Odoo) override everything above.

## Hub-and-spoke protocol (how the coordinator works with sub-agents)

- **Hub (the main session)** owns the task: the brief, the scope, the reconciliation, `PROGRESS.md`, `PROJECT-STATUS.md` and every question to the user. Only the hub talks to the user.
- **Spokes (sub-agents)** each get one narrow, independent workstream and own exactly one output file. They do not edit anything else, do not talk to each other, and do not decide; they report evidence, risks, recommendations and questions.
- Every spoke labels each statement `CONFIRMED` (from a cited doc or URL), `ASSUMPTION`, `RECOMMENDATION` or `UNKNOWN`, so the hub can tell evidence from opinion.
- The hub reads every report, resolves conflicts between them, checks the claims that matter against the sources, and writes the synthesis. A spoke's confident tone is not evidence.
- At build time the same shape applies: the hub plans a slice, spokes implement disjoint file sets or review, the hub integrates, runs the tests and reports.

## Step log

### P0-A — Analysis and prep-work (2026-11-27) — DONE; P0-B synthesis written

Results: all six reports delivered and spot-checked by the hub (A1 226 lines, A2 422, A3 1,595, A4 812, A5 1,040, A6 606). Hub checks that held: README line 19 safety loophole; `due_at` in the model-facing tool signature; Odoo 19 JSON-2 / Custom plan / RPC removal in Odoo 22 (re-fetched from the official 19.0 page); no JSON mode or tool calling in the SDLC ICA client; ports 8090/5270 already claimed by ClearFrame; Docker and PostgreSQL not installed; A6 has no slice for structured-requirement entry. Not verified: A3's 17-table count, Mermaid rendering, A2's `free_qty` semantics and merged-lead behaviour, the visibility of the SDLC and lab repos.
Known process note: one spoke summary (A1) misdescribed its own finding (said Phase 1 has no manual entry; the file correctly says no structured-requirement entry). The hub relies on the files, not the summaries.
The six spokes and their outputs:

Plan: six independent analysis spokes, then one reconciliation by the hub.

| Spoke | Output file | Question it answers |
|---|---|---|
| A1 | `docs/analysis/A1-doc-consistency-audit.md` | Do the 11 starter documents agree with each other? What is undefined, contradictory or missing? |
| A2 | `docs/analysis/A2-odoo-integration-research.md` | What do the official Odoo docs actually say about APIs, plans, CRM and stock fields, webhooks, and a safe local test instance? |
| A3 | `docs/analysis/A3-domain-and-data-model-draft.md` | A draft data dictionary, the separate state machines, invariants, provenance and idempotency keys, and the smallest Phase 1 subset |
| A4 | `docs/analysis/A4-security-threat-model.md` | Threat model, approval-binding design, role matrix, negative-test catalogue mapped to phases |
| A5 | `docs/analysis/A5-ai-contracts-and-evaluation-plan.md` | Typed AI contracts, golden dataset design, metrics, and what to reuse from the SDLC Workbench LLM gateway |
| A6 | `docs/analysis/A6-delivery-process-and-step-plan.md` | Repo/folder layout, ports, stack options and ADR list, Phase 1 slice breakdown, what to reuse from the SDLC Workbench, build-time hub-spoke roles |

Then: `docs/analysis/00-synthesis.md` (hub), the ranked question list for the user, the proposed ADR list, and the Phase 1 backlog draft.

Not done and not to be done in this step: any code, any install, any contact with a real Odoo/mail/inventory system, any commit.
