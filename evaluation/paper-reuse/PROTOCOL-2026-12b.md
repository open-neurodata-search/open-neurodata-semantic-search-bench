# Paper-reuse bench: protocol for round 2026-12b

**Status: fixed** by the merge into `main` on or after 24 December 2026, before any engine score of either round. A later change is a new version of this
file, with the reason. What this file does not mention stays as in [`PROTOCOL.md`](PROTOCOL.md), the protocol of round 2026-12.

**Version 2 (24 December 2026, after both models had rated every condition, before any engine score).** One change: a third model votes on the
disputed conditions of step 1. Reason: the first two agreed on supported or not in 937 of 1,049 conditions (kappa 0.56), which left 116 disputed, in 77
of the 178 remaining questions. In 101 of the 116 Sonnet said unsupported and Opus supported. Version 1 kept disputed conditions and repeated the analysis without
their questions, but the 101 questions left for that are too few. By version 1's rule, 10 questions were dropped and 78 secondary conditions
removed; that stands. The third model has rated no condition of the round when this is merged.

**Version 3 (24 December 2026, after the third vote, before any sentence was written and any engine score).** One change: an unsupported core condition is
removed, as an unsupported secondary one is, and the question stays. Versions 1 and 2 dropped the question, which would have cost 17 of 188. Reason:
the sentence is written from the remaining conditions anyway, so nothing of the old condition is left in it, and each of the 17 still has at least two core
conditions, disputed ones included. The builder decided this knowing the 17 questions and counts of their labels, but no engine's results on them. Five of the 17 have six other
conditions that are still disputed, because the third model was not asked about questions already dropped. It now votes on them too, by the same rule.

**Version 4 (24 December 2026, before any sentence was written and any engine score).** Three changes.

- *No minimum of two core conditions.* One is enough, because the labels need only one. The minimum was arbitrary and would have shifted the questions
  away from what researchers really look for. It had dropped no question.
- *Step 3 drops no question,* for the same reason. A sentence that fails goes back up to three times. If it still fails, code builds a plain one.
- *Seven labels are corrected from papers.* The judging rule stays: if a dataset's files are silent about a required condition, it isn't met.
  How often that rejects a dataset wrongly was checked with the papers the datasets name (below). Before the first 40 random pairs were checked, the
  builder and the agent had agreed to keep the rule if under 5% of them changed and to check more if the share was close to 5%. It was 2 of 40, so all were checked.

**Question.** How well do search engines find datasets that meet a researcher's requirements?

## Why round 2026-12 ended

The round was ended after the engine runs and the pooled judging, before digest 2 and before any score, because the way its questions were
written has weaknesses. The builder found them while preparing keyword queries.

| Weakness in round 2026-12 | In this round |
|---|---|
| One model call wrote sentence and conditions together, the sentence first, and nothing compared them | Conditions first; the sentence is written from them alone |
| Some sentences leave out a core condition or ask for something no condition holds. Labels follow the conditions, so engines lose points they could not have won | A second model checks every sentence; what keeps failing is replaced by a plain sentence built by code |
| Most sentences say what the data are for, which can bring in requirements nobody judged | The writer of the sentence does not see the purpose |
| Code checked that each quote is in the paper, not that it shows a need. A condition that only describes the chosen dataset favours that dataset | Two models check every condition against the whole paper; two readers check a sample |
| Keyword engines got full sentences, a form they are not made for | They get keyword queries; everything left out is recorded with a reason |

An automatic audit, which nobody has checked by hand, found 16 of 661 core conditions that the sentence neither states nor implies, and
71 of 188 questions whose sentence asks for something no condition holds. Many of these are harmless.

## What is reused, and what that costs

Reused: the 188 questions' papers, their conditions, the labels of the pooled judging and of its checks, the catalogue, the cards, and the frozen
version of BIDS-Eye. BIDS-Eye was frozen before any question of either round existed, so it can't have been adapted to them.

