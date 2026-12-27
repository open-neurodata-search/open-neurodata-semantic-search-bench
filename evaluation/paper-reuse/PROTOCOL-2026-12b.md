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

**Version 5 (24 December 2026, before any sentence was written and any engine score).** Four changes. The builder decided them knowing the counts below
and counts of the labels, but no engine's results.

- *The levels are checked.* Whether a condition is a need (core) or a wish (secondary) had been set by one model and checked by nobody. Now three ratings
  decide (step 1b), and the readers of step 2 have to confirm the levels too.
- *About 4 conditions per question.* 101 of the 188 questions had more than 4, up to 11. In 70 real requests for datasets the median is 3, and at most a
  quarter have more than 4. Nobody types 11 conditions into a search box. Needs are never left out, so 35 questions stay longer.
- *Sentences and keyword queries may be written before the readers of step 2 are done.* If step 2 fails, the round stops as before and only their
  cost is lost. Digest 1b and the engines wait until step 2 has passed.
- *The prompts and code of steps 1 and 3* are in [`round/version_b/`](round/version_b/). The sentence prompts were tested on 9 made-up lists of conditions and
  20 made-up sentences, 14 of them with a planted mistake; the checker was right on all 20, after one change to its prompt.

**Version 6 (25 December 2026, after 188 sentences had been written, before any engine score).** Three changes. The builder decided them knowing counts, some
conditions and some sentences, but no engine's results.

- *A condition can't be split* (Terms). The first protocol says that each condition states one fact, but nobody had checked it, and about 4 in 10 conditions
  held several. If one of the facts had no support, the whole condition was removed, and a supported fact was lost with it. So one question had lost its
  type of recording. All 1,049 conditions, kept and removed, are now split into single ones, and the new ones are checked against the paper (step 1c).
- *Every question names the data its main analysis works on.* The same step asks for it. Whether a study needs a type of data comes from the paper that reused the data;
  whether a dataset has it comes from the dataset's files, or from a paper it names where this protocol already allows that.
- *71 sentences are written again,* because what they ask for changed. The other 117 stay. The earlier versions are kept and published at the reveal.

