# Pooling plan: which pairs get judged

Draft, 2026-12-13. Not part of the protocol yet. No question text, no dataset names.

> **Superseded, 2026-12-14.** A later rewrite of PROTOCOL.md ("How the labels are made", in the working
> copy, not committed yet) drops the first reader. Labels then come from a known-item check before the
> engines run and from two judges on every engine's and baseline's top 10 afterwards. Where this plan says
> a change is "done" in PROTOCOL.md, that refers to the version before the rewrite. The measurements
> below stand; the plan is kept as the record of how the decision came about.

## The constraint

The protocol makes all labels before any engine runs (digest 1, step 10). Engine
results enter only afterwards, in the second look, which only adds labels. So
candidates for the main labelling **cannot come from engine runs**: pooling the
engines' top results before digest 1 would break "No step sees any engine's
results" and the reason for the freeze. The plan below keeps that rule and
changes only how the engine-free candidates are narrowed down.

The protocol already pools engines in the right place: the second look (TREC
style, top 100 of every engine, after digest 1). That part is costed below too.

## What the current design costs

Measured on the development set (judge2, judge4), at the CLI's API-equivalent
prices:

| step | measured | per unit |
|---|---|---|
| first reader, one card against all questions | judge4, 23 cards, 20 questions | Opus $0.135, Sonnet $0.068 |
| same-modality pairs flagged by either reader | judge4: 41 of 294 (14%); judge2 random draws: 11 of 25 (44%) | |
| other-modality pairs flagged | judge4: 1 of 140 | |
| judge call on a pair labelled not relevant | judge4, 38 pairs | Opus $0.54, Sonnet $0.23 |
| judge call on a pair labelled anything else | judge4, 4 pairs | Opus $1.07, Sonnet $0.51 |
| flagged pairs that came out not relevant | judge4: 38 of 42; judge2: 45 of 48 | |
| where those negatives failed | judge4: at shown core condition 1, 2 or 3 (10 / 24 / 4) | |

Catalogue: 1,972 datasets (MRI 1,307, EEG 483, iEEG 75, MEG 70, others).
A question's modality covers on average roughly 1,000 datasets.

