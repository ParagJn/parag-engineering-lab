---
name: writing-with-scqa
description: Structures writing and presentations with the SCQA framework (Situation, Complication, Question, Answer). Drafts new content or restructures existing drafts into an SCQA opening, then checks that each element is present, in order, and logically linked. Use when the user mentions SCQA, asks to structure an email, memo, proposal, executive summary, report intro, blog post, pitch, or presentation, wants a draft that "leads with context, problem, and answer", or asks to make a rambling draft clearer or more persuasive in a consulting or business style.
when_to_use: 'Examples: "Rewrite this memo using SCQA", "Help me structure a pitch for my boss", "Turn these notes into an executive summary", "Give me a Situation-Complication-Question-Answer opening", "My intro is buried, fix the structure", "/writing-with-scqa [draft or topic]"'
argument-hint: "[topic, notes, or file path] [audience] [format]"
arguments: [input, audience, format]
allowed-tools: Read Write Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/*)
---

# Writing with SCQA

SCQA opens a piece of writing with four moves: **Situation** (what the reader already accepts), **Complication** (the change or tension that makes the status quo insufficient), **Question** (the one question the complication raises), **Answer** (the recommendation or insight). The body then supports the Answer and responds to that Question.

## Quick start

1. Read `$input` (pasted text, notes, a topic, or a file path). Note `$audience` and `$format` if given.
2. Build a labeled S/C/Q/A outline from the source material, using only facts the user supplied.
3. Validate it: `python3 ${CLAUDE_SKILL_DIR}/scripts/check_scqa.py scqa-draft.txt`
4. Fix issues until the status is `pass`, then deliver the final prose without labels.

## Workflow

Copy this checklist and tick items as you go:

```
Progress:
- [ ] Step 1: Gather inputs (input, audience, format, goal)
- [ ] Step 2: Extract S, C, Q, A into a labeled outline
- [ ] Step 3: Choose the opening pattern
- [ ] Step 4: Draft the opening and the body
- [ ] Step 5: Validate with the checker and the checklist
- [ ] Step 6: Fix and re-validate until status is "pass"
- [ ] Step 7: Deliver final text plus a short note
```

**Step 1: Gather inputs.** Read `$input`; if it is a file path, Read the file. Identify the audience (`$audience`), the format (`$format`: email, memo, deck, blog, proposal, etc.), and the decision or understanding the reader must reach. If the audience or that decision is unclear, ask one short question. Otherwise infer it and state the assumption in the closing note.

**Step 2: Extract the four elements.** Write a labeled outline. Read [reference/scqa-guide.md](reference/scqa-guide.md) for what belongs in each element, what does not, and how patterns differ.

**Step 3: Choose the pattern.** Use Answer-first for senior or time-poor readers. Use standard order for persuasion, teaching, or narrative content. Use Question-first only when the reader already holds the question. State the choice in one line with the reason.

**Step 4: Draft.** Fill in [templates/scqa-outline.md](templates/scqa-outline.md). Keep each element to 1–3 sentences for emails and memos, and up to one short paragraph each for long documents. Then draft or reorganize the body so every supporting point answers the Question (guide section "Building the body"). If the format or pattern is unfamiliar, or the user asks for a sample, read [examples.md](examples.md).

**Step 5: Validate.** Save the labeled opening (labels `S:`, `C:`, `Q:`, `A:` or the full words, only the opening, not the body) to a file such as `scqa-draft.txt`, then run:

`python3 ${CLAUDE_SKILL_DIR}/scripts/check_scqa.py scqa-draft.txt --pattern standard`

Use `--pattern answer-first` or `--pattern question-first` to match Step 3; add `--max-words N` for long documents (default 80 per section). Output is JSON: `status` (`pass` or `fail`), `errors`, `warnings`, `word_counts`. Exit code 0 = pass, 1 = failures, 2 = usage or file error (message on stderr). Then self-review with the checklist in [reference/scqa-guide.md](reference/scqa-guide.md).

**Step 6: Fix and re-validate.** Fix every error, re-run the checker, and repeat until `status` is `pass`. Keep a warning only if it is intentional (for example a deliberate Answer-first order, or a Situation that legitimately names a past issue). Never weaken wording just to satisfy the script; the checker covers structure, not quality.

**Step 7: Deliver.** Follow the output format below. For decks, map the elements onto slides as shown in [examples.md](examples.md).

## Output format

ALWAYS use this structure:

1. The final text first, ready to send or paste. Omit the S/C/Q/A labels unless the user asked to keep them.
2. A 2–4 line note: the pattern used and why, assumptions made, and any gap the user should fill (missing data, unclear audience).

If the user only asked for a check of existing text, give a brief diagnosis per element (present, weak, or missing, and why), then the revised version in the same output structure.

## Key rules and gotchas

- Use only facts and figures from the user's material. Keep numbers unchanged. If the Complication needs data that is missing, flag it in the note instead of inventing it.
- One Question per piece. If the material raises several, pick the one the Answer resolves and move the others into the body.
- The Situation holds facts the reader already accepts. Problem language there means it belongs in the Complication.
- The Answer must answer the Question as asked, not a neighboring one.
- The checker reads the whole file as the opening. Do not include the body in the file you check.
- Keep the labeled outline for validation only; the delivered prose reads naturally with no labels.