- The papers are not a fresh draw. The builder, who works on BIDS-Eye, planned this round with an AI agent (Claude Code) and saw counts,
  single questions and single conditions before it was fixed. No engine score had been computed.
- The conditions were written with the first round's prompt and are checked afterwards. New papers go through the steps below from the start.
- Step 1 was half done when this was written. Claude Sonnet had rated all 1,049 conditions: 189 unsupported (35 core, 154 secondary), 4 unreadable.
  Claude Opus had rated the 219 of 40 questions drawn by the seed. The two agreed on supported or not in 199 of 219.
- Keyword queries had been written from the first sentences. They were set aside and never searched.

## Terms

- **Requirement:** a property the authors name as a criterion for their data, or one that an analysis they report can't do without. A property
  that only describes the chosen dataset is not a requirement.
- **Core:** without it, the main analysis can't be done. **Secondary:** only a side analysis or a preference is lost. The levels were set by the
  model that wrote the conditions, and they stay as they are.

## Steps

A step starts when the one before has passed its check. The builder decides on no single condition, sentence or query. Nobody computes a score of
either round before digest 2b. Prompts, answers, models, costs and failures are kept and published at the reveal, except the papers' texts.

**1. Conditions.** Sonnet and Opus each rate every condition as supported or unsupported, from the whole blanked paper.

| Result | Secondary condition | Core condition |
|---|---|---|
| both say unsupported | removed, labels recomputed | removed; pairs that failed only there are judged again (version 3) |
| they disagree, or an answer is unreadable | stays, marked as disputed | stays, marked as disputed |
| both say supported | stays | stays |

**Third vote (version 2).** Claude Fable rates the questions that have a disputed condition, with the same prompt and without knowing which conditions are
disputed or what the others said. Only its ratings of disputed conditions count. Two of three votes decide: supported stays, unsupported is removed
as in the table. A condition without two equal votes, because an answer is unreadable or refused, stays and is still disputed.
Fable is a Claude model too and may share the others' mistakes, so the human check of step 2 is unchanged and tests the result after the vote.

A question needs at least one core condition (version 4); every question has one. Judges stop at the first core condition that fails, so a pair that failed at a
removed one is judged again on the remaining conditions. The analysis is repeated without the questions that lost a core condition.

A detail that both Sonnet and Opus call too strict stays as worded and is marked. If fewer than 150 questions remain, the round stops. The first protocol asked for
180 so that 132 would be new to BIDS-Eye; this round reports one score over all questions, and 132 are enough to detect a difference of 0.10.

**2. Human check of the conditions.** Two readers who work on none of the engines rate all conditions of 10 papers, about 60, blind and
independently: supported or not, core or secondary. The papers are drawn by the first round's seed. Where the two agree, step 1 must have decided the
same (keep or not) in at least 80%, or the round stops. Their agreement on the levels is reported.

**3. Sentences.** A model writes each sentence from the remaining conditions only, without paper, purpose, dataset or first sentence. Core
conditions are stated as needs, secondary ones as wishes. A second model checks that every condition is there and nothing is added. A sentence that
fails goes back up to three times. If it still fails, code builds a plain sentence from the conditions ("I need a dataset with ...") and the question is marked;
no question is dropped (version 4). The prompts are tested on made-up conditions and frozen before the first real one.

**4. Keyword queries.** One query per question, the same for all keyword engines, written by a model from the sentence alone. Every condition left
out is recorded with its reason; that it would be hard to find is not a valid one. Separately, outside researchers write queries for the 69 scored
questions of the public demand set, and the difference to the model's queries there is reported with an interval.

**5. Digest 1b**, the hash of the questions and queries, is published. Then every engine runs once.

| Engine | Main run | Extra run |
|---|---|---|
| BIDS-Eye, frozen version | sentence | |
| embedding baseline | sentence | keywords |
| BM25 | keywords | sentence |
| OpenNeuro's own search, local copy | keywords | |

