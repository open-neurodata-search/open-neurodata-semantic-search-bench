# Rules for what a question may require

Status: proposal, 2026-12-11. Not in PROTOCOL.md yet; `protocol.diff` next to this file shows the change.

## Why

Asking a reviewer "does this question contain a detail the paper does not support?" gave unstable answers. Two runs of the same model agreed on 77% of questions (kappa 0.38), and Opus and Fable disagreed about as often. A narrow question about a given detail agreed 94% (kappa 0.90). The task "what data did this paper need?" has no single right answer, so these rules do not try to find it. They make each decision mechanical, and where a case stays unclear they set the default: leave the condition out.

The price is that questions come out broader: a dataset with less than the authors had can count as relevant. That error is consistent across questions. The error it replaces, a condition copied from the dataset the authors happened to use, is not.

## 1. A condition needs a test and a quote

A question's conditions are a list. Each condition is one requirement a dataset must meet, and carries:

| field | content |
|---|---|
| `text` | the requirement, readable without the paper |
| `level` | `core` or `secondary` (section 4) |
| `test` | `stated` or `necessary` (section 2) |
| `quote` | a passage of the blanked paper, copied word for word, that shows the test |
| `step` | for `necessary` only: the analysis step that needs it, in a few words |

A condition with no test, or whose quote is not found in the paper, is removed. The search sentence may only name things that are also conditions. It names the main core conditions, those a searcher would type first, and no secondary one; each condition it names is marked `in_sentence: yes` (v4). A long sentence that lists every core condition reads like a list, not a search.

**Phrasing variants (v4, proposed).** Variants of a sentence are checked against the question by a blind round trip. A variant is equivalent when every condition marked `in_sentence` is present with the same meaning, and nothing it asks for lies outside the question's condition list; unmarked core conditions and secondary ones may appear or not. A headline over variants averages within each question first, then across questions, and reports how many variants each question kept. Plain-word variants that fail the check, and implied variants, are reported as their own sets, not dropped: they are what people type.

## 2. The two tests

A condition is allowed only if it passes one of them.

**Stated.** The paper gives it as a reason or criterion for choosing the data, before or while choosing: "we selected", "we needed", "required", "because it", "chosen for", "only datasets with". A sentence that describes the data the authors got ("the dataset contains 130 adults", "data were acquired at 3T") is not a statement of need, however exact.

**Necessary.** It answers: "If the dataset lacked this, which analysis step reported in the paper could not have been run?" The answer must name a step the paper reports (a model that is fitted, a comparison that is made, a file that is read). The test is against the analysis as the paper reports it, not against other analyses the authors could have chosen. A step that would only run differently or less well does not count.

If neither test passes, the condition stays out, even if it seems plausible or the dataset clearly has it.

## 3. Fixed cases

These are settled here, so no one has to judge them.

1. **Write the class, not the instance.** When a step needs a kind of thing and the dataset had one instance of it, the condition names the kind: "a depression severity score", not "the Beck Depression Inventory"; "a sedation manipulation", not "propofol"; "an MRI artefact", not "fat shift". The instance is allowed only if the step needs that instance (for example, a model that is trained on items of one named questionnaire).
2. **Sample traits stay out unless a test passes.** Age group, health status, sex, handedness, medication, language: none goes in because the sample had it. "Healthy controls" goes in when a reported step compares against them. "Adults" goes in when the paper says it chose adults, or a step cannot run on children.
3. **Numbers only when stated before choosing.** A number, range or threshold goes in only if the paper says the data was chosen to meet it: it was fixed before the data was chosen, or datasets were selected or rejected by it. Exclusions and cut-offs applied to data already chosen (ages 18–64, at least 350 volumes, at least ten per group) stay out. A power analysis or sample-size calculation reported for a dataset the authors already had stays out, even when the paper calls the number required (for example a minimum of 87 reported beside a sample of 88); the condition then says "large enough for <the step>", and only if the paper says size matters. Where the paper says "large" or "many", the condition says that and no number. If it is unclear whether a number came before or after the choice, it stays out.
4. **No relative wording.** Every condition must make sense to someone who has not read the paper. "From a different lab", "another paradigm", "independent of the training data", "similar to" fail. If the difference matters, name what must differ ("a task other than passive viewing") or leave it out.
5. **Recording details only when necessary.** Field strength, scanner, sequence parameters, sampling rate, channel count, run length, file format and preprocessing state go in only under one of the tests. "Raw continuous data" goes in when a reported step reads raw continuous data (re-referencing, filtering, epoching by the authors), not because the dataset happened to have it.
6. **Availability is not a condition.** "Openly available", "downloadable", "on OpenNeuro" are true of every dataset in the catalogue.
7. **No more than the step needs.** If a step needs two conditions, name these two; do not add the other properties of the dataset that the step happened to use.

