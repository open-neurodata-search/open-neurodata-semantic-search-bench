# Analyses beyond the protocol

Written on 23 December 2026. At this point the pooled judging is complete. The human labels are not
finished, and digest 2 and all scores are still to come. `PROTOCOL.md` stays as it is: its headline scores, tests and checks are computed as written there. Everything
in this file is reported as exploratory, next to them. The merge commit of this file dates the plan. A later change is a new
commit and gets a line under Changes.

## Why

All judges are Claude models, one of them alone rejects most pairs, and only each engine's top 10 is judged. The analyses
below ask how much the results depend on that.

## What was known when this was written

- **The builder opened the sealed pool labels on his own computer**, with an AI agent (Claude Code), to plan these checks.
  The protocol allows him to decrypt the set. The agent computed totals; the builder was shown those and no single label.
  No score of any engine was computed.
- **The totals:** in the 122 disputed pairs where the deciding model's label matched one of the two judges, it matched the
  second judge, which is the same model, in 109. Which answer was shown first made no detectable difference, nor did the length
  of the card. The first judge is the more lenient one. In 96 of 188 questions the only relevant dataset known is a used one.
- **The engines' result lists** were opened to count pairs. BIDS-Eye returns a median of 6 datasets, the two baselines 100.
- **The person who makes the human labels, the builder, knew these totals** before finishing them.

The stage `totals` of `round-analysis` computes the totals again in public, together with the simulations used for the sample
sizes below. It draws its own random numbers, so simulated values can differ from this text in the last digit.

## Planned

Judging runs in `round-labels`, computing in `round-analysis`.

| Analysis | Pairs | Question it answers | Code |
|---|---|---|---|
| `retest` | 200, those of `sensitivity` | How much do two runs of the same judging differ? | ready |
| `order` | the same 200 | Does the order of the conditions change labels? Compared with `retest` | ready |
| `decider` | all a decider settled | Does the first judge's model decide disputed pairs as the second judge's does? | ready |
| `deep`, then `recall` | about 1,500 at ranks 11 to 100 | What is recall@100 once missed datasets are counted? | ready |
| Other label sets | none new | Do the engines keep their order with the first judge's labels alone, with the second judge's where it judged, and with `unsure` counted as relevant or as not relevant? A used dataset stays relevant | ready |
| `outside` | the 526 both judges saw and the 100 of `rejected` | Does a judge from another provider, OpenAI, give the same labels, and do the engines keep their order under them? | ready |
| Intervals by paper | none new | Do the intervals change if the 173 papers are resampled instead of the 188 questions? With Holm's correction for BIDS-Eye against each of the two baselines, on nDCG@10 | ready |
| Recall@10 | none new | The share of the known relevant datasets in the top 10, where every result is judged | ready |

**Recall@100.** The protocol's recall@100 counts only datasets known to be relevant: used ones, and those that some engine had
in its top 10. It is therefore likely too high, and it likely favours BIDS-Eye, whose short lists are almost fully judged. The
report calls it "recall@100 of the known relevant datasets" and says this next to it. The main conclusion rests on nDCG@10.

**Sample size of `deep`.** Simulated with assumed shares of relevant pairs, 1,500 pairs give recall@100 to within 6 to 9 points,
2,500 to within 5 to 6. The sizes per range of ranks are written into this file after the depth check and before the stage
starts: 326 pairs at ranks 11 to 20, 242 at 21 to 30, 347 at 31 to 50, 585 at 51 to 100, 1,500 in all (24 December 2026). The builder checks the sample's hits by hand, since a few wrong labels weigh much where few pairs are relevant.

## Open

Not decided yet. Each is added above, with a date, before digest 2, or it isn't part of this plan.

- 150 more human labels from a random draw: 100 pairs the first judge rejected alone, 25 disputed ones, 25 agreed ones.

## The judge from another provider

The round's judges are Claude models, so a mistake or a preference they share does not show when they are compared with each
other. `outside` gives the same prompt, cards and lookup tools to one OpenAI model (`round/outside.yaml`), which labels each pair
alone. OpenAI rather than Google, because BIDS-Eye calls a Gemini model. The pairs hold every pooled label that is not a lone
rejection by the first judge. Its labels do not replace the round's: `rescore` scores the runs under them as one more label set and
reports how often they agree with the published ones. Limits: the questions were written by a Claude model, two providers can share
a mistake, and OpenAI names no dated version of the model.

## Changes

- 23 December 2026, before digest 2 and any score: code for the other label sets and recall@10 (`round/rescore.py`, `rescore` in
  `round-analysis`). Written down with it: recall@10 takes the first 10 results as returned and is capped like recall@100. A used
  dataset stays relevant in every label set. `rejected` had finished by then; the plan did not change because of it.
- 23 December 2026, before digest 2 and any score: the judge from another provider moved from Open to Planned, with its code. By then
  `depth` had judged 497 of its 848 pairs; its counts were seen, and played no part in this.
- 23 December 2026, before digest 2 and any score: code for the intervals by paper (`rescore`). Written down with it: the randomisation
  test flips the signs of a paper's questions together, Holm's correction covers nDCG@10 only, and the intervals are not corrected.
- 24 December 2026, before digest 2 and any score: the sizes of `deep`. In the finished depth check 11 of 434 pairs at ranks 11 to 20 and
  5 of 414 at 21 to 30 were relevant or partially relevant. That is close to the middle case of the simulation (2.5% and 1.5%), so its sizes are
  used; the shares below rank 30 are still assumed. The draw leaves out every pair with a label, those of the depth check included.
- 24 December 2026, with it: a pair a judge's model refuses three times counts as `unsure` in `deep`, so as not relevant, and the number of such pairs
  is reported. Without this one refusal would keep the sample from being finished. Seen before: the model's safeguards blocked prompts with one
  fMRI dataset in the depth check and in a follow-up run of it. The protocol's stages are unchanged.
- 24 December 2026, before digest 2 and any score: round 2026-12 has ended and is replaced by round 2026-12b
  ([`PROTOCOL-2026-12b.md`](PROTOCOL-2026-12b.md)). The checks of the judges in this file hold for both, because the labels are reused.
