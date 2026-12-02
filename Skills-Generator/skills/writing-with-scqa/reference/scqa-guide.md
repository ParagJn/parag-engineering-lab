# SCQA Guide

## Contents

- The four elements: criteria, include, exclude
- Choosing a pattern
- Building the body
- Common failure modes
- Length guidance by format
- Pre-delivery checklist

## The four elements: criteria, include, exclude

### Situation

The stable context the reader already accepts as true. It earns agreement before tension appears.

- Include: current state, relevant background, shared goals, recent facts the reader knows.
- Exclude: problems, surprises, opinions, recommendations, history the reader does not need.
- Test: would the reader nod at every sentence? If a sentence makes them frown, it belongs in the Complication.
- Length: just enough to place the reader. Usually 1–2 sentences.

### Complication

The change, constraint, or tension that makes the Situation insufficient. It creates the need for the piece.

- Include: what changed, what broke, what deadline or cost appeared, what the reader cannot do now. Prefer specifics (numbers, dates, consequences).
- Exclude: restating the Situation in negative words, vague worry ("things are getting harder"), solutions.
- Test: does it explain why the status quo cannot continue? Does it make the Question feel unavoidable?

### Question

The single question the Complication raises in the reader's mind. It is usually implicit in consulting writing but must be explicit in the outline.

- Phrase it from the reader's point of view: "How do we...", "Should we...", "What should we do about...".
- It must end with a question mark in the outline, so the checker and the reader both see it.
- Exactly one. Several questions mean the piece is trying to do several jobs.
- Test: if you read only C then Q, does Q follow naturally? Could the Answer be a direct reply?

### Answer

The recommendation or insight that resolves the Question.

- Include: the recommendation stated as a position, plus the headline reason or the key number if it fits.
- Exclude: evidence and detail (these go in the body), hedging that avoids a position, a different topic than the Question.
- Test: remove the Question and the Answer should still read as a clear, complete statement. With the Question restored, it should fit exactly.

## Choosing a pattern

| Pattern | Order | Use when |
|---|---|---|
| Standard | S, C, Q, A | Persuasion, teaching, narrative, blog posts, pitches to a reader who needs to be brought along |
| Answer-first | A, S, C, Q | Senior or time-poor readers, status updates with a decision, executive summaries. The Answer leads; S, C, Q then show why it is right |
| Question-first | Q, S, C, A | The reader already holds the question (an RFP, a stakeholder who asked "what should we do about X?"). Restate the question, give the minimum context, then answer |

Notes:
- In Answer-first, the Q still appears (briefly) after the Complication so the body has a clear target. In delivered prose it may be folded into the lead-in to the body.
- Do not mix patterns inside one opening.
- When the audience is unknown, default to standard order for external readers and Answer-first for the user's manager or executives.

## Building the body

The opening promises an answer to one Question; the body keeps the promise.

1. Write the key line: the Answer in one sentence, as it will head the body.
2. Add 2–4 supports (three is the default) that together justify the key line. Each support is a reason, a step, or an option compared, not a new topic.
3. Order supports by one logic: importance, time, or structure (for example cost, risk, effort). State the logic in the support headings.
4. Each support is a claim sentence first, followed by evidence (data, example, source).
5. Check the pyramid: every support answers "why should I accept the Answer?" and every sentence of evidence backs its support.
6. End with the next step or decision requested when the format is a proposal, memo, or status update.

Detail not needed to defend the Answer goes to an appendix or is cut.

## Common failure modes

| Failure | Symptom | Fix |
|---|---|---|
| Long Situation | Opening is mostly background; the tension appears in paragraph three | Cut to what the reader already accepts and needs for orientation; move history to the body |
| Complication restates Situation | "We have a lot of tools. Tools are everywhere." No change or consequence | Name what changed, what it costs, or what deadline applies |
| Answer does not match Question | Q asks "how", A says "we should think about it" or answers "why" | Rewrite whichever is wrong so A replies directly to Q |
| Multiple Questions | Two or more "?" sentences in the Question | Pick the one the Answer resolves; move others to the body |
| Problem in the Situation | Words like but, however, unfortunately, issue, risk in S | Move that sentence to C |
| Solution in the Complication | C already recommends something | Keep C to the tension only |
| Vague Answer | "Let's talk about tools", "here are some thoughts" | State the position or the specific insight promised |
| Invented specifics | Figures not in the source | Remove or flag as a gap for the user to fill |
| Labels left in prose | "Situation: ..." appears in the email | Strip labels unless the user asked to keep them |

## Length guidance by format

| Format | Per element | Whole opening |
|---|---|---|
| Email | 1 sentence, at most 2 | 3–5 sentences |
| Memo or one-page proposal | 1–3 sentences | One paragraph to a short block of four lines |
| Executive summary | 1–3 sentences | Fits above the fold of the first page |
| Report introduction | Up to one short paragraph | Up to one page |
| Blog post | 1–2 sentences | First 80–120 words |
| Slide deck | One slide or one headline-plus-line per element | 3–4 slides, or one summary slide for Answer-first |

For anything beyond these limits, pass `--max-words` to the checker with a justified number.

## Pre-delivery checklist

```
- [ ] Situation contains only facts the reader already accepts
- [ ] Complication states a specific change, tension, or consequence
- [ ] Exactly one Question, phrased from the reader's point of view
- [ ] Answer replies directly to that Question and takes a position
- [ ] Order matches the declared pattern
- [ ] Every figure and fact comes from the user's material
- [ ] Body supports (2–4) each justify the Answer
- [ ] Length fits the format
- [ ] Labels removed from the final prose unless requested
- [ ] Checker returned status "pass"; remaining warnings are intentional
```