## 4. Core and secondary

A condition is `core` if the paper's main analysis for this need cannot run without it. It is `secondary` if only one part of the analysis needs it (an extra comparison, a control analysis, a covariate).

The judge's labels then follow from the list:

- **relevant**: the dataset meets every condition;
- **partially relevant**: it meets every core condition, and misses at least one secondary one;
- **not relevant**: it misses a core condition.

`relevant_if` and `partially_if` are written from the list by code, not by the writer, so they cannot add conditions.

## 5. Which needs get a question

1. The first question is the data behind the paper's main result: the result the abstract reports first.
2. Another need gets its own question if it was met by a different dataset and feeds a different reported step (a replication sample, a normative reference, a training set for a model tested elsewhere). At most three, main need first.
3. A secondary analysis on the same data is not a new need. Its conditions are `secondary` conditions of the main question.
4. The existing reasons for writing no question stand: no reason and no implied need, nearly any dataset of that kind would do, or one particular dataset was needed.
5. **Too broad after the rules.** The rules remove conditions, so a need can end up so general that most datasets of its modality would meet it (any resting-state fMRI, any task fMRI). Then the dataset the authors used says little about what a searcher wanted, and the question is not written. The test: if the remaining conditions name only a modality and at most one broad trait (healthy adults, a task of any kind), write no question and say why.

   v4 (approved 2026-12-11): the test runs on core conditions only; secondary conditions do not narrow the need. A trait almost every dataset of the modality has (adults, 3 T, whole-brain coverage) does not count as a trait. A question with a single core condition is flagged by code to the checker, not dropped: the count depends on how the writer splits conditions, one condition can be specific, and a hard count would invite splitting. If the writer's own note says the paper states no selection criterion and most datasets of the kind would have served, no question is written. A trait is near-universal only if almost every dataset of the modality has it whatever its design; a property of the experimental design is not, unless almost every such dataset shares it.

   Further v4 rules (approved 2026-12-11):
   - A bare magnitude ("large", "many", "small", "few", no number) is secondary, never core: a judge cannot answer met or not met without a threshold, and on a core condition that guess decides relevant against not relevant. A magnitude in the paper's own words (a number, or "thousands of") may be core. Code: retry A, then moves a remaining bare magnitude to secondary. Judges give the count they found for every condition about an amount, so disagreements show as numbers; if agreement on these is poor, a fixed convention is set from those counts.
   - A condition names what the data has, not what it lacks: a contrast ("non-auditory") becomes the kind the paper names for its data ("tactile").
   - No sentence or condition names a dataset, cohort, consortium or study, whether blanked or not (blanking covers catalogue datasets only). Code: tokens that look like names (two capitals, or letters with digits, not on a list of technical terms) trigger retry A; a condition that still has one is dropped, and a sentence that still has one drops its question. On the v2 and v3 questions the check fires on 4 of 336 texts, all a disease abbreviation.
   - **v4 frozen (2026-12-11)** after the rerun below: the writer and checker prompts in qgen_prompts/ as of this commit are not changed on the development papers again.
   - Rare and common traits (approved 2026-12-11, after v4 on the 29 development papers dropped a diagnosis question and a paradigm question as too broad): a need is too broad when, beyond the modality, its core conditions name no rare trait and at most one common one. Common: a large share of the modality's datasets have it (healthy participants, a task of any kind). Rare: only a small share have it (a particular diagnosis, a particular paradigm); it makes the need specific on its own. How common a trait is is judged among all datasets of the modality, not among those that already meet another condition. "Any dataset meeting the conditions would have served" is true of every need and is no reason to drop one.
   - The papers dropped for a generic need so far are both methods papers: they test a method on whatever data of the modality was at hand, so their need is generic and a group comparison on the same data gives no second question (rule 5). Watch whether the too-broad test removes methods papers as a class.
   - The checker answers level_ok per condition: core means the analysis behind the result the abstract reports first for this need cannot run without it. Level changes go to retry B.
6. **The authors' own data.** A dataset the authors recorded themselves does not count as reuse (task statement, part a). If the paper describes recruiting or scanning the participants of the dataset it analyses, that dataset is their own, even if it is on OpenNeuro, and it gets no question. A paper whose only dataset is its own gets no question.
7. **Author overlap, checked by code (v4).** Rule 6 relies on the paper describing the recording, and misses authors who reuse a dataset they shared earlier and only cite it. So code compares, for every paper, the paper's authors (JATS `contrib`, surname and first initial) with the `Authors` of every catalogue dataset the paper cites (`dataset_description.json` at the pinned tag). Surname matches can be wrong, so an overlap never drops anything by itself: every question whose `used` has an overlap goes to the human check, which decides one of two outcomes and records it with a reason:
   - **drop**: the authors made the dataset; no search stands behind the question. The paper counts as own data.
   - **keep as first-party**: the overlap is a namesake, or the shared author had no part in choosing the data (for example a large consortium list). The question stays, tagged `first_party: true`, and its count is published.
   In the 29-paper test, 5 of 38 paper–dataset pairs overlapped: 3 the writer had already treated as own data, 2 were in `used` (both creators of the dataset among the authors).