**Version 7 (25 December 2026, before any keyword query, any human reader's answer and any engine score).** Three changes. No condition, sentence or label changes.

- *One dataset has to meet all needs by itself.* The labels always worked like this, but the protocol didn't say so. Whether the studies fit the rule was
  checked for all 188 questions (Terms), and the analysis is repeated without the 5 where one dataset may not have been enough.
- *The readers' page of step 2 is clearer.* It now says that only the study described by the passages counts, not other analyses in the same paper. The
  models of steps 1b and 1c had been told this from the start.
- *An internal review by an AI model* is reported in step 2. It is how the unclear page was noticed. It doesn't replace the two readers.

**Version 8 (25 December 2026, before any keyword query of the round, any human reader's answer and any engine score).** Four changes. The builder decided them knowing counts of the
labels, but no engine's results. No condition or sentence changes.

- *Judging may start before the readers of step 2 are done.* If step 2 fails, the round still stops, and only the cost of judging is lost. Digest 1b and the engines wait for step 2 as before.
- *More of the earlier answers are used* (step 6). Version 6 would have judged every pair again whose label the splitting left open. Now a pair is judged again only if stored
  answers and written reasons don't settle it, and only on the conditions that are still open. Two samples judged from scratch show how well that works.
- *Linked questions are resampled together* (step 7). 133 of the 188 questions are linked to another by their paper or a dataset their papers used. That leaves
  79 groups, the largest with 56 questions. 19 have a sentence close to another one ([`question_groups.py`](round/version_b/question_groups.py)). They stay, because different papers did have the same need, but they are not independent.
- *The keyword prompt is fixed* (step 4), before it has seen a question of the round.

**Version 9 (25 December 2026, before any request to OpenNeuro was written for the round, any search with a query of the round, any human reader's answer and any engine score).** Two changes. The builder decided them after reading
some of the keyword queries, but knowing no engine's results.

- *OpenNeuro's search is used with its filters.* Until now it got the keywords only, but on the site a user would click "EEG" and not type it. A filter also hides every
  dataset where the field is empty, and nothing on the site says so. So there are two main runs: with every fitting filter, as a user would search, and with the two filters that are filled in for nearly every dataset.
  BIDS-Eye counts as better than OpenNeuro's search only if it is better than both.
- *Neurobagel* is compared separately (step 7), because it holds under half of the catalogue, has no text search and doesn't rank.

**Version 10 (25 December 2026, before digest 1b, any search with a query of the round, any human reader's answer and any engine score).** Five changes. No condition, sentence, query, request or label changes.

- *The engines no longer wait for the readers of step 2.* No reader has been found yet. The readers' page, their pass marks and the 10 papers stay as they are, and the readers see no result.
  The price: if the readers miss a pass mark after the scores are known, the round can't stop any more. Then the report says so in its first sentence and draws no conclusion about which engine is better.
  If there are no two readers by the reveal, it says there that only models have checked the conditions.
- *The comparison with OpenNeuro's search has three possible results, by the same test in both directions* (step 7). Version 9 only said when BIDS-Eye counts as better.
- *Scigantic and NEMAR search get the sentences too,* at the same time as the other engines (step 5). They are live services that can't be frozen, so they have a table of their own.
- *The analysis code is fixed* before any engine runs ([`analyse.py`](round/version_b/analyse.py), [`make_set.py`](round/version_b/make_set.py)), and so are the local copy of OpenNeuro's search and the step for Neurobagel.
- *The internal review of version 7* was done by Claude Opus 5.6 at medium effort. The same model took part in steps 1 to 1c, so the agreement shows that the answers are stable, not that they are right.

**Version 11 (26 December 2026, after digest 1b, after the engine runs, whose results are sealed, and after the Neurobagel filters were fixed; before the filters were applied to its index, before digest 2b and before any engine score).** Two changes (step 7), to the
headline and to the comparison with Neurobagel. The builder decided it knowing how many filters there are of each kind and that 2 questions have none, but not what any question finds, and the counts below about BIDS-Eye's index, but no engine's results.

- *Every engine is scored on the whole catalogue, in the headline too.* Until now, right answers outside an engine's declared index counted neither way. Only BIDS-Eye declared one, with 1,858 of the 1,975 datasets, so the rule could only help
  BIDS-Eye, and its builder runs this bench. Now only datasets published after BIDS-Eye was frozen are left out. The catalogue has none that we know of: BIDS-Eye's commit is from 16 December 2026 and was fixed here on 17 December, and the newest
  first version in the catalogue is from 11 December. Of the 117 datasets its index lacks, 108 have a first version from 4 December, the index's last update, or before, 8 a later one, and for 1 we found no date. These are the dates of the first version; a dataset
  may have become public later. For all 188 questions the index holds every dataset the paper used. The rule before is now one of the checks.
- *Neurobagel gets the same comparison as the other engines:* all 188 questions, the whole catalogue, nDCG@10. Version 9 only compared it on the datasets that both hold, with all lists cut to the same number.
  That stays as a second table. Alone it would hide what a user of Neurobagel misses, and it left open what happens to a question without a match.
- *Matches without a label count in two ways,* and a rule fixed now says when a sample of them is judged.
- *The code is fixed:* [`analyse.py`](round/version_b/analyse.py), and [`compare.py`](round/version_b/neurobagel/compare.py), tested on made-up data.

**Version 12 (26 December 2026, after the engine runs, whose results are sealed; before digest 2b and before any engine score).** One change: which datasets are too new to count.

- *Datasets newer than the first pin of BIDS-Eye are left out, for every engine.* Version 11 took 17 December, when the version that ran was fixed here, and didn't mention that an earlier version had been pinned on 8 December
  (tag `bench-freeze-2026-12-08`, 14:44 UTC). It was replaced before any question of either round existed. The cutoff is now that first pin. It takes out 7 datasets with a first version from 9 to 11 December
  ([`late.txt`](round/version_b/late.txt)), as if they had never been in the catalogue: from the results of every engine and from the right answers. No paper behind the 188 questions used one of them.
- *This favours BIDS-Eye slightly.* Its index, last updated on 4 December, holds none of the 7, although the version that ran was pinned after they appeared. So one more check repeats the headline with them. The other 110 datasets its index lacks
  still count against it. The builder decided this knowing these counts, but no engine's results.
- *Judging:* the top 10 of a run is counted without the 7, so that every engine still has 10 judged results.

**Version 13 (26 December 2026, during the judging of the main runs' top 10, after the first refused pair; before digest 2b and before any engine score).** One addition: what happens to a pair a judge refuses.

- *A pair that a judge's model refuses three times gets the label `unsure`,* whichever engine returned it. In the headline it then counts neither way, like every other `unsure` label, and the next result of the engine moves up.
  A dataset the paper used stays relevant. In the two checks of step 6, a refused pair is left out of the share of changed labels.
- *Reason:* the protocol didn't say, and digest 2b needs a label for every pair. `deep` already labels such pairs `unsure` ([`EXPLORATORY.md`](EXPLORATORY.md)). There they count as not relevant, because that analysis estimates how many relevant datasets were missed.
- *Reported:* the number of refused pairs, in all and in the top 10 of each engine. One was known when this was written. The builder has not seen which question or dataset it is.

**Version 14 (27 December 2026, after the judging of the seven runs' top 10, except 141 pairs still running; before digest 2b and before any engine score).** One addition: precision and recall down to rank 100, from a random sample. The headline stays as it is.

- *Why:* about 11,500 of the 369,420 pairs of a question and a scored dataset are judged, most of them because an engine ranked them in its top 10. Taken alone they would make precision below rank 10 look too good, and recall would miss what no engine ranked high.
- *The draw:* 4,000 of the pairs without a judgement, at random within six strata: 600, 450, 700 and 750 whose best rank in the five main runs and the two live services is 11 to 20, 21 to 30, 31 to 50 and 51 to 100; 300 that only one of the
  three extra runs returned; 1,200 that no run returned. The seed is the set hash of digest 1b, published before the engines ran. The list is sealed in [`random.age`](round/version_b/random.age).
- *The size* comes from a simulation with the shares of relevant pairs in `deep`, all engines together: recall@100 to within about 4 to 9 points for the least certain engine, precision@100 to within about 2. The share among pairs no run returned is not known, so these margins are a guide.
- *Judging* as in step 6. *Calculation:* [`random_sample.py`](round/version_b/random_sample.py), tested on made-up data. A judged pair counts once, a drawn one for all pairs it stands for. Precision and recall at 10, 20, 50 and 100, over all questions together, with 95% intervals for the draw and by paper.
  `unsure` and refused pairs count as not relevant here, as in `deep`.
- *Checked by hand:* the pairs found relevant among those no run returned. Each stands for about 250, so a few wrong labels would change recall a lot. The number of labels a person disagrees with is reported, and the result with and without them.
- *Reported* apart from the headline, whatever it shows. No engine is called ahead by it. The new labels are not used for nDCG@10 or any other analysis fixed before.

**Version 15 (27 December 2026, after the judging of step 6; with digest 2b and before any engine score).** One change of order: digest 2b now comes before the builder's 100 human labels, not after.

- *Why:* every other step before digest 2b is done, and the builder wants to see the results. The human labels change no label and no score. They only measure how often a person agrees with the judges, and digest 2b fixes the judges' labels before that.
- *What it costs:* the builder knows the scores when labelling. The page for the labels shows neither the engine nor the judges' label, but this is still weaker than labelling first, and the report says so. The 100 pairs are the ones already drawn.
- *Done in step 6:* 11,503 pairs of the 188 questions have a label: 864 relevant, 441 partially relevant, 10,120 not relevant, 78 unsure, one of these because a judge refused the pair. Every scored result in a top 10 of the five main runs and the two live services has one.
- *The check of the older labels:* 1 of the 40 labels settled by written reasons changed when judged from scratch (2.5%), and 3 of the 100 settled by stored answers (3.0%). The limit was 10 points more, so the 468 are not judged again.
- *Scores stay sealed until the reveal.* The builder calculates them on their own computer with the published `analyse.py`; whatever they show, the rules of step 7 stay as they are. The random sample of version 14 is still being judged and is not part of digest 2b.

**Version 16 (27 December 2026, after the builder calculated the first scores, which stay sealed).** One addition: a second embedding run that reads whole cards. The headline, the five main runs and the verdict rule stay as they are.

- *Why.* The embedding baseline (bge-base-en-v1.5) reads only the first 512 tokens of a card, and half of the cards are many times longer. That says little about what embedding search can do with these cards. The baseline was fixed before the scores, so it stays, and its result is reported.
- *The new run, `embedding-pieces`.* Model BAAI/bge-m3, revision 5617a9f61b028005a4858fdac845db406aefb181. Every card is cut into pieces of 1,000 tokens that share 100 with the piece before ([`pieces.py`](embedding_test/pieces.py), vectors from run 52114554241). Claude Sonnet 5.6 splits each question into its needs from the question sentence alone, with the prompt used for the development sets ([`split_prompt.txt`](embedding_test/split_prompt.txt), effort medium). A dataset's score is half the similarity of the whole question to the dataset's best piece, and half the mean over the needs of the similarity to the best piece for that need.
- *How it was chosen.* On the two development sets only, among seven ways to rank with this model, with the first model as a comparison. No question of this round was used. Mean nDCG@10 on openneuro-demand-2026-11 and openneuro-ephys-2026-12: start of the card 0.395 and 0.301, best piece 0.423 and 0.341, needs alone 0.416 and 0.231, the chosen way 0.461 and 0.338. BIDS-Eye was tuned on both sets, so its results there are no comparison.
- *How it counts.* It answers each question once, on the builder's computer with the published code, because the vectors and the code are already fixed. The sha256 of the sealed run is published before its new results are judged. Its top 10 is judged like that of the other runs, by the same judges and rules. It is reported as a secondary result, marked as added after the first scores, next to the old baseline. It takes no part in the verdict or in the correction for multiple comparisons.
- *What it can't show.* The builder of BIDS-Eye knew the first scores when this was added. The choice was made on other questions to limit what that can do, but this is not a comparison planned in advance.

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

- **Condition (version 6):** one property of a dataset that (1) the study needed or wanted, shown by the paper that reused the data; (2) can be answered yes or no
  from the dataset's files, or from a paper the dataset names; and (3) can't be split: if a dataset could meet one part and miss another, it is two conditions.
  "MEG recorded during sleep in left-handed people" is three. Alternatives ("A or B"), examples, amounts ("at least two", "each participant") and relations
  ("before and after") stay with the property they belong to.
- **Requirement:** a property the authors name as a criterion for their data, or one that an analysis they report can't do without. A property
  that only describes the chosen dataset is not a requirement.
- **Core, or need:** without it, the main analysis can't be done or no longer answers the authors' question. That includes the group, disease, species,
  task or recording the question is about. **Secondary, or wish:** only a side analysis, a control, more precision or a preference is lost.
  The levels were first set by the model that wrote the conditions; step 1b decides them (version 5).
- **Relevant dataset (version 7):** one dataset that meets all needs by itself. Several datasets that meet them only together don't count. Sonnet read the 188
  whole papers and asked whether one source of data the study used met all needs: yes in 183. Opus read the other 5: yes in 4, no in 1.
  Opus did not read the 183. On 10 made-up cases the answers were all as expected.

## Steps

A step starts when the one before has passed its check, except that steps 3 and 4 (version 5), the judging of earlier pairs in step 6 (version 8) and steps 5 to 7 (version 10) may be done before step 2. The builder decides on no single condition, sentence or query. Nobody computes a score of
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

**1b. Needs and wishes (version 5).** Opus rates every remaining condition from the whole blanked paper: could the authors still do their main analysis with a
dataset that has everything but this? It doesn't see the first level. Fable rates the questions with a disagreement, by the same prompt and without knowing what is
disputed. Two of three ratings decide.

| | |
|---|---|
| Conditions rated | 930 |
| Opus gave the first level again | 841 (90%, kappa 0.77) |
| Disputed, in 70 questions | 89; Fable sided with Opus in 69 |
| Wish became need | 36 |
| Need became wish | 29 |
| Needs and wishes now | 651 and 279 |

In 4 more conditions, one each in 4 questions, the vote made a wish a need, but then no dataset the paper used would have counted as relevant for its own question. They stay
wishes, because the authors did the analysis with that dataset. The first model that set the levels was Opus as well, so the first two ratings are not independent.
The reason for every level is kept.

**Limit of 4.** Needs always stay. Wishes are added in an order drawn by the round's seed until the question has 4 conditions. A wish left out is neither in the
sentence nor in the label. 101 of the 279 wishes are used, 90 questions lose at least one, and 83 still have one. Labels are computed again from the
stored answers per condition. Pairs whose judge had stopped before a condition that now counts are judged again, about 200 of the pool. The 7 corrected labels
of version 4 are derived again in the same way.

**1c. Single conditions (version 6).** Opus splits the conditions of each question by the definition above, without seeing the paper, the levels, the sentence or what was removed.
Sonnet checks that nothing is lost or added and that every part is single. After four failed versions Fable decides, which happened in 9 questions.
Then Opus and Sonnet rate every condition from the whole blanked paper: need, wish or unsupported. They also list the types of data the main analysis works on
and which conditions name them. Fable rates the questions with a dispute. Two of three decide, first on support, then on the level. If the level is still tied, the level of the condition
it came from stays, and the condition is marked as disputed. A type of data that two models find missing is added as a need. The rules were fixed before the first real answer. On
made-up papers all three models gave all 17 expected answers.

| | |
|---|---|
| Conditions before and after splitting | 1,049 and 1,570, 650 of them unchanged |
| New conditions rated | 921 |
| Disputed between Opus and Sonnet | 95; Fable read 61 questions |
| Removed as unsupported, from conditions that had been kept | 38 |
| Back, from conditions that had been removed | 35 (14 needs, 21 wishes) |
| Wish became need | 26, and 4 more stay wishes by the rule of step 1b about the datasets the paper used |
| Need became wish | 28 |
| Still disputed | 4 |
| Questions with a missing type of data | 2 |

*How steady the ratings are.* The 570 kept conditions that needed no splitting were rated again as well. Both models gave the earlier result for 489 (86%),
one of them for 55, neither for 26 (5%). The earlier results stay, as fixed before, so some conditions are borderline.

*The limit of 4* was applied to the conditions before splitting, and the draw stays: a wish is used if it comes from a condition that was used. A wish that
comes back from a removed condition is added in the seed's order only while the question has fewer than 4 of the old conditions. Counted singly, a question now has a median of
6 conditions, at most 12. The sentences ask for about as much as before.

*Labels.* A dataset that met a condition meets all its parts. If it failed one, it is unknown which part it failed. A label stays if it is the same whichever part that was;
otherwise the pair is judged again. That is 488 of the 3,818 pairs counted, and it includes the about 200 of step 1b.

**2. Human check of the conditions.** Two readers who work on none of the engines rate all conditions of 10 papers, about 60, blind and
independently: supported or not, core or secondary. They get the single conditions of step 1c, so there are more than 60 (version 6). The papers are drawn by the first round's seed. Where the two agree, step 1 must have decided the
same (keep or not; from version 6 on, steps 1 and 1c together) in at least 80%, or the round stops (from version 10 on: or the report draws no conclusion). The same holds for the levels (version 5): where the two agree on core or secondary, steps 1b and 1c must have decided
the same in at least 80%. The readers rate all conditions of the 10 papers, also those the limit of 4 leaves out.

*Internal review (version 7).* Before any human reader started, an AI model (Claude Opus 5.6, version 10) answered the readers' page for the 10 papers, 86 conditions in 11 questions. It decided as steps 1 to 1c
did in 82 of 85 on supported or not (one "can't tell" left out), and in 74 of the 77 that both call supported on need or wish. The 3 differences on
the level are in one question, where it judged the whole paper instead of the one use of the data; the page is clearer now. Two removed conditions are doubtful. They stay
removed, because the conditions were already fixed. It also named possible missing requirements in all 11 questions, mostly coverage of the whole brain and enough participants.
They are not added, because dataset files often don't state them. This review doesn't count for the pass marks.

**3. Sentences.** A model writes each sentence from the conditions left after step 1b (from version 6 on, 1c) only, without paper, purpose, dataset or first sentence. Core
conditions are stated as needs, secondary ones as wishes. A second model checks that every condition is there and nothing is added. A sentence that
fails goes back up to three times. If it still fails, code builds a plain sentence from the conditions ("I need a dataset with ...") and the question is marked;
no question is dropped (version 4). The prompts are tested on made-up conditions and frozen before the first real one.

**4. Keyword queries.** One query per question, the same for all keyword engines, written by a model from the sentence alone. Every condition left
out is recorded with its reason; that it would be hard to find is not a valid one. Separately, outside researchers write queries for the 69 scored
questions of the public demand set, and the difference to the model's queries there is reported with an interval.

*The prompt (version 8)* is in [`round/version_b/keywords/`](round/version_b/keywords/) (`write_keywords.py`, sha256 `69fb7a82c0c90371…`). Opus writes, Sonnet checks for missing and
added requirements and bad reasons, and a query with a problem goes back up to three times. After that the last version stays and is marked. Valid reasons for leaving something out: single words can't
say how things belong together; it is an amount; it is something the dataset must not have; nearly every dataset has it; another term says it. The checker was right
on 13 of 13 made-up queries, and 13 of 13 made-up sentences got a query that passed. The prompt was changed once after the first test.

*Requests to OpenNeuro (version 9).* `write_filters.py` turns each keyword query into the request the site sends to its API (`DatasetSearchInput`, OpenNeuro commit `e5884bc7d9d271a7481867dcba6ed23059bcf4d0`, release v5.14.1). Opus sees the
sentence, the keyword query and the filters. It sets a filter only if a need calls for it, never for a wish, and drops the words that filter covers. It can't add words.
Sonnet checks, and a request with a problem goes back up to three times. If every word is covered, the whole keyword query stays, because the site doesn't rank results without keywords. All keywords go into one
entry, where any word may match.

| Filter | Filled in, of 1,991 public datasets on 24 December 2026 | All filters | Reliable filters |
|---|---|---|---|
| Modality | 97% | yes | yes |
| Number of participants | 97% | yes | yes |
| Species | 63% | yes | |
| Study type | 55% | yes | |
| Age, sex | 50% | yes | |
| Diagnosis | 36% | yes | |

Not offered are the site's free-text filters, which the keywords cover, and "Other" as diagnosis or study type, which would hide nearly every fitting dataset. The model is not told how often a field is filled in.
On 10 made-up needs in both versions, all 20 requests had the expected filters, and the checker was right on 8 of 8 made-up requests. The checking prompt and its reading were corrected during these tests.

All 376 requests of the round are written, and 373 passed the check. In the other 3 the checker still calls a filter missing after three retries; they stay as they are (version 10).

**5. Digest 1b**, the hash of the questions, queries and requests, is published. Then every engine runs once.

| Engine | Main run | Extra run |
|---|---|---|
| BIDS-Eye, frozen version | sentence | |
| embedding baseline | sentence | keywords |
| BM25 | keywords | sentence |
| OpenNeuro's own search, local copy, all filters (version 9) | request | |
| OpenNeuro's own search, local copy, reliable filters (version 9) | request | keywords without filters |

The local copy runs OpenNeuro's own code that turns a request into a search. It counts only if, on 20 unrelated queries, some of them with filters, its top 10 shares on average at least 90% with the live site. The extra runs separate the
engine from the form of its query.

*The local copy (version 10)* is in [`round/version_b/openneuro_search/`](round/version_b/openneuro_search/), with every version pinned in `pinned.json`. It holds the 1,991 public datasets that OpenNeuro's API returned on
25 December 2026. On the 20 unrelated searches, 9 of them with filters and all fixed beforehand, its top 10 shared 98.5% with the live site. Of the catalogue's 1,975 datasets only the 3 withdrawn ones are missing.
Results outside the catalogue are taken out.

*Live services (version 10).* Scigantic and NEMAR search get each sentence once, by their public interface, on the days the other engines run. Every answer is kept in full, and nobody looks at the results before digest 2b.
Their operators can see the questions from then on. They also got the first round's sentences on 21 December. An operator of Scigantic is a co-author of the builder on other work.

**6. Judging.** The top 10 of the main runs (five from version 9 on) and of the two live services (version 10) are judged with the first round's prompts and models. A pair is judged only
if it has no label yet. The labels of the pool, `depth` and `deep` are all reused, whatever the new sentence says, because a label belongs to a dataset
and a question's conditions. The judges also saw the first sentence, though. So 100 labelled pairs, drawn by the seed, are first judged again with the
new one, and the share of changed labels is compared with a repeat with the first sentence (`retest`). A cheap first filter that only rejects may be
used if it wrongly rejects at most 1% of the relevant and partially relevant pairs already labelled. `deep` ended with 1,492 of its 1,500 pairs. The human check of
100 labels stays as planned, on the pairs already drawn. Then **digest 2b**.

**Labels after splitting (version 8).** All 6,720 judged pairs of the 188 questions: the known-item check, the pool, `depth` and `deep`, without withdrawn datasets.

| Where the label comes from | Pairs |
|---|---|
| The pair's own stored answers: every way to fill in what is unknown gives the same label | 5,818 |
| Also the same condition, word for word, answered for the same dataset in another question | 37 |
| Also the judges' written reasons: Sonnet and Opus both say that they show which part failed | 468 |
| Judged again | 397 |

The two models saw the old condition, its parts and the reasons, but no question, dataset, label or level. A part is never set to met this way. On made-up reasons Opus gave 12 of
12 expected answers and Sonnet 11; the one miss was on the careful side. The 397 pairs are judged with the first round's judges and prompt and the new sentence, only on the conditions
still open. Known answers and new ones together give the label.

*Checks, fixed before the judging.* 40 of the 468 and 100 of the 5,855, drawn by the seed, are judged from scratch with the new sentence and all conditions. The 100 replace the comparison planned
above for the new sentences. We report the share of changed labels in both. If it is more than 10 percentage points higher in the 40 than in the 100, all 468 are judged again. These judgings
change no other label. The list is sealed in [`round/version_b/rejudge.age`](round/version_b/rejudge.age) (sha256 `dc429207ca674da6…`) and
is judged by the stage `listed` of the workflow `round-labels`.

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

- **Headline:** nDCG@10 as in the first protocol, but with every engine on the whole catalogue (version 11) without the 7 datasets newer than the first pin of BIDS-Eye (version 12), all pairs of the main runs, intervals resampled by paper (from version 8 on by group: questions whose papers used a common dataset, or come from the same paper, belong together), Holm's correction. Recall@100 is
  no longer a headline: it counts only relevant datasets that are already known.
- **BIDS-Eye against OpenNeuro's search (version 10):** "BIDS-Eye ahead" if it is ahead of both OpenNeuro runs; "OpenNeuro ahead" if at least one of them is ahead of BIDS-Eye; otherwise "no clear difference". Ahead means a higher mean and a corrected p below 0.05.
  So which filters are used can't work in favour of BIDS-Eye, whose builder runs this bench. Every other pair is reported by the same test.
- **Live services (version 10):** nDCG@10 of each next to BIDS-Eye on the same questions, with interval and uncorrected p, apart from the headline. NEMAR is compared on the 51 questions whose used datasets hold EEG, MEG or iEEG.
- **Robustness:** without questions that lost a core condition; without questions that still have disputed conditions after the third vote, if there are any; without those marked too strict; without the 7 label corrections of version 4; without the 35 questions with more than 4 needs before splitting; without the conditions still disputed after step 1c; without the 5 questions where one dataset may not have been enough (version 7); with each group of questions with nearly the same sentence (`question_groups.py`, at least 70% of the words shared) counted as one, and with intervals by paper (version 8); with core conditions only; with the rule before version 11, where right answers outside BIDS-Eye's declared index count neither way; with the 7 datasets of version 12 included; and with a dataset
  counted as right only if it meets every condition, which does not use the levels.
- **Neurobagel (version 9):** its public index of OpenNeuro held 952 datasets on 25 December 2026, 934 of them in the catalogue of 1,975. For 150 of the 188 questions it holds a dataset the paper used. A
  need can only be put as age, sex, diagnosis, assessment, type of scan, number of sessions or pipeline, and the index had a disorder as diagnosis for few datasets. A model turns each sentence into these
  fields, tested on made-up sentences first, and the filters are applied to a downloaded copy of the public index, so no question leaves the round. We report for how many questions every need can be put this way,
  and on the 934 datasets the share of its matches that are relevant and the share of the known relevant datasets it finds. The other engines' results are limited to the same datasets and cut to the same number.
  Only existing labels count, and the share of matches without a label is reported. This is not part of the headline. (Version 11 adds to this, see below.)
  From version 10 on: the copy comes from the files Neurobagel publishes (`neurobagel/openneuro-annotations`, commit `116676db7114b68338c48df2d6bb804c99e8c354`, 953 datasets). On 11 general filters it gave the node's count in 8
  and one dataset more in 3. The prompt ([`round/version_b/neurobagel/`](round/version_b/neurobagel/)) gave the expected filters for 9 of 9 made-up needs, and the checker was right on 6 of 6, after two changes to the prompts.
- **Neurobagel, how it is compared (version 11):** apart from the headline, by [`compare.py`](round/version_b/neurobagel/compare.py), next to the five main runs.
  - *Whole catalogue:* nDCG@10 on all 188 questions, every engine on the whole catalogue. Neurobagel doesn't rank, so its score is the mean over all orders of its matches, which can be computed exactly. A question without a match scores 0,
    and so do the 2 questions without a filter, because an empty filter would return the whole index. Both numbers are reported.
  - *Missing labels:* the top 10 of the other engines were judged, Neurobagel's matches were not. So it gets two scores. `low` counts a match without a label as not relevant, which works against it. `high` leaves it out, as for the other engines.
    That probably works in its favour, because a broad filter is then scored mostly on datasets other engines had put in their top 10; it is no upper bound.
  - *Who is ahead:* the test of the headline, Neurobagel against each main run, with Holm's correction over the 5 pairs. If `low` and `high` give the same result for all 5, that is the result. If not, 3 matches without a label per question
    (all, if there are fewer; at most 564 pairs) are drawn by the hash of the filter file, published with digest 1b, and judged as in step 6. The score with this sample then decides. The new labels count for all engines in that table and nowhere else.
    If the sample is not judged, the report shows both scores and draws no conclusion.
  - *Shared datasets:* the same scores on the datasets that both the catalogue and the local copy hold: 935, none of them among the 7 of version 12 (version 9 counted 934 on Neurobagel's server, whose index had one dataset less). A question without a right answer among them is left out for every engine.
  - *Same number:* on the shared datasets, Neurobagel and one run at a time, both cut to the shorter of their two lists, because a broad filter can match more datasets than a run returns (100). Reported are the share of results that are relevant,
    the share of the known relevant datasets found and the share of results without a label, on the questions where both have a result, with their number.
  - *What the report says with it:* Neurobagel is made to find participants across datasets by filters, not to answer such questions. Its index holds under half of the catalogue. A model set the filters, so the result is that of Neurobagel with these filters,
    and a person might choose others. The bench is hard on purpose.
- **Secondary:** recall@100 of the known relevant datasets; `used`@10; the engines' order when only the `used` datasets count as right; the extra
  runs, with the share of their results nobody judged.

## What happens to round 2026-12

It is published as ended, with its questions, labels and engine runs, together with this round's reveal and not before, because the two share papers
and conditions. Its scores are computed then and reported as a supplement, to show how much the weaknesses changed the results. The analyses in
[`EXPLORATORY.md`](EXPLORATORY.md) that check the judges hold for both rounds.

## Limits

- The conditions come from a model. Step 1 can remove unsupported ones. Step 1c finds a missing type of data, but no other missing condition.
- When single conditions were rated again, about 1 in 20 got a different result from both models.
- Core and secondary were decided by three ratings of Claude models, two of them by the same model, and are checked by people on 10 papers only.
- The limit of 4 leaves out 178 wishes, so the questions ask for less than the papers did.
- The models that write, check and judge are Claude models. A judge from another provider labels a sample.
- Files that are silent count against a dataset, even where its paper would show the condition. Where the paper could be read, this was wrong in 7 of 204
  pairs. "For each participant" is read strictly, so a dataset with a few missing values fails.
- The filters are set by a model. A person may choose others, or take one back when little is found.
- The bench tests the search for one dataset, not for several to combine.
- One archive, and one keyword query per question.

## The pipeline for new papers

The next round with new papers uses four separate calls: conditions from the paper, the check of step 1, the sentence from the conditions, and the
check of step 3, with step 1b after the second. From version 6 on, conditions are split and checked as in step 1c before the sentence is written. The code and prompts of steps 1, 3 and 4 go into `round/` before they are used here for the first time, except the check of step 1,
which was already running.