The local copy counts only if, on 20 unrelated queries, its top 10 shares on average at least 90% with the live site. The extra runs separate the
engine from the form of its query.

**6. Judging.** The top 10 of the four main runs are judged with the first round's prompts and models. A pair is judged only
if it has no label yet. The labels of the pool, `depth` and `deep` are all reused, whatever the new sentence says, because a label belongs to a dataset
and a question's conditions. The judges also saw the first sentence, though. So 100 labelled pairs, drawn by the seed, are first judged again with the
new one, and the share of changed labels is compared with a repeat with the first sentence (`retest`). A cheap first filter that only rejects may be
used if it wrongly rejects at most 1% of the relevant and partially relevant pairs already labelled. `deep` ended with 1,492 of its 1,500 pairs. The human check of
100 labels stays as planned, on the pairs already drawn. Then **digest 2b**.

**Silent files and named papers (version 4).** Of the 3,701 pairs labelled not relevant in the pool, 375 failed only where the files are silent while the dataset
names a paper, counted with word patterns in the judges' reasons. Claude Opus judged them again from the dataset's card and that paper, wherever a
full text could be fetched. A paper can show facts about participants, design or recording, but not that data is in the dataset when the files don't hold it.

| | All other core conditions already judged, none failed | Judge had stopped before the last core condition |
|---|---|---|
| Pairs | 27 | 348 |
| Judged again | 16 | 188 |
| Now relevant or partially relevant | 2 | 5 (2.7%, 95% interval 0.9 to 6.1%) |
| Still unknown, label stays | 1 | 1 |
| Still not relevant | 13 | 182 |
| No full text, or the paper is about other data; label stays | 11 | 160 |

The 7 labels are corrected (3 relevant, 4 partially relevant). Not checked: up to 224 more pairs of the pool whose reasons are worded less clearly, and 83 to 136
pairs of `depth`. No person has checked Opus's answers. The prompt, answers and corrections are published at the reveal.

A condition "for each participant" still fails if some participants lack the value, because that is what it says. In the 3,591 labels counted, 340 of 3,204
not relevant pairs failed at such a condition. These labels stay.

**7. Analysis.**

- **Headline:** nDCG@10 as in the first protocol, all pairs of the four main runs, intervals resampled by paper, Holm's correction. Recall@100 is
  no longer a headline: it counts only relevant datasets that are already known.
- **Robustness:** without questions that lost a core condition; without questions that still have disputed conditions after the third vote, if there are any; without those marked too strict; without the 7 label corrections of version 4; with core conditions only; and with a dataset
  counted as right only if it meets every condition, which does not use the levels.
- **Secondary:** recall@100 of the known relevant datasets; `used`@10; the engines' order when only the `used` datasets count as right; the extra
  runs, with the share of their results nobody judged.

## What happens to round 2026-12

It is published as ended, with its questions, labels and engine runs, together with this round's reveal and not before, because the two share papers
and conditions. Its scores are computed then and reported as a supplement, to show how much the weaknesses changed the results. The analyses in
[`EXPLORATORY.md`](EXPLORATORY.md) that check the judges hold for both rounds.

## Limits

- The conditions come from a model. Step 1 can remove unsupported ones, but it can't find missing ones.
- Core and secondary were set by one model and are checked by people on 10 papers only.
- The models that write, check and judge are Claude models. A judge from another provider labels a sample.
- Files that are silent count against a dataset, even where its paper would show the condition. Where the paper could be read, this was wrong in 7 of 204
  pairs. "For each participant" is read strictly, so a dataset with a few missing values fails.
- One archive, and one keyword query per question.

## The pipeline for new papers

The next round with new papers uses four separate calls: conditions from the paper, the check of step 1, the sentence from the conditions, and the
check of step 3. The code and prompts of steps 1, 3 and 4 go into `round/` before they are used here for the first time, except the check of step 1,
which was already running.