8. **Needs only a group of datasets meets (v4).** Labels judge one dataset at a time. A need whose core conditions only a combination of datasets meets (for example two datasets holding different recordings of the same participants) gives no question; a secondary condition only a combination meets is left out. Both are listed under `group_needs` and counted, because they are needs the bench cannot represent.

## 6. Checking a question

A checker, a different call from the writer, reads the paper and each question, and gives every condition one verdict:

| verdict | when |
|---|---|
| `keep` | the quote shows the test, and for `necessary`, the step is reported and could not run without the condition |
| `delete` | the quote does not show the test, or the step could run without it, or a fixed case in section 3 excludes it |
| `too_specific` | the test holds for a class, but the condition names an instance (case 3.1) |

Each verdict comes with a one-line reason. The checker does not rewrite anything. A question with any `delete` or `too_specific` verdict goes back to the writer once, with the reasons, as after a failed quote check. If the second version still fails, the failing conditions are removed by code; if a core condition is removed and no core condition is left, the question is dropped.

The checker also answers four questions per question, each yes or no with a reason:

- **main**: is the first question the data behind the main result (section 5.1)?
- **missing**: is a core condition missing that a test would pass (a requirement the question leaves out)?
- **too_broad**: after its verdicts, do the conditions left name only a modality and at most one broad trait (section 5.5)?
- **own_data**: does the paper describe recording the dataset in `used` itself (section 5.6)?

These are reported. "No" on main, or "yes" on missing, sends the question back to the writer once, like a failed condition. "Yes" on too_broad or own_data drops the question; its reason is kept in the run's record.

## 7. Examples from the dry runs

These come from big2 and are here for human readers. They must not go into the agents' instructions (PROTOCOL.md, rule 1).

| question said | rule | outcome |
|---|---|---|
| "healthy adults" for building edge-level connectivity networks | 2: the step runs on any age; the paper does not say it chose adults | delete "adults"; keep "healthy" only if a step compares with patients |
| BDI scores required; other scales only partial | 3.1 | `too_specific`: "a depression severity score" |
| ages 18–64; at least ten controls per sex and site | 3.3: cut-offs the authors applied to data they had | delete |
| "from a different lab and task", "from a different paradigm" | 3.4 | delete, or name what must differ |
| fat-shift artefacts as the example quality problem | 3.1 | `too_specific`: "known image quality problems" |
| "independent of NSD but sharing some of its images" | 3.4, and it points to one dataset | delete |
| healthy-control T1 scans for a template, while the main result is about patients with annotated lesions | 5.1 | main: no; the patient need comes first |
| conditions presented once per run | 2: the reliability step needs repeats across runs, not exactly one per run | delete, keep "conditions repeated across runs" |
| "publicly downloadable" | 3.6 | delete |
| separate echo images, for comparing first- and second-echo motion estimates | 2: necessary, step named | keep, core |
| a minimum of 87 participants from a power analysis, reported beside a dataset of 88 | 3.3: a calculation for data already chosen | delete; "large enough for <step>" only if the paper says size matters |
| whole-brain fMRI with rest and task scans, for a method shown to work on either | 5.5: modality and one broad trait left | too_broad: no question |
| a paper that describes recruiting and scanning its own participants | 5.6 | own_data: no question |

## 8. How to test these rules before using them

0. First check, no new labels: run the checker on the 30 questions rated on 2026-12-11. It should catch the cases Fable flagged there: seven conditions copied from the chosen dataset, three relative wordings, one identifying detail, Q19 as too broad, Q20 as own data, and the 87-participant minimum in Q27 and Q28. Those ratings are one model's from one read of each paper, so this is a sanity check, not a gold standard.
1. Two runs of the checker in section 6 on the 30 rated questions, same model and input. Success: agreement on `delete` per condition with kappa above 0.6 (now 0.38 per question for "invented").
2. One writer run under these rules on the 14 papers with narrowing details and 10 without. Measured: how many of the 25 narrowing details are gone, how many conditions the checker deletes in the control papers, and how often `main` and `missing` fire.
3. Whether the questions really err on the broad side, and in the same direction each time, is a claim this test has to show. It goes into the protocol's Known limits only after the test: compare, in step 2, how many conditions the checker deletes against how often `missing` fires.