For **150 questions** (the protocol's placeholder; topic set size design sets the real number):

| step | count | cost |
|---|---|---|
| first readers, Opus + Sonnet, every card once | 3,944 calls | about $400 to $500 (more questions per call add a little) |
| flagged pairs (14% to 44% of about 150,000 same-modality pairs) | 21,000 to 65,000 | |
| two judges on every flagged pair | 42,000 to 130,000 calls | **$16,000 to $50,000** |
| one Sonnet judge, Opus only on non-negative labels | | $5,000 to $15,000 |
| audit, 500 unflagged pairs, two judges | 1,000 calls | about $380 |

Judging flagged pairs dominates by two orders of magnitude, and over 90% of
what it buys are "not relevant" labels that fail an early core condition. The
first reader is told to be generous, and that is right for recall, but it
sees only the sentence, not the conditions.

## Proposal: a first reader that sees the core conditions

Change one thing: the first reader gets each question's **sentence and its
core conditions**, and flags a pair unless the card **clearly rules out** at
least one core condition. It still reads one card against all questions at
once, so the first-reader cost stays about the same (a few thousand tokens
more per call), and it is still engine-free and covers the whole catalogue.

Why this and not a separate screening stage: a second stage between reader
and judges would cost another pass and another prompt for run A to write. One
reader with more information is the smallest change to the protocol: the
first-reader prompt is still written by the instruction agent (task (c));
only what it is given changes.

Safeguards, all already in the protocol or close to it:

- **Two readers, union.** A pair goes on if either flags it.
- **Known-item check** on every `used` pair, flagged or not.
- **Audit of unflagged pairs** (step 6), now split: 250 drawn from
  same-modality pairs the readers did not flag, 250 from all other unflagged
  pairs. The same-modality half is where misses would be. Its relevant
  share, with its interval, is published next to the scores.
- **Second look** catches what engines find and readers dropped.

### Expected effect

Not measured yet. If the new reader drops the negatives that fail a core
condition visible on the card, flagged pairs could fall from 14–44% to a few
percent of same-modality pairs. That would bring judging for 150 questions
to roughly $1,000 to $3,000 with one Sonnet judge plus Opus on
non-negatives. This is the number the dry run below has to establish.

## Dry run before deciding (development set only)

On the cards already built (judge2: 56, judge4: 23) and their questions (the
v3 stage-2 questions and the 20 v4 questions), with the new reader input:

1. Opus and Sonnet as first readers, each card against all questions with
   core conditions: about 160 calls, about $16.
2. Compare with the existing labels. Pass criteria:
   - every `used` pair flagged (known items, 26 + 6);
   - every pair labelled relevant, partially relevant or unsure flagged
     (judge2 and judge4: 8 pairs);
   - flagged same-modality pairs reported against the old 14% and 44%.
3. Haiku 5.5 as a cheap third reader on the same cards (about $0.01 per
   card): if it meets the same recall, it can replace Opus as one of the
   two readers and cut the reader pass to about $150 for the round.

Eight positive pairs is a small test of recall; the round's audit is the real
measure. The dry run only decides whether the change is worth putting into
the protocol.

### Dry run result (2026-12-13, pooldry/, 25 needs x 74 cards, $14.22)

| readers | used pairs flagged (32) | judged non-negative flagged (7) | judged negatives still flagged (83) | same-modality pairs flagged (1,017) |
|---|---|---|---|---|
| old, sentence only, Opus + Sonnet | | | 77 | 80 of 414 with old flags (19%) |
| new, Opus + Sonnet | 32 | 7 | 23 | 78 (7.7%); 30 of the 414 |
| new, Opus alone | 32 | 7 | 16 | 49 (4.8%) |
| new, Sonnet alone | 28 | 6 | 19 | 69 |
| new, Haiku alone | 31 | 7 | 26 | 148 (14.6%) |
| new, Opus + Haiku | 32 | 7 | 30 | 153 |

- Recall held: Opus + Sonnet flagged every known item and every non-negative pair.
- On the same pairs, flagged same-modality pairs fell from 80 to 30 (about 60% fewer).
- Sonnet alone missed 4 used datasets of one question and 1 partial pair; Opus caught all of them.
  Two readers stay necessary.
- Haiku is 20 times cheaper per card but flags twice as much as Opus + Sonnet, so it costs more in
  judging than it saves in reading. Not recommended as a reader.

Revised estimate for 150 questions (about 150,000 same-modality pairs), Opus + Sonnet readers:
about 11,500 flagged pairs; readers about $400; one Sonnet judge on every pair plus Opus on
non-negative labels about $4,000 (old readers: about $10,000). The flag rate was measured with
25 needs per call; with 150 it may differ, which the first batch of the round will show.

Two corrections to that estimate (2026-12-13):

- **Prompt caching was off** in every dev runner (`DISABLE_PROMPT_CACHING=1`). A judge call takes
  about 3 turns and resends the card each turn (about 120,000 input tokens per call). With caching
  on, 8 Sonnet judge calls on judge4 pairs cost $1.34 instead of $2.97 (55% less), with the same
  label on all 8. Caching doesn't change what the model sees, so it should be on in the round.
- **The flag rate is uncertain.** The 7.7% comes mostly from datasets other papers used, which are
  richer than average. On 25 random same-modality draws the new readers flagged 6 (24%, old: 11).
  Range for planning: 8% to 24%.

With caching, about $0.10 per Sonnet judge call: for 150 questions roughly $1,500 to $4,000 in
judging plus about $400 in reading, at API prices; for 75 questions half that.

## Second look

Unlabelled datasets in each engine's top 100, judged after digest 1. With
three to four runs per question (BIDS-Eye, BM25, embedding, any others) and
most of each top 100 unlabelled, this can reach tens of thousands of pairs.
Proposal: the same reader (sentence plus core conditions, one card against
all questions it was returned for) screens them first, and only flagged
pairs go to the judges. The read is bounded by the number of distinct
datasets returned, at most the catalogue. Pairs the reader drops count as
not relevant, as unflagged pairs do in the main labelling, and their number
is published per engine.

An alternative is a shallower second look (top 20 or 50). Condensed-list
metrics leave unjudged datasets out rather than counting them wrong, so a
shallower pool mostly lowers recall@100's reliability, not nDCG′@10's. I'd
keep 100 with the screen, since recall@100 is a headline metric.

## Decisions for you

1. First reader sees core conditions: **done**, in PROTOCOL.md step 1 and task (c) (2026-12-13), after the dry run.
2. Judges: Sonnet alone, Opus added on non-negative labels (pending the
   expert sheet).
3. Audit split 250 same-modality / 250 other, instead of 500 random: **done**, PROTOCOL.md step 6 (2026-12-13).
4. Second look: screen with the same reader, keep depth 100.
5. Round costs run on GitHub with an API key, so they are real money, not
   the weekly meter. The budget sets how far down the shuffled order
   labelling goes, and so the number of questions.

Changes 1, 3 and 4 touch PROTOCOL.md ("How the labels are made", "Second
look") and need your approval before they go in.
