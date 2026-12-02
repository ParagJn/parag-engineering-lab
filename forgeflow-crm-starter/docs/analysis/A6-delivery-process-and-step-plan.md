# A6 — Delivery process and step plan

Spoke A6, hub-and-spoke analysis of ForgeFlow. Written 2026-11-27. Planning only: no code, no installs, no external contact. Nothing outside this file was edited.

Label key: **CONFIRMED** (cited doc or file, or a read-only command I ran), **ASSUMPTION**, **RECOMMENDATION**, **UNKNOWN**. Nothing here is a decision; the user decides.

Sources read: the ForgeFlow starter (`CLAUDE.md`, `README.md`, `FILE-INDEX.md`, `docs/00` to `docs/10`, `docs/PROJECT-STATUS.md`, `docs/PROGRESS.md`, `docs/decisions/ADR-000-template.md`, `.claude/rules/*.md`, `.claude/skills/*/SKILL.md`); read-only from SDLC-Workbench: `CLAUDE.md`, `docs/PROGRESS.md` (first 175 lines), `docs/steps/_TEMPLATE.md`, `S02-gateway-core.md`, `S12-ui-slice.md`, `docs/06-testing-strategy.md`, `start.sh`, `.gitignore`, `backend/requirements.txt`, directory listings; the lab's `launcher/config.json`, `start.sh`, sibling `start.sh` port values, and the lab publishing memory note. No `.env` file was read.

---

## 1. Process mapping: SDLC-Workbench rules versus the ForgeFlow starter

### 1.1 Side-by-side

| Topic | SDLC-Workbench (CONFIRMED, `SDLC-Workbench/CLAUDE.md` rules 1-12) | ForgeFlow starter (CONFIRMED, `CLAUDE.md`) | Verdict |
|---|---|---|---|
| Unit of work | "Step" `Sxx`, one at a time, only the step marked IN PROGRESS (rule 1) | "Phase" with human gate; "smallest end-to-end vertical slice" (`phase-planning` skill); `implementation-slice` skill | Compatible, vocabulary differs (see 1.3) |
| Before coding | Spec file from `_TEMPLATE.md`, user's OK first, written just in time (rule 2) | "State the goal, assumptions, files/components, tests and acceptance criteria" before coding; Plan Mode for non-trivial work | Agree on intent. Conflict on mechanism: Plan Mode versus a spec file (1.2 item 1) |
| Tests | Step done only when listed tests pass and the full suite is green; real output reported (rule 3) | Relevant tests pass, new behaviour has tests; "do not claim a feature works unless tests or a reproducible manual check demonstrate it" | Agree. SDLC is stricter (full suite, pasted summary line) |
| Running the app | Never; user tests, step ends with a manual-check list (rule 4) | Not stated in the project file; user's global preference says never run app/servers/UI | Agree (user preference governs both) |
| Venv | Project `.venv`, Python 3.12; the shared `myenv` "is not used by this project any more" (rule 5) | Silent | **Conflict with the user's standing preference** (`/Users/paragjain/dev-works/myenv`). Open question Q3 |
| AI access | Only through the gateway `backend/app/llm/`; unit tests never touch network (rule 6) | "Isolate behind an application service interface"; validate model output; ICA is the user's default provider | Agree; ForgeFlow adds a stricter rule: no AI-callable side-effect tools |
| Ports and `start.sh` | Fixed ports, `start.sh`, launcher card at the end (rule 7) | Not stated | Adopt SDLC convention |
| Layout and style | Follow sibling projects; match comment density (rule 8) | "Modular monolith; domain/application/integration/presentation boundaries" | Compatible; ForgeFlow adds boundary rules and tests |
| Honest labelling | Anything simulated is labelled simulated in UI and docs (rule 9) | "Use synthetic data by default"; no real Odoo; stale = unknown | Agree; strengthens the stand-in-owner handling (section 5.3) |
| Confidentiality | Public repo, confidential deck: no client names (rule 10) | Synthetic data only; no PII, keys, production exports | Compatible; the lab repo is public (CONFIRMED, memory `lab-publishing-setup`: Pages serves `main`) |
| Commit | Only when asked; branch `inflight-Work` (rule 11) | Silent | Adopt SDLC rule |
| End of step | Update `PROGRESS.md`; tell the user what to test and expect (rule 12) | Report what changed, tests run, limitations, **security implications**, proposed next step; update `PROJECT-STATUS.md` | Merge: both, plus a safety checklist |
| Gate | User says "close" (SDLC PROGRESS: "Closed means the user said so") | "Do not mark a phase complete until exit criteria demonstrated and a human accepts the gate" | Agree; ForgeFlow's phase gate is heavier and needs an evidence pack |
| Sub-agents | Not a rule in `CLAUDE.md` | "Only for independent workstreams; coordinator retains ownership" | ForgeFlow's `docs/PROGRESS.md` already defines the hub-and-spoke protocol (CONFIRMED). Extend to build time (section 2) |
| Safety rules | None of this kind (it is a dev tool) | Non-negotiable list: no autonomous send, no invented stock/price/dates, human approval binding, untrusted input, least privilege | ForgeFlow-only; overrides everything (already stated in `docs/PROGRESS.md` rule 8) |
| Status files | One huge `PROGRESS.md` | `PROJECT-STATUS.md` (gate page) plus (now) `PROGRESS.md` (step log) | Keep both; keep `PROGRESS.md` rows short (1.2 item 3) |

### 1.2 Conflicts and how to reconcile them (RECOMMENDATION unless marked)

1. **Plan Mode versus spec-before-code.** The starter says use Plan Mode for non-trivial work; SDLC says write a step spec and wait for OK. They are the same idea in two forms. Proposal: the step spec file *is* the plan. Use Plan Mode when drafting the spec for an M or L step, or when dependencies are unknown; skip it for S steps and fully specified fixes (this matches Lab 3C in `docs/09`, "do not over-plan the simple change or blindly execute the complex one"). Either way the user approves the written spec before code.
2. **`phase-planning` skill versus "specs written just in time".** The skill produces a whole-phase plan; SDLC wrote each step spec only when the step started. Proposal: `phase-planning` produces the *slice list* (section 6: goal, scope, dependency, size, tests, manual check), once per phase. The *full step spec* for a slice is written only when that slice is next. The slice list is the backlog; the spec is the commitment.
3. **Status file bloat.** SDLC `PROGRESS.md` rows grew to several thousand characters (the S23 row alone is a single table cell of about 6,000 characters; CONFIRMED by reading it). That made it hard to resume. Proposal for ForgeFlow: one row per step, at most about 400 characters, with a link to the step spec; results and evidence go in the spec's "Outcome" section. `PROJECT-STATUS.md` stays the one-page phase view (active phase, accepted phases, ADR list, blockers).
4. **Venv.** See open question Q3. Neither the starter nor SDLC dictates it for ForgeFlow.
5. **"Reproducible manual check" as evidence.** The starter accepts it; the user does not let the assistant run the UI. Resolution: the *user* performs the manual check; the assistant records the user's reported result in the step spec, never claims it itself (SDLC did this: "S01 closed, user confirmed from a screenshot").
6. **Where "Sending" lives in the vocabulary.** SDLC has no equivalent of the starter's separation of draft, approved and sent. Not a process conflict, but every step spec needs the "side-effect surface" line (section 1.4).

### 1.3 Vocabulary proposal

| Word | Meaning in ForgeFlow | ID form |
|---|---|---|
| Phase | A gate with exit criteria and a human acceptance (Phase 0 to 6, from `docs/01`) | `Phase 1` |
| Step | One session-sized unit of work with its own spec file and its own "done" | `P0-A`, `P1-S06` |
| Slice | A step that delivers vertical, user-visible behaviour (Phase 1 onward) | `P1-S06` |
| Spoke / hub | Build-time sub-agent and the coordinating main session | no ID |

CONFIRMED: `docs/PROGRESS.md` already uses `P0-A`. File names: `docs/steps/P1-S06-lead-create-api.md`.

### 1.4 Proposed working rules for ForgeFlow's `CLAUDE.md` (draft for the user; not applied)

Suggested to be added as a short section (about 20 lines), leaving the existing Mission, Safety, Engineering and Definition-of-done sections untouched.

```markdown
## Working rules (every session)

1. One step at a time. Work only on the step marked IN PROGRESS in `docs/PROGRESS.md`. Do not start the next step until the user says go.
2. Spec before code. Copy `docs/steps/_TEMPLATE.md` to `docs/steps/Pn-Sxx-name.md`, fill it in, get the user's OK. The spec is the plan; use Plan Mode to draft it for M/L steps. Specs are written just in time; `phase-planning` produces the slice list, not every spec.
3. Safety checklist in every spec. If a step touches a side-effect surface, an inventory/price/lead-time claim, an approval, untrusted input or PII, the spec names the rule from this file and the negative test that proves it.
4. Tests gate every step. Done means the spec's tests pass AND the whole suite is green. Paste the real pass/fail summary line into the step spec. Never mark done on a red or skipped suite without saying so. Do not change a test to make code pass; explain and ask.
5. Do not run the app, servers or UI. Running pytest and vitest is fine. End every step with a short manual-check list (5 items or fewer) for the user.
6. Python venv: <decision pending: Q3>. Do not install or upgrade a package without the user's OK.
7. Ports: backend 8100, frontend 5280 (<pending Q-ports>). `start.sh` at the repo root. A launcher card is added at the end of Phase 1.
8. Honest labelling: anything simulated (Odoo, inventory, mail, "business owner") is labelled SIMULATED in UI and docs. Never present a stand-in as a real confirmation.
9. Synthetic data only. Never read or print `.env` files. No real names, emails, phone numbers or customer details in fixtures, seeds, prompts, logs or docs.
10. Commit only when asked. Branch `inflight-Work`.
11. End of every step: update `docs/PROGRESS.md` (one short row) and, at phase boundaries, `docs/PROJECT-STATUS.md`; report what changed, tests run, limitations, security implications, next step.
12. Sub-agents (spokes): hub owns the task; each spoke owns an explicit file list and returns the handoff contract in `docs/build-operating-model.md` (to be written from section 2 of A6). Never trust a spoke's self-report: the hub runs the tests.
```

