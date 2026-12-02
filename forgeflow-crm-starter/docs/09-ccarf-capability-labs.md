# 09 — CCAR-F Capability Labs

This document turns ForgeFlow into a practical learning environment. The goal is not to add agentic complexity everywhere. The goal is to prove when a Claude capability is useful, measure its behaviour and understand its failure modes.

## Lab principles

- Use synthetic data and mocked integrations until access is approved.
- Start with the simplest architecture that works. Add agents, MCP or asynchronous processing only when a lab demonstrates a reason.
- Define expected behaviour before writing prompts or code.
- Keep a small labelled evaluation set and report both successful and failed cases.
- Never use a successful demo run as proof of production readiness.

## Domain 1 — Agentic architecture and orchestration

### Lab 1A: Dynamic coordinator routing

Give the coordinator three enquiry types:
- Simple: "Do you manufacture stainless steel fasteners?"
- Moderate: "Can you supply 2,000 M12 stainless steel bolts to Pune next month?"
- Complex: an enquiry with several products, custom specifications, certifications, a delivery deadline and multiple attachments.

Expected behaviour:
- Simple enquiries use a direct lookup/response path without invoking every agent.
- Moderate enquiries use requirement extraction, catalogue lookup and inventory lookup as needed.
- Complex enquiries may use independent specialist investigations and a coordinator synthesis step.
- The coordinator records why each capability was invoked and why unnecessary work was skipped.

Compare dynamic coordinator selection with a fixed routing table. Measure latency, tool calls, token usage, completeness and unsupported claims.

### Lab 1B: Fan-out/fan-in versus adaptive investigation

- Create a task with 12 independent product/specification documents. Have the coordinator delegate subsets in parallel, then aggregate results.
- Create a separate unfamiliar enquiry where the required investigation path is unknown. Let the agent discover dependencies and generate follow-up tasks as evidence emerges.

Expected learning: parallelism is an execution pattern; adaptive decomposition determines what work should happen next. They can be combined but are not interchangeable.

### Lab 1C: Error propagation

Simulate one subagent timing out after partial results. Verify that the coordinator receives failure type, attempted operation, partial evidence, retryability and alternative approaches. Ensure a valid empty result is not confused with a failed lookup.

## Domain 2 — Tool design and MCP integration

### Lab 2A: Tool interface quality

Create two versions of the product lookup tool:
- Version A: vague name/description and generic parameters.
- Version B: precise purpose, inputs, outputs, boundaries, examples and typed schema.

Run the same representative requests through both. Compare wrong-tool selection, missing parameters and clarification rate.

### Lab 2B: Least-privilege tool distribution

Give the requirement analyst only the tools needed to read lead context and extract requirements. Give the inventory capability only read-only inventory lookup. Give the draft composer verified facts and draft storage. Confirm no runtime agent can send external messages or reserve stock.

### Lab 2C: MCP decision

Build a mocked adapter first. Decide whether an MCP server adds value for Odoo or inventory integration. If an MCP server is implemented, expose narrowly scoped tools/resources and document authentication, transport, permissions and failure contracts. Do not create an MCP server merely to demonstrate MCP.

## Domain 3 — Claude Code configuration and workflows

### Lab 3A: Instruction hierarchy

Place personal coding preferences in user-level instructions, common project conventions in the repository `CLAUDE.md`, and backend/frontend/test conventions in path-scoped `.claude/rules/` files. Ask Claude to explain which rules apply to a sample file.

### Lab 3B: Skills

Create or use the supplied `phase-discovery`, `phase-planning`, `implementation-slice`, `phase-gate-review` and `security-review` Skills. Compare an on-demand Skill with a rule that should always apply.

### Lab 3C: Plan versus direct execution

Give Claude one small, fully specified bug fix and one cross-module workflow change with unknown dependencies. Check that it does not over-plan the simple change or blindly execute the complex one.

## Domain 4 — Prompt engineering and structured output

### Lab 4A: Requirement extraction

Create a labelled dataset of 30–50 synthetic product enquiries with varied units, missing fields, ambiguous specifications, multiple products and spelling variations. Define a JSON schema and few-shot examples. Measure field-level accuracy and missing-information detection.

### Lab 4B: False-positive reduction

Create examples of valid and invalid product matches. Define explicit criteria for hard constraints and soft similarities. Measure false positives and false negatives. Disable or revise a noisy category rather than hiding the problem with a generic "be careful" instruction.

### Lab 4C: Semantic validation and retry

Test values that are schema-valid but semantically incorrect (e.g., quantity/unit mismatch, impossible date, stock calculation inconsistency). Validate in deterministic code; retry with exact feedback only when correction is possible. Preserve null/unknown when the source does not contain the fact.

### Lab 4D: Draft quality evaluation

Score generated drafts for factual support, correct recipient/context, useful question/CTA, tone and absence of invented stock/price/lead time. Keep a holdout set that is not used to tune prompts.

## Domain 5 — Context management and reliability

### Lab 5A: Persistent facts versus summarised history

Create a long synthetic enquiry thread. Compare a plain conversation summary with a summary plus persistent structured facts (lead ID, SKU, quantities, delivery date, consent, inventory snapshot and commitments). Measure which exact facts survive context compaction and session restart.

### Lab 5B: Scratchpad and resumability

Run a multi-step product-research task, persist verified findings and a task manifest, interrupt the process, then resume. Confirm completed work is not needlessly repeated and incomplete work is clearly identified.

### Lab 5C: Provenance and uncertainty

Supply two sources with different stock figures or product specifications. Ensure the synthesis preserves both sources, timestamps and methodology, flags the conflict and does not average or silently select a value.

### Lab 5D: Human review and confidence calibration

Create a labelled set of extraction results. Compare model-reported confidence with actual correctness by field and enquiry type. Sample high-confidence results as well as low-confidence results. Route high-impact uncertain fields to humans.

## Lab report template

For each lab, record:
- Hypothesis.
- Dataset and scenario design.
- Baseline approach.
- Experimental approach.
- Metrics and results.
- Failure examples.
- Cost/latency implications.
- Decision: adopt, revise or reject.
- What evidence would be needed before production use.
