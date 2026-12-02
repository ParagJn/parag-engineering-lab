# SCQA Examples

## Contents

- Example 1: Rambling status email, standard order
- Example 2: Executive memo, Answer-first
- Example 3: Blog intro and slide-deck mapping

The facts in these examples are illustrative inputs. In real work, use only facts the user provides.

## Example 1: Rambling status email, standard order

**Input** (to a program director):

> Hey, quick update. We've been migrating the reporting dashboards to the new warehouse since March and 14 of 20 are done. Last week we found the finance dashboards are showing totals about 3% off because of how timezones are handled, and quarter close is in 9 days. I think we need to hold the finance cutover until it's fixed, probably a week of work for Priya. Anyway the other 6 are on track.

**Pattern:** standard order, because the director knows the project and the email walks through one issue to a decision.

**Labeled outline** (validated with `--pattern standard`):

```
S: Since March we have migrated 14 of 20 reporting dashboards to the new warehouse, and the other six are on track.
C: Last week we found that the finance dashboards show totals about 3% off because of timezone handling, and quarter close is in nine days.
Q: How do we protect the close without derailing the migration?
A: Keep finance on the current dashboards for this quarter, and have Priya fix the timezone handling, about one week of work, before the cutover.
```

**Final text:**

> Subject: Dashboard migration: hold finance cutover until after close
>
> Since March we have migrated 14 of 20 reporting dashboards to the new warehouse, and the other six are on track. Last week we found that the finance dashboards show totals about 3% off because of timezone handling, and quarter close is in nine days.
>
> To protect the close without derailing the migration, I recommend keeping finance on the current dashboards this quarter. Priya will fix the timezone handling, about one week of work, and we cut finance over after close.
>
> Please confirm by Thursday so Priya can start Monday.

**Note:** Standard order; assumed the director owns the decision; the Thursday deadline is a suggestion for the user to confirm.

## Example 2: Executive memo, Answer-first

**Input:** "Write a memo for our COO. Support tickets are up 35% since the new pricing came out and the team of 8 can't keep up, average first response went from 4 hours to 11. We could hire, or set up a tier system where premium customers get fast response and everyone else gets a self-serve path. I think tiering is better, cheaper, can be live by June 1."

**Pattern:** Answer-first, because the COO is time-poor and needs the decision first.

**Labeled outline** (validated with `--pattern answer-first`):

```
A: We recommend moving support to a tiered model, with priority response for premium customers and a self-serve path for others, live by June 1.
S: Our team of eight handles all support requests through one shared queue.
C: Tickets have risen 35% since the new pricing launched, and average first response time has grown from 4 hours to 11.
Q: How do we restore response times without growing headcount in proportion to volume?
```

Command run: `python3 ${CLAUDE_SKILL_DIR}/scripts/check_scqa.py memo-opening.txt --pattern answer-first`

**Final text:**

> **Recommendation:** Move support to a tiered model by June 1, with priority response for premium customers and a self-serve path for everyone else.
>
> Our team of eight handles every request through one shared queue. Since the new pricing launched, tickets are up 35% and average first response has grown from 4 hours to 11. The question is how to restore response times without hiring in proportion to volume.
>
> Tiering is the better answer for three reasons:
> 1. **Cost:** (evidence to be supplied by the user: hiring cost versus tooling cost)
> 2. **Speed:** it can be live by June 1.
> 3. **Risk:** (evidence to be supplied by the user: effect on premium customer response)
>
> **Decision requested:** approval to start the tiering rollout this week.

**Note:** Answer-first for an executive reader. The cost and risk supports lack figures in the source, so they are flagged as gaps rather than invented.

## Example 3: Blog intro and slide-deck mapping

**Input:** "Intro for a blog post about why small teams should write decision logs. Teams forget why they decided things, they redo debates, we started a one-page log and re-debates dropped. The post explains the format."

**Pattern:** standard, because a blog reader needs to be brought along.

**Labeled outline:**

```
S: Every small team makes dozens of decisions a quarter about tools, priorities, and process.
C: Within a few months, nobody remembers why a choice was made, so the same debates return and consume meetings.
Q: How can a small team keep its reasoning without adding heavy documentation?
A: A one-page decision log with four fields; after we adopted it, repeated debates dropped, and this post shows the format.
```

**Final intro:**

> Every small team makes dozens of decisions a quarter about tools, priorities, and process. Within a few months, nobody remembers why a choice was made, so the same debates return and eat meeting time.
>
> How do you keep the reasoning without building a documentation habit nobody follows? We found that a one-page decision log with four fields does the job, and repeated debates dropped after we adopted it. Here is the exact format.

### Deck mapping

**Standard order deck (persuasion, 5 or more slides):**

| Slide | SCQA element | Slide title style |
|---|---|---|
| 1 | Situation | A statement of the shared baseline ("Small teams make dozens of decisions a quarter") |
| 2 | Complication | The tension with its number ("Without a record, the same debates return") |
| 3 | Question | The question as the title ("How do we keep the reasoning without heavy documentation?") |
| 4 to N-1 | Body supports | One claim per slide, each title answering the Question |
| N | Answer and next step | The recommendation and the decision requested |

**Answer-first deck (executive):** Put all four elements on slide 1 as an executive summary: headline is the Answer; three short lines below give Situation, Complication, and Question. The remaining slides are the supports, one claim per slide, followed by a next-steps slide.

Speaker notes: carry the one-line transition between elements (for example "Given that, the question is...") so the story is spoken, not just shown.