### 1.5 Proposed ForgeFlow step-spec template (`docs/steps/_TEMPLATE.md`)

Adapted from SDLC's `_TEMPLATE.md` (CONFIRMED sections there: Milestone/Size/Objectives/Depends on, Goal, In scope, Out of scope, Design notes, Tests, Dependencies/installs, Questions, Manual check, Done when). Added sections are marked NEW. A "short form" (marked `[full only]`) keeps S-sized steps to one page.

```markdown
# Pn-Sxx · <step name>

**Phase:** n   **Size:** S/M/L   **Depends on:** Pn-Syy   **Status:** SPEC / OK'd / IN PROGRESS / BUILT / CLOSED
**Spec length rule:** one page for S, two for M, three for L. Longer means split the step.

## Goal
One or two sentences: what exists after this step that did not before.

## In scope / Out of scope (later steps)
-

## Acceptance criteria (testable, numbered AC1..)           <- NEW (from CLAUDE.md "state acceptance criteria")
1.

## Assumptions and open points (each labelled CONFIRMED / ASSUMPTION / UNKNOWN)   <- NEW

## AI versus deterministic split                               <- NEW
Which logic is ordinary code, which (if any) calls a model. Phase 1 to 3: expected "no model calls".

## Safety and side-effect checklist                            <- NEW
- [ ] Side-effect surface touched? (send, reserve, confirm, price, CRM write) Expected: none. If any, STOP and re-plan.
- [ ] Any inventory, price, lead-time or spec value shown? Source, location, checked_at, quantity semantics present? Unknown shown as unknown?
- [ ] Any approval, recipient, consent or role check involved? Enforced in code, not prompt?
- [ ] Untrusted input stored or displayed (lead text, CRM notes, upload)? Rendered as text, never as instructions?
- [ ] Synthetic data only? No real PII, no secrets in fixtures, logs or audit?

## Provenance, idempotency and audit impact                    <- NEW
Fields carrying source system / record id / timestamps; idempotency key; audit events written (actor, action, target, correlation id); what is redacted.

## Design notes
Files to create or change, interfaces, schemas. Link to docs instead of repeating them. [full only]

## Tests (must pass before done)
| Test | Layer | Proves | Safety rule it protects |
|---|---|---|---|
Include a **Negative tests** subsection (permission denied, malformed input, duplicate replay, unknown-not-zero, injection text kept as data).   <- NEW

## Break-one-thing checks (safety-critical code only)          <- NEW (from SDLC mutation sweeps)
List the 3 to 8 deliberate breakages the hub will try, and the test expected to catch each.

## Dependencies / installs
None, or the exact package and why.

## Questions for the user (each with a default)

## Manual check for the user (we do not run the app; 5 items or fewer)

## Spokes used (if any): role, owned files, handoff received     <- NEW

## Outcome (filled at the end)                                   <- NEW
Real suite summary line(s); break-one-thing result; known limitations; security implications; user's manual-check result and date.

## Done when
- [ ] Spec approved before coding
- [ ] Listed tests pass; full suite green (summary line in Outcome)
- [ ] Negative tests present and passing
- [ ] Manual-check list handed over; user result recorded
- [ ] Docs/PROGRESS row updated; PROJECT-STATUS updated if the step changes phase state
- [ ] No unauthorised external side effect occurred
```

---

## 2. Build-time hub-and-spoke operating model

CONFIRMED context: `docs/PROGRESS.md` defines the analysis-time protocol (hub owns brief, scope, reconciliation, status files and all user questions; spokes own one output file, do not talk to each other, label every statement); it says "At build time the same shape applies: the hub plans a slice, spokes implement disjoint file sets or review, the hub integrates, runs the tests and reports." The starter's `CLAUDE.md` says "Use subagents only for independent workstreams that benefit from isolation or parallelism. The coordinator must retain task ownership, collect outputs and reconcile conflicts." This section expands that.

### 2.1 Coordinator (hub) responsibilities

1. Owns the step spec, its approval by the user, and every question to the user. Spokes never contact the user.
2. Writes the **contract first** (types, schemas, error categories, fixtures) or assigns it to a contracts spoke; nothing is implemented against an unwritten contract (`implementation-slice` skill step 4).
3. Writes the **file-ownership manifest** for the slice (2.4) before any spoke starts.
4. Briefs each spoke with a self-contained prompt: goal, files it may write, files it may only read, the spec, the rules files, labelled-statement requirement, the handoff contract, and what is out of scope. (A fresh sub-agent knows only what the prompt contains.)
5. Integrates, resolves conflicts, runs the full test suite itself, performs break-one-thing checks, updates `PROGRESS.md`/`PROJECT-STATUS.md`, reports to the user.
6. Is the only role that edits shared files (2.4) and the only role that closes a step.

### 2.2 Spoke role catalogue

| Role | Purpose | May write | Read-only | Needs the starter skill? | Typical use |
|---|---|---|---|---|---|
| Contracts author | Pydantic/TS types, API schema, error categories, example fixtures, OpenAPI-shaped sample payloads | `backend/app/**/schemas*`, `frontend/src/contract/` | spec, docs/02, 05, 07 | `implementation-slice` step 4 | L slices where API and UI are built in parallel |
| Backend implementer | Domain, application, persistence, routes for the slice | its listed backend paths only | contracts, spec, `.claude/rules/backend.md`, `integrations.md` | `implementation-slice` | M/L backend work |
| Frontend implementer | Screens and API client against contract fixtures | its listed `frontend/src/` paths only | contract fixtures, `frontend.md` | `implementation-slice` | UI slices |
| Test author | Writes tests from the spec and contract *without seeing the implementation* | `backend/tests/<slice>/`, `frontend/**/*.test.*` | spec, contracts, `tests.md` | `implementation-slice` step 5 ("deterministic tests first") | Safety-bearing slices, so tests are independent of the code |
| Adversarial reviewer | Tries to find missing negative cases, bypass paths, wrong semantics; reports only | nothing (report file) | code, tests, spec | partly `phase-gate-review` method | After any slice touching approval, inventory semantics, permissions, idempotency |
| Security reviewer | The starter's checklist applied to the slice | nothing (report file) | code, tests, spec | `security-review` (fork) | Slices that read customer data, add roles, touch send/approval, or any integration |
| Docs/status updater | Drafts the `PROGRESS.md` row, `PROJECT-STATUS.md` delta, ADR text | step spec Outcome draft, `docs/decisions/` drafts | everything | none | Optional; hub usually does this itself |
| Evaluation/dataset author (Phase 3+) | Synthetic labelled data and rubric | `evaluation/` only | `docs/08`, `docs/07` | none | Phase 4 onward |
| Phase-gate reviewer | Independent gate evaluation, ACCEPT / ACCEPT WITH FOLLOW-UPS / REJECT | nothing (report) | whole repo | `phase-gate-review` (fork) | Once per phase |

### 2.3 What the starter's skills already cover and how they plug in (CONFIRMED: read all five `SKILL.md`)

| Skill (frontmatter) | Covers | Plug-in point | Gap |
|---|---|---|---|
| `phase-discovery` (`context: fork`) | Phase 0 method, discovery matrix, deliverables | Runs Phase 0 steps P0-A to P0-H. Note it asks to "update `docs/PROJECT-STATUS.md`" itself; in our model the hub does that after reconciling spokes | No guidance on a stand-in owner (section 5.3) |
| `phase-planning` (`context: fork`) | Smallest vertical slice, acceptance criteria, tests, security cases, deterministic-versus-AI split | Produces the slice list (section 6); hub converts each slice into a step spec when it comes up | It stops at "present the plan"; nothing about file ownership or spokes |
| `implementation-slice` (no fork) | Contracts first, tests first, mock externals, validate model output, run tests, review permissions/PII/audit, update docs | The procedure every implementer spoke follows; also the hub's checklist | Does not say who verifies the result, how to attribute files to spokes, or break-one-thing checks |
| `phase-gate-review` (`context: fork`) | Independent criterion-by-criterion review; evidence not claims; one of three outcomes | The phase-gate reviewer spoke | Does not require re-running the tests itself; add: "re-run the suite and record output" |
| `security-review` (`context: fork`) | Ten-point checklist; severity-rated findings | The security reviewer spoke after safety-bearing slices and before any integration | No named trigger list; this document's section 2.5 provides it |

RECOMMENDATION: add three small project skills (not created by me): `step-spec` (fills the template from a slice-list row), `verify-claims` (the hub's verification routine, 2.6), `break-one-thing` (how to run a deliberate-breakage check and the baseline-guard lesson, section 7). Nothing in the starter conflicts with them.

### 2.4 File-ownership rules to avoid write conflicts

1. Each spoke gets an explicit **write list** (paths or globs) and a **read list**. Anything not on the write list is read-only.
2. **Hub-owned shared files** (spokes never edit them; they propose the diff in their handoff): `backend/app/main.py` (router registration), `backend/app/config.py`, `backend/tests/conftest.py`, DB migrations directory (migration numbering collides), `requirements*.txt`, `frontend/package.json`, `start.sh`, `.gitignore`, `.env.example`, `CLAUDE.md`, `docs/PROGRESS.md`, `docs/PROJECT-STATUS.md`, `docs/decisions/*`.
3. Two spokes never write to the same directory in the same slice. If a slice needs that, it is too big or badly cut: split it.
4. Test author and implementer must be different spokes for safety-bearing slices, and the test author must not receive the implementation (only spec, contracts, fixtures).
5. Reviewers and security reviewers write only a single report file under `docs/analysis/` or `docs/reviews/`.
6. No spoke edits the `evaluation/holdout/` set; no spoke that tunes prompts may read it (`docs/08` holdout principle).
7. Do not use git worktrees for spokes by default: the working rule is "commit only when asked", and worktree isolation assumes commits to merge. ASSUMPTION: disjoint paths in one tree are enough at this size. Revisit if a slice needs two spokes to touch overlapping files.
8. After every spoke returns, the hub runs `git status` and compares changed paths with the manifest; any path outside it is a failure to reconcile before anything else.

### 2.5 Triggers for the reviewing spokes

- **Security reviewer** (use `security-review`): P1-S04 (roles), P1-S06 (first untrusted input write path), and every later slice that adds an adapter, an AI call, a draft, an approval or a recipient. Always before Phase 2 starts, and before Phase 5 starts.
- **Adversarial reviewer**: any slice that implements a rule from `CLAUDE.md` "Non-negotiable safety and business rules" or a state machine.
- **Phase-gate reviewer**: at each phase gate, with the evidence pack (section 7).

### 2.6 Handoff contract each spoke returns (copy into every spoke brief)

```
SPOKE HANDOFF
1. Role and slice ID.
2. Files written (full list, one line each, what it is). Files read.
3. Files NOT touched on purpose, and any file outside my write list that I think must change (proposed diff, do not apply).
4. Contracts I relied on, and any contract change I needed.
5. Tests added and their names; the exact command and the exact result line I saw (or "not run, reason").
6. Claims, each labelled CONFIRMED (with evidence: test name / file:line) / ASSUMPTION / UNKNOWN.
7. Deviations from the spec, and why.
8. Negative cases I considered and which test covers each; any I did not cover.
9. Risks, open questions (with a recommended default).
10. Safety checklist answers (side effects, inventory claims, approvals, untrusted input, PII) for my files.
```

### 2.7 How the hub verifies spoke claims (never trust a self-report)

1. `git status` and `git diff --stat`: changed paths are a subset of the manifest.
2. Run the focused tests, then the full suite, **in the hub's own shell**; record the real summary line. A spoke's "all green" is not evidence.
3. Read the new tests, not only their count: do they assert behaviour, or only that nothing throws (`tests.md` rule 1)? Look for tests that cannot fail.
4. **Break-one-thing** on the safety-bearing lines (section 7.2): break it, see the named test fail, restore. Use a baseline guard (abort unless the unbroken copy passes), because SDLC's first sweeps were invalid for this exact reason (CONFIRMED, SDLC `PROGRESS.md` "Correction to earlier verification claims").
5. Grep guard: no forbidden tool or function names appear (`send_email|send_message|reserve_stock|confirm_order|set_price`), no `.env`, no real-looking emails/phones in fixtures.
6. Spot-check two or three CONFIRMED claims in the handoff against the cited file and line.
7. For reviewer spokes: re-check the top finding against the code before acting on it. A confident tone is not evidence (CONFIRMED, `docs/PROGRESS.md` hub protocol).

### 2.8 When NOT to use a spoke

- The change is a handful of files or fewer than about 150 lines of tightly coupled code. Coordination costs more than it saves.
- The work is a single linear dependency chain (each part needs the previous part's result).
- The work is a decision or a question for the user; spokes do not decide.
- Early scaffolding (P1-S01, P1-S02): one author keeps the structure coherent.
- Fixing something a spoke got wrong: fix it in the hub rather than re-delegating the same misunderstanding.
- Anything that needs the user's input mid-way.

### 2.9 Cost and size guidance (RECOMMENDATION)

- Default: **zero spokes** for S slices; **one to two** for M; **up to three** for L (for example implementer, test author, reviewer). Parallel spokes only when their write lists are disjoint.
- A spoke gets one narrow job and one output. Prefer a smaller model for mechanical spokes (fixtures, boilerplate) and the stronger model for review spokes, where a missed finding costs most. UNKNOWN: the actual token cost per spoke on this account; the hub should record spoke count and rough effort per slice in the step spec's Outcome, to learn what pays off.
- A review spoke is worth its cost only on safety-bearing code; on a CRUD slice the hub's own checklist is enough.
- Spokes run in the background; the hub works on its own shared files meanwhile, never on a spoke's files.

### 2.10 Worked example: P1-S06 "Lead create API" (see section 6)

Goal: `POST /api/leads` accepts a manual lead, validates it, applies the idempotency key `(source_system, source_record_id)`, stores provenance, writes an audit event, rejects malformed input.

1. **Hub**: writes the step spec and gets the user's OK. Writes the contract (request/response schema, error body with the standard error categories, three example payloads incl. a prompt-injection text and a replay) into `backend/app/presentation/leads/schemas.py` and `frontend/src/contract/lead_create.json`. Writes the manifest.
2. **Spoke T1 (test author)**: given spec, contract, fixtures. Writes `backend/tests/leads/test_create_api.py`: success, missing required field, over-long field, malformed email, duplicate `(source_system, source_record_id)` replay returns the same lead and creates no second row, permission denied for a role without create, audit row written without the free text, injection string stored verbatim. Does not see the implementation.
3. **Spoke B1 (backend implementer)**, in parallel with T1: owns `backend/app/application/leads/create_lead.py`, `backend/app/presentation/leads/routes.py`, `backend/app/persistence/leads_repo.py`. Told: make T1's tests pass once they exist; do not edit tests; do not edit `main.py` (propose router line in handoff).
4. **Hub**: registers the router, adds the migration (hub-owned), runs T1's tests against B1's code. Failures are reconciled: if a test is wrong, the hub explains and asks (rule: never weaken a test to pass).
5. **Spoke R1 (adversarial reviewer)**: reads code and tests only; reports missing negative cases (for example: whitespace-only title, same source id with a different source system, replay with changed body, very large payload, actor missing).
6. **Hub verification**: manifest check, full suite, break-one-thing (remove the unique constraint; remove the permission check; log the free text in the audit row; make the replay create a second row), each must turn a named test red.
7. **Frontend**: P1-S07 is a separate slice, so the form is not built here.
8. Outcome recorded in the spec: suite line, break results, spokes used (T1, B1, R1), the user's manual check (create a synthetic lead through the API docs page or the form in S07).

---

## 3. Repository and folder layout

### 3.1 Proposed layout (RECOMMENDATION; modular monolith, boundaries per `docs/03`)

CONFIRMED anchor: `docs/03-architecture-principles.md` lists layers Presentation, Application, Domain, Infrastructure (Infrastructure includes database, adapters, queue, AI provider) and nine logical modules (Lead Management, Intake, Product Catalogue, Inventory, Requirement Understanding, Sales Guidance, Communications, Integrations, Audit & Observability). `.claude/rules/backend.md` matches `backend/**/*.py`, `.claude/rules/integrations.md` matches `**/integrations/**` and `**/adapters/**`, `.claude/rules/frontend.md` matches `frontend/**`. The layout below keeps those paths, so the existing rules apply as is.

```
ForgeFlow/                         (location: section 3.2)
  CLAUDE.md  README.md  FILE-INDEX.md  start.sh  .gitignore  .env.example
  .claude/{rules,skills}/          (from the starter, unchanged)
  docs/
    00..10-*.md                    (starter, unchanged unless the user approves A1 fixes)
    PROGRESS.md  PROJECT-STATUS.md
    analysis/                      (A1..A6 + 00-synthesis.md; frozen after Phase 0)
    steps/                         (_TEMPLATE.md, P0-*.md, P1-S01-*.md ...)
    decisions/                     (ADR-000 template, ADR-001 ...)
    phase-gates/                   (Phase-0-gate-record.md, evidence packs, reviewer reports)
    build-operating-model.md       (section 2, once accepted)
  backend/
    requirements.txt  requirements-dev.txt  pytest.ini  alembic.ini (if ADR picks Alembic)
    app/
      main.py                      (create_app factory; hub-owned)
      config.py                    (pydantic-settings; reads .env; no secrets in code)
      domain/                      (pure Python: entities, value objects, rules, state machines)
        leads/ companies/ products/ inventory/ requirements/ followup/ communications/ audit/
        ports.py                   (LeadSourcePort, InventoryReadPort, ... per docs/03)
      application/                 (use cases: create_lead, update_lead_status, ...)
        leads/ audit/ security/    (security = actor, roles, permission checks)
      integrations/                (adapters only; each translates to canonical contracts)
        manual/ web_form/ odoo/ inventory/ email/ ai/
        fakes/                     (in-memory simulated Odoo/inventory/mail; labelled SIMULATED)
      persistence/                 (SQLAlchemy models, repositories, migrations/)
      presentation/                (FastAPI routers, request/response schemas, error mapping)
    seed/                          (synthetic data as JSON/CSV; version-controlled)
    scripts/                       (seed.py, export_contract.py, mutation_check.py, check_safety_guards.py)
    tests/
      unit/ api/ contract/ security/ workflow/ eval/ fixtures/ conftest.py
    data/                          (runtime SQLite file: git-ignored)
  frontend/
    package.json  vite.config.ts  tsconfig.json  index.html
    src/
      api/ features/{leads,products,...}/ components/ lib/ contract/ (JSON fixtures)
  evaluation/                      (top level: datasets/, holdout/, rubrics/, reports/; arrives with Phase 3/4; layout reserved now)
  scripts/                         (repo-level checks: e.g. repo safety scan)
```

Boundary rules, each testable with a small AST/import test (RECOMMENDATION, from `backend.md`: "keep domain logic independent from FastAPI, database ORM and provider SDKs"):
- `domain/` imports nothing from `fastapi`, `sqlalchemy`, `httpx`, any provider SDK, or `integrations/`.
- `application/` imports `domain/` and ports, never `integrations/` concretes or `presentation/`.
- Only `integrations/` imports provider SDKs. Only `presentation/` imports FastAPI.
- No module under any path may define a callable or route named in the forbidden list (section 6, S01 guard).

Mismatch to note (UNKNOWN impact, low): the task framing names "domain/application/integrations/presentation", while `docs/03` names "Infrastructure" as the fourth layer. The layout above keeps `integrations/` and `persistence/` as the two infrastructure halves. The hub should confirm this wording suits the user.

### 3.2 Where should ForgeFlow live?

Facts (CONFIRMED unless marked):
- `git status` shows `forgeflow-crm-starter/` untracked inside the lab repo: nothing is committed yet, so moving is cheap today.
- The lab repo is `https://github.com/ParagJn/parag-engineering-lab`; GitHub Pages serves `main` (memory `lab-publishing-setup`, dated 2026-10; ASSUMPTION it is still true). Anything committed to the lab's `main`, including a folder's raw files, is therefore potentially web-reachable at the Pages URL.
- A push to the profile repo's `main` makes a workflow push "Deploy profile site" commits to the lab `main` (same memory note). The profile site's project cards and `projects.html`, `architecture.html`, README files are hand-maintained there.
- SDLC Workbench was moved out of the lab repo to a private repo on 2026-11-05 (memory `sdlc-workbench-private-repo`; `SDLC-Workbench/CLAUDE.md` rule 10 says the source deck was confidential and the repo public).
- The lab launcher builds each app path as `$ROOT/$dir` (CONFIRMED, `start.sh` line 275 `app_dir="$ROOT/$dir"`). ASSUMPTION: a `dir` of `../ForgeFlow` would therefore resolve to a sibling repo; not tested, and the SDLC Workbench is not currently a launcher card (CONFIRMED, `config.json` has 10 apps, none SDLC).

| Aspect | Top-level folder in the lab repo | Own private repo (like SDLC Workbench) |
|---|---|---|
| Setup effort | None; already in the tree | One `git init`, one private GitHub repo, copy the starter and analysis |
| Public exposure | Anything committed reaches the public repo and Pages; includes seeds, fixtures, evaluation data, any accidental DB | Private; nothing reaches Pages unless deliberately exported |
| Confidentiality | Safe only if every file is synthetic and nothing names a real company or Odoo instance. The business case is generic in the starter, but a real manufacturer's catalogue, SLAs or Odoo field names could creep in during Phase 0 | Safe for stand-in business data and, later, any redacted real sample the user may obtain |
| Portfolio value | Visible next to sibling apps; the lab's architecture/mind-map pages list apps | Showcase only by choice (marketing page route used for SDLC Workbench) |
| Profile site auto-deploy | Neutral unless the user adds a card; lab `main` already receives automated commits, so a large folder adds merge noise | Unaffected |
| Branching | Shares `inflight-Work` and unrelated uncommitted work (git status shows many unrelated modified files) | Own history; `inflight-Work` can be recreated |
| Launcher card | Direct `dir` | `dir` such as `../ForgeFlow` (ASSUMPTION it works) |
| Venv/tools | Siblings use per-app or shared envs | Own `.venv` is natural (SDLC did this) |
| Moving later | Costly if history contains data you later need to purge from a public repo | Easy to publish later (a public mirror), hard to unpublish |
| Gate evidence and audit | Mixed with unrelated commits | Clean per-phase history |

**RECOMMENDATION:** make ForgeFlow its **own private repository**, as a sibling at `/Users/paragjain/dev-works/ForgeFlow`, created before any code. Reasons: (1) the lab's `main` is public and served, and ForgeFlow's later phases will hold evaluation datasets, mock customer enquiries and Odoo field details where an accidental real value would be public; (2) SDLC Workbench set the precedent for exactly this reason; (3) nothing is committed yet. Flag: the user decides (Q1). If the user prefers the lab folder, use the safeguards in section 8 (R9) and a root `.gitignore` for `*.db` and `evaluation/holdout/` and never commit seeds that came from anything but the generator.

Consequence of the recommendation: the planning documents (starter, `docs/PROGRESS.md`, `docs/analysis/`) move with the repo. Do this as the first act of P0-B or when the user says go; this is a user-approved action, not something this spoke does.

### 3.3 Ports (port survey)

Method: `launcher/config.json` (CONFIRMED) plus the `BACKEND_PORT` / `FRONTEND_PORT` / `PORT` lines in each sibling `start.sh` and two outside folders.

| Port(s) | Project | Source |
|---|---|---|
| 8999 | Lab launcher dashboard | `config.json` `launcherPort` |
| 8000 / 5173 | My Own AI Assistant (launcher); Skills-Generator and Experiments/Booking-App `start.sh` also use 8000 and/or 5173 | `config.json`, `start.sh` files |
| 8010 / 5180 | Hero Motion Studio; `sdlc-workbench-demo` also uses 8010 | `config.json`, `sdlc-workbench-demo/start.sh` |
| 8020 / 5190 | Data Story Studio | `config.json` |
| 8030 / 5200 | Project Schedule Tool | `config.json` |
| 8040 / 5210 | Daily Articles Pages | `config.json` |
| 8050 / 5220 | Strategy Analyzer | `config.json` |
| 5230 | MD to DOCX (frontend only) | `config.json` |
| 8060 / 5240 | File Compare | `config.json` |
| 8070 / 5250 | Diagram Studio | `config.json` |
| 8080 / 5260 | Pop-Up Explainer (parked, not in launcher) | its `start.sh` |
| **8090 / 5270** | **ClearFrame (launcher) and SDLC Workbench (its own `start.sh`)** | `config.json`, `SDLC-Workbench/start.sh`: **already clashing; flag for the hub** |
| 8091 | Reserved by the unbuilt SDLC MCP spec | SDLC `PROGRESS.md` D19 |

**RECOMMENDATION: backend 8100, frontend 5280**: both are the next free numbers in the lab's pattern (backend steps of 10 from 8000; frontend steps of 10 from 5170/5180), and they avoid the reserved 8091.

### 3.4 `start.sh` behaviour (RECOMMENDATION; copy SDLC `start.sh` structure, which is CONFIRMED to: set ports, find a venv, install missing backend and frontend dependencies, free occupied ports, start uvicorn `--reload` and `npm run dev --strictPort`, skip browser when `LAB_LAUNCHER` is set, trap Ctrl+C, exit when either service dies)

Changes for ForgeFlow:
1. Read ports from variables with the defaults 8100/5280.
2. Venv path from `FORGEFLOW_VENV`, default per the answer to Q3; fail with a clear message if missing; never install into a venv other than the declared one; print the Python version.
3. Dependency install only when a probe import fails (as SDLC does), and only for the project's own `requirements.txt`.
4. **Safer port freeing:** SDLC `free_port` kills any listener on the port with `kill -9`. For ForgeFlow, kill only if the listener's command line contains the ForgeFlow path; otherwise fail and print the owner. Reason: the port survey shows siblings share numbers by accident.
5. First start: if `backend/data/forgeflow.db` is absent, run migrations and the seed script (synthetic data only), print "synthetic data, no external systems connected".
6. Print a persistent banner: `SYNTHETIC DATA | SIMULATED connectors | outbound sending DISABLED` (becomes real UI chips in the app as well).
7. Never read or print `.env`; warn if `backend/.env` is missing and point to `.env.example`.
8. Exit and clean up when either service dies; release ports on Ctrl+C.
9. The assistant writes it but never runs it (user preference). The user tests.

---

## 4. Stack options for ADR candidates (no decisions)

Context facts (CONFIRMED by read-only commands): `docker`, `psql`, `postgres` and `redis-server` are not installed on this machine (command not found); `python3.12` and `node` are; `brew` exists; the shared `myenv` is Python 3.12.9 and already contains FastAPI 0.141.1, uvicorn 0.54.0, pydantic 2.11.10, SQLAlchemy 2.0.41, alembic 1.16.5, httpx 0.28.1, pytest 9.1.1, anthropic 0.28.0, openai 2.54.0; it did not list `ruff`, `mypy`, `apscheduler` or `pytest-asyncio` in my filtered query (UNKNOWN whether they are installed under other names). SDLC Workbench's D5 also records Docker not installed. `docs/03` lists React+TS, FastAPI, PostgreSQL as a *candidate only*; `docs/PROJECT-STATUS.md` says the same.

| Concern | Options | Trade-offs for ForgeFlow | Recommended default |
|---|---|---|---|
| Frontend framework | (a) React + TypeScript + Vite (sibling convention); (b) Next.js; (c) server-rendered Jinja/HTMX | (a) matches every sibling app, the user's tooling, `frontend.md` rules; (b) adds a Node server and routing the app does not need; (c) fewer moving parts and fewer tests, but breaks the lab's pattern and the CCAR-F "React+TS" sketch | (a), with Tailwind pinned and no router/state library until needed (SDLC S12 did exactly this) |
| UI kit | Tailwind + hand-built components; component library (MUI, shadcn) | Library speeds forms/tables but adds dependency weight and a learning surface | Tailwind + lucide, as File-Compare/SDLC |
| Backend framework | FastAPI; Django; Flask | FastAPI: typed models match "typed contracts"; async not required; matches siblings and `backend.md`. Django: admin/ORM/auth batteries but a different style from the lab | FastAPI, app factory `create_app` |
| ORM / data access | SQLAlchemy 2; SQLModel; raw SQL repositories | SQLAlchemy 2 is already in `myenv`; keeps domain separate if mapped to plain domain types; SQLModel couples models to API schemas, which the layering warns against | SQLAlchemy 2 (Core or ORM) behind repositories |
| Database | SQLite; PostgreSQL | SQLite: zero install, file in `backend/data/`, ideal for prototype and tests; weak concurrency, limited types (decimal, timezone, JSON), no row-level security. PostgreSQL: matches `docs/03` candidate and later multi-user; needs a server, and Docker is not installed (brew install possible; UNKNOWN user willingness) | SQLite for Phases 1-2 with Postgres-compatible discipline (explicit UTC timestamps, `Decimal` as text or integer minor units, no SQLite-only SQL), plus a decision checkpoint at Phase 3 when real inventory semantics and concurrency matter |
| Migrations | Alembic; small hand-written runner (SDLC has one that is "safe when two processes start together"); `create_all` | Alembic is standard and already installed; hand-rolled runner was written for SDLC's own needs and costs steps; `create_all` cannot evolve a schema | Alembic from the first slice, even on SQLite (batch mode) |
| Background jobs / scheduling | None until needed; APScheduler in-process; DB-backed job table with a polling worker; Celery/RQ/Arq with Redis | Phases 1-2 need no jobs (manual sync). Phase 2 needs retry/backoff and Odoo polling; Phase 4 needs follow-up due dates (deterministic calculation, `docs/04` Workflow E) and Phase 5 send retries with idempotency. APScheduler loses jobs on restart unless a store is set. A DB jobs table gives persistence, idempotency and audit with no new service; Redis is not installed | Defer; ADR in Phase 0 records "no job system in Phase 1", trigger to decide = start of Phase 2 planning. Leading candidate then: DB-backed jobs table + one in-process worker, keeping the interface swappable |
| Auth for a local prototype | (a) Dev "choose a user" session (no password), labelled NOT authentication; (b) password login with hashed passwords and signed session cookie; (c) OIDC against a local mock; (d) later: Odoo/SSO | `CLAUDE.md` requires an *authenticated* human to approve and send. (a) fits SDLC's "typed name checked against the Users list" precedent (CONFIRMED S12 decision 5, S23 Q1) and keeps Phase 1 small, but cannot satisfy Phase 5's gate. (b) is real but heavier | (a) in Phase 1, explicit that it is not authentication; (b) required before Phase 5 starts; (d) later, per `docs/10` F |
| Test tooling | pytest + FastAPI TestClient + httpx MockTransport; vitest for frontend logic; browser end-to-end tools | Matches SDLC's layers (CONFIRMED `06-testing-strategy.md`). The assistant does not run the UI, so browser e2e would be tests nobody runs; the user's manual check covers the screen | pytest, TestClient, httpx MockTransport, vitest (logic, decoders, rendering of untrusted text); no browser e2e |
| Contract drift guard | Hand-written types; generated OpenAPI types; exported JSON contract fixtures (SDLC S12 decision 9) | Fixtures give a mechanical check the user need not run a browser for | Exported fixtures (script + stale-check test), generated types optional later |
| Lint / format / types | ruff; black; mypy or pyright; eslint; tsc strict | Types are central to "typed contracts"; ruff is a single tool for lint and format; avoid enforcing everything on day one | ruff + mypy (start on `domain/` and `application/` only) + tsc strict + eslint |
| Settings | pydantic-settings reading `.env`; plain `os.environ` | `.claude/rules/integrations.md` and `CLAUDE.md` require env vars; SDLC uses pydantic-settings | pydantic-settings (note: SDLC pinned pydantic `<2.12`, CONFIRMED `requirements.txt`) |
| IDs and time | UUIDv7/ULID; autoincrement; UTC timezone-aware timestamps | `backend.md` requires timezone-aware timestamps and units; internal ids should not leak ordering assumptions | ULID/UUID string ids; UTC timestamps; `Decimal`/minor units; explicit unit-of-measure fields |
| Logging / audit store | stdlib logging with redaction; structlog; audit as a DB table | Audit is a first-class entity (`docs/02` AuditEvent); logs must not hold secrets/PII | DB `audit_event` table (append-only by convention and tested) + stdlib logging with a redaction filter |
| AI runtime | Direct SDK calls; a gateway module in the app (SDLC `backend/app/llm/`); an MCP server | `CLAUDE.md`/`docs/03`: isolate behind an interface; user's rule: IBM ICA unless told otherwise | Port/adapter `ai/` using ICA via httpx, behind a gateway with mock/replay; **not used before Phase 4**; reuse analysis is A5's job |
| Local run / deployment | `start.sh` only; Docker Compose | Docker not installed (CONFIRMED); `docs/03` says Compose "where useful" | `start.sh` only; Compose is out of scope until a real need and install approval |

### 4.1 ADR list (proposed; ADR-000 is the template)

| ADR | Title | Decide by (phase) | Evidence needed |
|---|---|---|---|
| ADR-001 | Architecture style: modular monolith, layers and import boundaries | Phase 0 | `docs/03`; A3 module map; boundary-test feasibility |
| ADR-002 | Backend runtime: language, framework, venv location, tool versions | Phase 0 (before P1-S01) | User's answers to Q3; `myenv` contents checked; sibling conventions |
| ADR-003 | Frontend stack | Phase 0 | Sibling apps (File-Compare/SDLC); list of Phase 1 screens |
| ADR-004 | Persistence: SQLite versus PostgreSQL, and ID/time/decimal conventions | Phase 0 (SQLite for P1-P2); checkpoint at start of Phase 3 | Data model from A3; install options on this machine; concurrency needs; inventory semantics from Phase 0 source-of-truth answers |
| ADR-005 | Schema migrations | Phase 0 | Alembic works in batch mode on SQLite (check docs); two-process start behaviour |
| ADR-006 | Local authentication and roles for the prototype | Phase 0 (needed for P1-S04); revisit before Phase 5 | A4 role matrix and threat model; the "authenticated human" requirement in `docs/06` |
| ADR-007 | Audit event design and redaction | Phase 0 (design), Phase 1 (P1-S05 implements) | A3/A4: event types, fields; PII-in-logs rules |
| ADR-008 | Idempotency, provenance and correlation-ID conventions | Phase 0 | `docs/04` Workflow A, `docs/05` error contract; A3 keys |
| ADR-009 | Background jobs and scheduling | Phase 0 records "defer + trigger"; real decision at Phase 2 planning (retries) and confirmed at Phase 4 (follow-up timing) | Retry/polling requirements from the Odoo feasibility note; list of scheduled behaviours |
| ADR-010 | Integration approach: ports/adapters, Odoo API choice and access mode | Phase 0 (approach and read-only boundary); API version in Phase 2 | A2 research; Odoo version/edition/hosting/entitlement (UNKNOWN, human-supplied); sandbox availability |
| ADR-011 | AI runtime boundary, provider and "no side-effect tools" enforcement | Phase 0 (boundary); details Phase 4 | A5 contracts; ICA access; test that no forbidden tool exists |
| ADR-012 | Test and evaluation strategy, golden-set location and holdout rule | Phase 0 (test layers); Phase 3 (dataset layout) | `docs/08`; A5 plan |
| ADR-013 | Approval binding: draft version and content hash | Phase 0 (design); implemented in Phase 5 | A4 threat model; `docs/06` and `docs/02` ApprovalRecord |
| ADR-014 | Inventory semantics, freshness policy and availability formula | Phase 0 (principles); Phase 3 (formula, depends on the real source system) | Source-of-truth matrix; stand-in owner's freshness threshold, labelled |
| ADR-015 | Email / send boundary and sandbox provider | Phase 0 (boundary); Phase 5 (provider) | `docs/05` communication adapter; test mailbox availability (UNKNOWN) |
| ADR-016 | Repository location, layout and confidentiality | Phase 0 (now) | Section 3.2 trade-offs; the user's decision (Q1) |
| ADR-017 | Local run model and ports (`start.sh`, no Docker) | Phase 0 | Section 3.3-3.4 |
| ADR-018 | Observability, logging and PII redaction | Phase 1 (minimum); Phase 6 (full) | Threat model; audit design |
| ADR-019 | Multi-agent orchestration and MCP adoption | Phase 6 only | Phase 4/5 evaluation showing a measured benefit (`docs/03`, `docs/09` Lab 2C) |

---

## 5. Phase 0 plan

### 5.1 Steps (remaining deliverables from `docs/01` mapped to concrete steps)

CONFIRMED context: `docs/PROJECT-STATUS.md` still reads "Phase 0, Not started", while `docs/PROGRESS.md` records "P0-A analysis and prep-work: IN PROGRESS" (a small inconsistency the hub should fix; per `PROGRESS.md` "fix PROJECT-STATUS first").

| Step | Name | Output | Owner (who produces) | Exit criteria | Maps to docs/01 deliverable |
|---|---|---|---|---|---|
| P0-A | Analysis spokes A1..A6 | `docs/analysis/A1..A6` | Spokes | Six files exist, labelled, with questions | Inputs to all |
| P0-B | Hub synthesis and question round | `docs/analysis/00-synthesis.md`, ranked question list, conflicts resolved | Hub | Conflicts between spokes listed; each question has a recommended default; user has answered or deferred each | Prerequisite |
| P0-C | Stand-in business-owner pack | Current-state and target-state workflow, roles and approval boundary, lead statuses, duplicate rules, SLAs, consent rules, source-of-truth matrix: all drafted as **proposals**, doc 10 worksheet filled in a "stand-in answers" column | Us (drafts), user (stand-in owner confirms) | Every worksheet field is either answered (tagged SIMULATED-OWNER or CONFIRMED-FROM-DOC) or listed as an open blocker; no field is filled with a guess presented as fact | Current/target workflow; source-of-truth matrix; roles |
| P0-D | Requirements list | Prioritised functional and non-functional requirements (traceable to `docs/00` goals) | Us | Each requirement has an ID, priority, source (doc or stand-in), and a testable statement; safety rules appear as non-functional requirements | Prioritised requirements |
| P0-E | Domain model and data dictionary v1 | From A3: entities, fields, states, the separate state machines, invariants; Phase 1 subset marked | Us (A3 + hub) | Phase 1 subset is complete enough to write migrations; unknowns flagged; inventory semantics preserved | Initial domain model and data dictionary |
| P0-F | Integration feasibility note | From A2: Odoo API/version/plan checks, what can and cannot be verified without an instance, test-instance options, blockers | Us (research) + human (instance facts) | Each Odoo/inventory assumption is CONFIRMED (citation), ASSUMED, or a named blocker; the Phase 2 approach is written as "design for an unknown instance" | Integration feasibility notes |
| P0-G | ADRs | ADR-001..019 as in 4.1, with status Proposed or Accepted-as-deferred | Us draft; user accepts | The four ADRs `docs/01` requires (stack, persistence, background jobs, integration approach) are at least Accepted or explicitly deferred with a trigger | ADRs |
| P0-H | Phase 1 backlog | Slice list (section 6) with acceptance criteria; starter doc fixes proposed (A1) | Us | Each slice has tests and a manual check; the user accepts scope | Phase 1 backlog with testable acceptance criteria |
| P0-I | Gate review and acceptance | `phase-gate-review` (fork) report; Phase 0 gate record with stand-in sign-off; `PROJECT-STATUS.md` updated | Gate-reviewer spoke; user | Reviewer outcome recorded (ACCEPT / ACCEPT WITH FOLLOW-UPS / REJECT); the user says "accepted" | Exit gate |

### 5.2 What must come from a human business owner versus what we can produce

| Must come from the human (cannot be invented, per `CLAUDE.md` and `docs/10`) | We can produce (with labels) |
|---|---|
| Odoo version, edition, hosting, API entitlement, modules, test instance, integration user (docs/10 section C) | Odoo documentation research, version-specific API differences, checklists, a "design for unknown instance" adapter contract |
| Which system is authoritative for products, stock, price, lead time; meaning of on-hand and reserved; freshness threshold (section D) | Proposed source-of-truth matrix with every cell marked ASSUMPTION; semantics rules from `docs/02` |
| Real SLAs, follow-up cadence, suppression and consent rules, who approves exceptions (sections A, E) | Defaults as clearly labelled stand-in values, so the system is configurable rather than hard-coded |
| Approver roles; email provider; test mailbox (E) | Role matrix proposal, approval-binding design |
| Data retention, legal, hosting constraints (F) | Privacy-by-default proposals |
| Redacted real samples (leads, catalogue, stock) | Synthetic samples with the same shapes and awkward cases (`docs/08` golden-set list) |
| Acceptance of the gate | Evidence pack and recommendation |

### 5.3 Stand-in business-owner sign-off (honest recording)

Because this is a learning case study, the user will play the business owner. This is allowed but must never be mistaken for validation.

RECOMMENDATION for the record format (file `docs/phase-gates/phase-0-gate-record.md`):
1. A header stating: "Business owner role was played by the project author as a learning exercise. No real manufacturer, Odoo instance, inventory system or customer data was consulted. These are SIMULATED-OWNER decisions."
2. Every owner answer in the worksheet carries a tag: `SIMULATED-OWNER` (stand-in decision), `CONFIRMED-FROM-DOC` (cited source), or `OPEN-BLOCKER`.
3. An **assumptions register** (ID, statement, tag, date, "what would invalidate it", "who would really confirm it"). Items such as "Odoo is the inventory source" or "first response SLA is 4 business hours" are stand-in values, not facts.
4. A sign-off block with two rows kept separate: *Role played* (Business owner, stand-in) and *Actual person* (the author), the date, and the sentence "accepted for building a prototype on synthetic data; not accepted as a statement of any real business's requirements."
5. A "validate before real use" list: everything that would have to be confirmed by a real owner before any real data or any real Odoo is touched (this is the checklist for the first time `CLAUDE.md` rule "Do not access production Odoo..." could ever be relaxed).
6. The UI shows a persistent SYNTHETIC / SIMULATED chip (consistent with SDLC rule 9) and the README repeats the statement.
7. The `phase-gate-review` spoke judges the gate against this honest framing; it must not pass a criterion that depends on a real fact (for example "Odoo assumptions confirmed") as "confirmed" when it is only stand-in. It can pass it as "explicitly marked as a blocker", which is the exit-gate wording in `docs/01` ("confirmed or explicitly marked as blockers").

---

## 6. Phase 1 draft slice breakdown

Phase 1 scope and acceptance criteria are CONFIRMED from `docs/01` (Phase 1): application skeleton and local environment; canonical lead, company/contact, product, requirement and activity records; synthetic seed (customers, leads, products, inventory snapshots); lead inbox/detail and a manual lead-entry form; show source, status, owner, last activity and outstanding information; basic authentication/roles only to the extent agreed. Acceptance: create, view, search and update a synthetic lead; source and external reference retained; validation rejects malformed or incomplete fields; repeatable seed with no real data; core unit and API tests pass; no external integration or outbound communication.

Sizing guide: S = under about 150 lines of production code and few files; M = a coherent module; L = backend plus frontend. Every slice is meant to fit one working session; an L that does not fit should be split.

Not in Phase 1 (do not pull forward): Odoo/web adapters, duplicate detection, requirement extraction, product matching, inventory display logic beyond reference seed, follow-up rules, drafts, approvals, sending, any AI call.

Order is set for earliest visible end-to-end value: the user sees seeded leads in a browser at S03.

| ID | Slice | Goal | In scope | Out of scope | Tests that gate it | Depends | Size | User's manual check |
|---|---|---|---|---|---|---|---|---|
| P1-S01 | Scaffold, harness and first guards | Repo skeleton, `start.sh`, health endpoint, empty frontend shell, test harnesses, first safety guards | `backend/app` factory + `/api/health`; Vite React TS shell showing a SYNTHETIC banner; `pytest.ini`, `conftest.py` with a **network blocker** (tests cannot open sockets); `.gitignore` and `.env.example`; `scripts/check_safety_guards.py`; start script per 3.4 | DB, any feature, launcher card | Health returns 200; **forbidden-surface test**: no route in the OpenAPI schema and no function/class/module in `app/` whose name matches `send_email|send_message|reserve_stock|confirm_order|set_price|apply_discount|execute_odoo|raw_sql`; **repo secret/PII scan test** (no `.env*` other than `.env.example`, no key-shaped strings, fixtures use only reserved example domains and obviously fake phones); **import-boundary test** (domain does not import fastapi/sqlalchemy/httpx); network-blocker self-test | A6 decisions ADR-002/003/016/017 accepted | M | Run `start.sh`, open the page, see "SYNTHETIC DATA" banner and a healthy status. Confirm Ctrl+C frees both ports |
| P1-S02 | Database, domain records and seed | Canonical tables and repeatable synthetic data | Alembic baseline; tables for lead, company, contact, product, product_variant, inventory_snapshot (reference only), requirement (empty shell), lead_activity; provenance columns (`source_system`, `source_record_id`, `source_received_at`, `ingested_at`); unique `(source_system, source_record_id)` constraint; `scripts/seed.py` generating a fixed synthetic set including awkward cases (missing email, unknown stock, stale snapshot, same name different company) | Any API/UI, duplicate resolution logic, audit | Seed is **deterministic** (run twice -> identical rows, no duplicates); migration up from empty works on a fresh file DB; constraint rejects duplicate source key; **synthetic scan** over the seed; inventory fields are nullable and `status` enum includes `unknown/stale/unavailable/conflicting`; unit tests on domain invariants (lead state vocabulary exists, separate from communication/inventory states) | S01 | M | Run the seed command (or first `start.sh`); open the DB file in a viewer if wanted, or trust the next slice |
| P1-S03 | Lead read API and inbox UI | **First end-to-end value**: seeded leads visible in a browser | `GET /api/leads` (list with pagination, status/owner/source filters, text search), `GET /api/leads/{id}`; frontend inbox table and read-only detail: source, status, owner, last activity, outstanding information placeholder; empty/loading/error states; contract fixtures export + stale-check test | Create/update, roles | API tests: list, filter, search, empty result, unknown id (404 with standard error body), pagination bounds; vitest: decoders on contract fixtures; vitest: **untrusted text** (a seed lead whose description contains HTML and "ignore previous instructions") renders as plain text; contract fixture freshness test | S02 | L | Open the inbox, see about 15 synthetic leads, search for one, open it, confirm the odd seeded cases look sensible |
| P1-S04 | Actor identity and role permissions | Who is acting, what each role may do, enforced in code | Roles per `docs/00` (sales rep, manager, inventory user, admin, system identity); per ADR-006 an acting-user session (no password; labelled as not authentication); permission table as data; a single `require(permission)` dependency; `GET /api/me`; user switcher in the UI; `communication.approve_send` and similar permissions **exist in the table but map to no route** | Create/update endpoints, password login, any send path | Deny-by-default test; each role's allowed/denied matrix test; request without actor -> 401/403; role cannot be elevated by a header/body field; permission names match the A4 role matrix; test that **no role holds a permission the code never uses** (catches stray power); system identity cannot be used as a human actor | S03; ADR-006; A4 matrix | M | Switch user in the UI; see role label; confirm a read-only role cannot see edit buttons (once S06 exists) |
| P1-S05 | Audit event writer | Every state change leaves an audit event | `audit_event` table; writer in the application layer; fields actor, action, target type/id, timestamp (UTC), correlation id, outcome, before/after **summary**; redaction rules (no free text bodies, no emails in full, no secrets); audit read endpoint (admin/manager) | Retention, export, full observability | Writer unit tests; **redaction tests** (free text and secret-shaped strings never appear in an event); append-only test at repo level (no update/delete function exists); correlation id propagated from the request; actor required | S04 | S | Not visible except via the audit read endpoint; check via the API docs page after S06 |
| P1-S06 | Lead create API | Manual lead creation with validation, provenance and idempotency | `POST /api/leads` (source_system `manual`; source_record_id generated or supplied); validation rules (required title, contact channel, length limits, email format); idempotent replay; audit event; permission `lead.create` | UI form, duplicate **suggestions** (Phase 2), AI | Success; each validation failure (missing, whitespace-only, over-long, malformed email); **replay returns the same lead, no second row**; permission denied; audit event written without the free text; injection text stored verbatim; error body uses the standard categories (`validation`, `permission`, `conflict`) | S05 | M | Use the API docs page to post a lead, then see it in the inbox; post it again and see no duplicate |
| P1-S07 | Manual lead-entry form | The UI for S06 | Form with client-side "empty field" checks only; server errors shown verbatim as text; required-field markers; success lands on the new lead; hidden for roles without create | Draft-from-text, requirement extraction | vitest: field validation messages, server error display, role-gating of the button, untrusted text escaping; contract fixtures for create | S06 | M | Enter a lead with a messy description and an odd unit; see it appear; try an invalid email; try as a read-only user |
| P1-S08 | Lead update and status workflow | Edit and move a lead through a deterministic lifecycle | `PATCH /api/leads/{id}` (title, description, owner, priority), status transitions through a state-machine module (only the Phase 1 subset of the `docs/02` vocabulary: `new`, `triage`, `needs_information`, `qualified`, `on_hold`, `closed`); owner reassignment; optimistic concurrency (version field); audit events; UI edit and status control | Statuses that belong to later phases (`product_review`, `inventory_checked`, `draft_ready`, `approved`, `sent`) | Valid and invalid transitions table-tested; stale version -> `conflict`; permission per role (e.g. only manager may reassign); lead status never alters any communication or inventory status (none exist, but a test pins that the states are separate types); audit before/after summaries | S06, S07 | L | Change status and owner; try an illegal move and read the message; open the same lead in two tabs and see the conflict message |
| P1-S09 | Activities, last activity and outstanding information | Show what is missing and when something last happened | Add internal notes/activities (`LeadActivity`); `last_activity_at` computed deterministically; **outstanding information** computed by deterministic rules from required fields (contact channel, quantity/unit blank, delivery location unknown) shown as a list on the detail page; "unknown" kept distinct from "zero" | Extraction by AI (Phase 4); follow-up scheduling and due dates (Phase 4) | Rules unit tests (each missing field -> a line, none missing -> empty); activity add permission and audit; **a note is not a customer contact** (types separate; test that adding a note does not change a `contacted` flag/status); last-activity ordering | S08 | M | Add a note; watch last activity change; clear a field and see it listed as outstanding |
| P1-S10 | Product and inventory reference view (OPTIONAL, user to confirm Q6) | Prove the inventory semantics rules on the screen, using seeded data only | Read-only product list and detail; stock block always showing source, location, quantity semantics (on-hand vs reserved vs available-to-promise as separate fields), `checked_at`, status chip; unknown/stale shown as such, never as 0 or available | Any live inventory, availability calculation across sources, matching a lead to a product | API tests that nullable quantities stay null; **never converts null to 0 or "available"** (backend and vitest); stale snapshot flagged by a deterministic freshness rule using an injected clock; "available-to-promise" is displayed only when the field is supplied (not computed from on-hand) | S03 | M | Open the seeded product with unknown stock and one with stale stock; confirm the screen says unknown/stale, never zero |
| P1-S11 | Roles in the UI and polish | Make the permissions visible and the screens robust | Buttons disabled with the server's reason; empty/error states; keyboard and labels basics (`frontend.md`); manager-only audit viewer page (optional) | New features | vitest on permission-gated UI; contract fixtures complete; whole suite green | S04..S10 | S | Switch through each role; confirm what each can and cannot do |
| P1-S12 | Phase 1 hardening and gate evidence | Close the phase honestly | Break-one-thing sweep over safety-critical code (idempotency constraint, permission check, state machine, redaction, unknown-vs-zero, forbidden-surface guard); security-review spoke on the whole app; negative-test inventory; `PROJECT-STATUS.md` update; evidence pack; launcher card; the `phase-gate-review` spoke | New behaviour | Sweep result recorded (all caught or survivors fixed with new tests); full suite summary line; evidence pack lists each Phase 1 acceptance criterion with its test name | S01..S11 | M | Walk the acceptance list from `docs/01` Phase 1 with the evidence pack; say "accepted" or list defects |

Count: **12 slices**, in this order: S01 scaffold -> S02 DB + seed -> S03 read API + inbox UI -> S04 roles -> S05 audit -> S06 create API -> S07 entry form -> S08 update + status -> S09 activities + outstanding info -> S10 product/stock view (optional) -> S11 UI roles/polish -> S12 gate.

Dependency sketch: S01 -> S02 -> S03 -> S04 -> S05 -> S06 -> S07 -> S08 -> S09; S10 branches from S03; S11 and S12 close.

**Where the safety rules get their first tests**

| Rule (`CLAUDE.md`) | First test | Slice |
|---|---|---|
| No autonomous send; no AI-callable `send_email`, `send_message`, `reserve_stock`, `confirm_order`, `set_price` | Forbidden-surface guard over OpenAPI and source names | S01 |
| Synthetic data, no PII/keys/production exports | Repo secret/PII scan; seed scan | S01, S02 |
| No external contact in tests | Socket blocker in `conftest.py` | S01 |
| Domain independent of frameworks | Import-boundary test | S01 |
| Preserve provenance; idempotent intake | Unique source key; replay test | S02, S06 |
| Unknown inventory is not zero or available; semantics not blurred | Nullable fields, status enum; UI never shows zero | S02, S10 |
| Untrusted content is data | Stored verbatim and rendered as text | S03, S06, S07 |
| Enforce permissions in code | Deny-by-default; role matrix | S04 |
| Audit without leaking PII | Redaction and append-only tests | S05 |
| Draft, approved and sent are separate states | Separate state types pinned by test (the first two types arrive in Phase 5; lead/activity separation is pinned in S08/S09) | S08, S09 |
| Approval binds to exact draft version; edit invalidates approval; send blocked without approval or for suppressed recipients | Not testable until Phase 5; only the permission rows exist in S04. Written into the Phase 5 plan | Phase 5 |
| Never invent price, discount, lead time, spec | No such fields are populated by code in Phase 1; test that API schemas have no `price`/`discount`/`delivery_date` commitment field on lead or draft objects (they appear in Phase 3 as sourced, nullable facts) | S02 |
| Fuzzy match is not a confirmed match | Phase 2 and 3 (S02 only avoids any `confirmed` default) | Phase 2-3 |

---

## 7. Testing and quality strategy at the process level

### 7.1 What the SDLC Workbench did (CONFIRMED from `06-testing-strategy.md` and `PROGRESS.md`)

Layers: unit, adapter (`httpx.MockTransport`), component (FastAPI TestClient with a temp DB), sandbox, scenario, frontend logic (vitest, not rendering), replay end-to-end, an opt-in live smoke script, and manual by the user. Rules: unit tests never touch the network or a real model; every step has a tests list; execution beats claims; deterministic by construction (injected clock and ID generators); "report real output"; coverage is not a target. Verification extras: mutation scripts (`backend/scripts/mutation_check.py`, `frontend_mutation_check.py`, `scripts/mutants/`) and "break-one-thing" claims; contract fixtures exported from the backend with stale-checks (S12 decision 9); a demo recorder with a "--check" mode. Scale reached: backend 5,752 and frontend 2,543 tests (2026-11-23).

### 7.2 Worth repeating for ForgeFlow (RECOMMENDATION)

1. **Network blocker, injected clock and ID generator** from day one (cheap, prevents flaky freshness tests, protects the "no external side effects" rule).
2. **Contract fixtures** exported from the backend and decoded by vitest. The user does not run a browser during development, so this is the only mechanical guard against screen/server drift. Keep.
3. **Break-one-thing checks, but scoped**: only on code that carries a rule from `CLAUDE.md` (idempotency, permission checks, state machine, redaction, unknown-vs-zero, later: approval binding and send gate, consent, freshness). Run with a baseline guard (abort unless the unbroken copy is green); expect the test named in the step spec to fail, not any test. The SDLC correction is the key lesson: its first claimed results (20/20, 25/25...) were invalid because one unrelated test failed regardless and the runs stopped at the first failure (CONFIRMED, `PROGRESS.md`). Also keep the "stale mutant definitions silently skipped" lesson: the sweep must fail loudly if a mutant no longer applies.
4. **Definition of done with real suite numbers**: paste the actual summary line in the step Outcome, include skip counts.
5. **Honest labelling and "simulated" chips.**
6. **A repo scan test** for secrets/PII shapes in fixtures (SDLC `tests/test_demo.py` scans recordings; CONFIRMED in `.gitignore` comment).
7. **Lessons of the form "when a rule replaces a label, grep every place the label is shown"** (SDLC S23 bug): record in the step spec.

### 7.3 Overkill for ForgeFlow (RECOMMENDATION)

- Mutation sweeps over everything, or a target of thousands of tests. ForgeFlow needs enough tests to demonstrate each safety rule and each acceptance criterion, not volume.
- Record/replay infrastructure for model calls and a demo recorder before Phase 4; build it when the first AI capability exists (A5 covers reuse).
- Hand-written migration runner, a 65-setting configuration screen, usage dashboards, logs tabs, document templates and export features (SDLC-specific).
- Browser end-to-end tests (the user is the browser).
- Mega status rows. Keep the progress log scannable.
- Spokes for every step (section 2.8).

### 7.4 Coverage of the starter's Definition of Done (`CLAUDE.md`)

| Definition-of-done item | Covered by | Gap |
|---|---|---|
| Acceptance criteria are met | Step spec "Acceptance criteria" (AC1..), mapped to tests | None |
| Relevant automated tests pass; new behaviour has tests | Tests table; full suite; summary line in Outcome | None |
| Validation, empty, error and permission cases considered | Negative tests subsection and Safety checklist in the template | The user must check these are written; the hub checks them (2.7 step 3) |
| Logs/audit events do not leak secrets or unnecessary PII | P1-S05 redaction tests; repo scan; reviewer spoke | Operational log content is tested only where code writes logs; add a log-capture assertion in tests that write logs |
| Documentation and `PROJECT-STATUS.md` updated | Step Outcome, PROGRESS row, status at phase boundary | Starter says update PROJECT-STATUS after every accepted session; the proposed rule updates it at phase boundaries and ADR changes, with PROGRESS row each step. Confirm with user (Q9) |
| No unauthorised external side effects occurred | S01 network blocker and forbidden-surface guard; manifest check; the assistant never runs the app | Live tests are out of the assistant's reach by design |

---

## 8. Risks to the delivery

| ID | Risk | Likelihood / impact (ASSUMPTION) | Mitigation |
|---|---|---|---|
| R1 | **Scope creep** (pulling Phase 2+ in: duplicate detection, a "just a quick Odoo adapter", AI extraction in the lead form) | High / high | The "not in Phase 1" list in section 6; each spec's Out-of-scope; adversarial reviewer checks for later-phase behaviour (`phase-gate-review` item 4); user says go for each step |
| R2 | **Ceremony overload** (SDLC reached about 45 step specs and a `PROGRESS.md` that is hard to resume; a one-person case study can drown in paperwork) | High / medium | One-page S specs, short PROGRESS rows, skills to fill templates, spokes only when 2.8 allows, no sweeps beyond safety code |
| R3 | **AI-feature temptation too early** (the learning goal is CCAR-F capabilities, so the AI parts are attractive) | High / medium | Phases 1-3 have zero model calls; dataset-only preparation is a separate user decision (Q8); `docs/09` labs are scheduled with their phases; the forbidden-surface guard exists from S01 |
| R4 | **Odoo access not available** (no instance, version unknown, API entitlement unknown; Docker and PostgreSQL not installed here, so a local Odoo is non-trivial; UNKNOWN whether the user has any instance) | High / high for Phase 2 | Phase 0 records it as a named blocker (acceptable under the exit gate); Phase 2 designed against a documented adapter contract plus in-memory fakes labelled SIMULATED; contract tests from documentation examples; never claim "integration verified"; user decides in Phase 0 whether a trial instance is wanted |
| R5 | **Stand-in owner bias** (the user answers as owner, so assumptions look confirmed) | Medium / medium | Section 5.3 tags, assumptions register, "validate before real use" list, gate reviewer instructed not to upgrade a stand-in to confirmed |
| R6 | **Spoke over-confidence and conflicting edits** | Medium / high | Ownership manifest, handoff contract, hub runs tests, break-one-thing on safety code, `git status` manifest check |
| R7 | **Test-passing theatre** (tests that assert nothing; weakening tests to go green) | Medium / high | `tests.md` rules, test author independent of implementer for safety slices, break-one-thing, "never change a test to make code pass" |
| R8 | **Single-person bottleneck**: the user is the only manual tester | High / medium | Five-item manual checks; contract fixtures reduce UI risk; slices small; S03 gives early visible value |
| R9 | **Public exposure of planning data or DB if kept in the lab repo** | Medium / high | Recommendation to use a private repo (3.2); otherwise ignore `*.db`, scan tests, review before any push to `main` |
| R10 | **Environment drift** (shared `myenv` upgraded by siblings; unpinned packages: SDLC had to pin `pydantic<2.12`) | Medium / medium | Q3 decision; pin versions in `requirements.txt`; do not install without the user's OK |
| R11 | **Port clash** (ports already clash between ClearFrame and SDLC Workbench; ForgeFlow's `free_port` could kill a sibling) | Medium / low | Use 8100/5280; safer free-port logic; launcher card lists ports |
| R12 | **Session continuity** (context loss between sessions) | Medium / medium | `PROGRESS.md` handoff format from `PROJECT-STATUS.md`; each step spec's Outcome; hub never relies on conversation history |
| R13 | **Doc inconsistencies in the starter** (A1's area; for example `PROJECT-STATUS.md` says Phase 0 not started while `PROGRESS.md` says P0-A in progress) | Medium / low | Hub reconciles after A1; user approves edits to starter files |
| R14 | **Data model churn** after P1 seed (inventory semantics decided late) | Medium / medium | Keep inventory tables reference-only in P1; ADR-014 principles in Phase 0; migrations under Alembic from S02 |
| R15 | **Security regression in later phases that P1 cannot test** (approval binding, consent) | Medium / high | Written into the Phase 5 plan now; permission rows exist from S04; ADR-013 designed in Phase 0; security-review before Phase 2 and 5 |

---

## Questions for the user (ranked; each with a recommended default)

1. **Where should ForgeFlow live?** Own private repo at `/Users/paragjain/dev-works/ForgeFlow` versus a top-level folder in the public lab repo. *Default: own private repo, created before any code (section 3.2).* The planning files move with it.
2. **May you act as the stand-in business owner for the Phase 0 gate, with every answer tagged SIMULATED-OWNER and the gate record worded as in 5.3?** *Default: yes.* Alternative: wait for a real contact (blocks progress).
3. **Python venv:** your standing preference is `/Users/paragjain/dev-works/myenv`; SDLC Workbench moved to its own `.venv` and records that `myenv` "is not used by this project any more". *Default: follow the standing preference (`myenv`), with `start.sh` reading `FORGEFLOW_VENV` so it can change; pin versions; no installs without your OK; revisit at ADR-002.* Dev tools (ruff, mypy, pytest-asyncio) may not be installed there (UNKNOWN).
4. **Database for Phases 1-2:** SQLite (no install) with Postgres-compatible discipline, or install PostgreSQL now? *Default: SQLite; Postgres checkpoint at the start of Phase 3 (ADR-004).*
5. **Authentication in Phase 1:** a "choose a user" session labelled as not real authentication, with real password login required before Phase 5? *Default: yes (ADR-006).*
6. **Include P1-S10 (read-only product and stock view with seeded data)?** *Default: yes, small; it is the first place the "unknown is not zero" rule is tested on screen.* Skipping it defers that test to Phase 3.
7. **Ports 8100 / 5280, and `start.sh` freeing a port only when the listener is ForgeFlow's own?** *Default: yes.* (Separately: ClearFrame and SDLC Workbench both claim 8090/5270; not ForgeFlow's problem, but you may want to know.)
8. **May dataset-only work for the AI evaluation (synthetic labelled enquiries, `docs/09` Lab 4A) start before Phase 4, with no model calls?** *Default: no, keep it in the Phase 3 end/Phase 4 start so phase discipline holds; reconsider if Phase 1-2 finish quickly.*
9. **Status-file cadence:** `PROGRESS.md` row after every step; `PROJECT-STATUS.md` at phase boundaries and when an ADR is accepted (the starter says after every substantial session). *Default: as proposed here; tell me if you want the stricter starter rule.*
10. **Step-spec size:** full template for M/L, one-page short form for S. *Default: yes.*
11. **Spokes at build time:** only for L slices and for reviews (security, adversarial, phase gate); not for S slices or scaffolding. *Default: yes (2.8-2.9).*
12. **May the hub update the starter's `CLAUDE.md` with the working-rules section (1.4) and fix the A1 inconsistencies after your review?** *Default: yes, after you read the draft.*
13. **Launcher card at the end of Phase 1** (and, if the repo is private and outside the lab, using a relative `dir`)? *Default: yes at S12.*

## Items the hub should double-check

1. **Port clash already existing:** `launcher/config.json` gives ClearFrame 8090/5270; `SDLC-Workbench/start.sh` (CONFIRMED) also uses 8090/5270. ClearFrame is untracked and its launcher entry is uncommitted (`git status`/`git diff` showed it). Confirm which is current before finalising ForgeFlow's 8100/5280 and check nothing else uses 8100 or 5280 (I grepped `start.sh` files, not every config).
2. **Launcher relative `dir`:** I confirmed `app_dir="$ROOT/$dir"` in the lab `start.sh` but did not test `../ForgeFlow`, and did not read `launcher/index.html`, which may treat `dir` differently (for example status checks or icons).
3. **Is GitHub Pages still serving the lab repo's `main`, with the profile-site workflow pushing there?** My source is a memory note from 2026-10; re-verify before relying on the exposure argument in 3.2.
4. **`myenv` contents:** I filtered `pip list` for nine packages; ruff, mypy, pytest-asyncio, apscheduler could be installed under different checks. Verify before assuming they are missing.
5. **Docker and PostgreSQL absence:** based on `docker --version` and `which psql postgres` here; confirm with the user whether they have another machine or a cloud DB in mind.
6. **SDLC numbers quoted** (backend 5,752, frontend 2,543; 45+ step specs listed in `docs/steps`) are from `PROGRESS.md` of 2026-11-23 and the directory listing; I did not run those suites.
7. **`PROJECT-STATUS.md` versus `PROGRESS.md`:** the former says Phase 0 "Not started", the latter says P0-A "IN PROGRESS". Fix `PROJECT-STATUS.md` first, per `PROGRESS.md`.
8. **Layer naming:** `docs/03` has Presentation / Application / Domain / Infrastructure; the brief to me named domain/application/integrations/presentation. I split Infrastructure into `integrations/` and `persistence/`. Check the other spokes (A3, A5) use the same module names so their folder references agree with section 3.1.
9. **Phase 1 slice list overlaps other spokes:** A3's "smallest Phase 1 subset" (entities, states) and A4's role matrix feed S02, S04 and S08. If they disagree with the entity list or the status subset I used (`new, triage, needs_information, qualified, on_hold, closed`), the slice table needs updating. The status subset is my ASSUMPTION, taken from `docs/02` "suggested lifecycle (validate with the business)".
10. **Slice count and order** (12; earliest visible value at S03) is my judgement; if A4 wants roles earlier (before any write), S04 and S05 already precede the first write (S06); check that A4 agrees audit should follow roles rather than precede them.
11. **Forbidden-surface guard** (S01): name list taken from `CLAUDE.md` plus a few synonyms I added (`apply_discount`, `execute_odoo`, `raw_sql`, from `docs/06` and `docs/07`). Ask A4/A5 whether the list should be broader or driven by a registry of AI tools rather than names.
12. **Stand-in sign-off wording** (5.3) is mine; the user or the hub may want legal-sounding wording avoided, since it is a learning case.
13. **Spoke cost figures** are UNKNOWN; no data exists in this repo. The "record spoke count per slice" suggestion is the proposed way to learn it.
