> **What this folder holds.** Code, prompts, the proposed condition rules (`rules/`, not yet in PROTOCOL.md) and the metrics log (`METRICS.md`) of the December 2026 dry runs, copied from the builder's working folder.
> Left out on purpose: every file that holds question text, condition lists or model verdicts on them (reports, `final*.yaml`, ratings, the expert sheet and its key), because papers in `seen_papers.txt` stay in the round's pool and their dry-run questions must not be public before the reveal; and the paper texts and raw model outputs.
> Paths in the scripts point to the builder's machine.

# Paper-reuse bench: question-writing runs (December 2026)

**Purpose.** The paper-reuse bench measures how well dataset search engines find data for real research needs. Each question comes from an open-access paper that reused an OpenNeuro dataset: a model reads the paper, with every dataset name hidden, and writes down what data the authors needed, as they would have searched for it. These runs test whether those questions are good enough to build a benchmark on: does the writer capture the real need, without inventing requirements and without describing the one dataset the authors happened to use?

**Status.** The writer finds the right datasets and real needs (`used` correct 98–100%, need real 91–95%). It still adds detail the paper does not support as a need in about half of its questions. Raising the writer's effort from medium to high made no detectable difference. Open: (1) whether a structural change (arm D below) fixes the invented detail; (2) a domain check by a neuroscientist. The 30 questions in `rating/` were rated by Claude Fable 5.2 in a fresh claude.ai browser session, which is now the reference reviewer; no person has checked the ratings.

The protocol these runs belong to is `evaluation/paper-reuse/PROTOCOL.md` in the repository `open-neurodata-search/open-neurodata-semantic-search-bench`, branch `holdout-protocol`.

All measured numbers are also logged, one row each, in `METRICS.md`.

## Results

**Read this first.** Every quality number below is a verdict of one model reviewer, Claude Opus 5.5, grading questions written by Claude Opus 5.5. It has been compared with one other model, not with a person: Claude Fable 5.2 rated 30 questions (`rating/ratings_fable52.json`, scored in `rating/score_report_ratings_fable52.md`). Fable flags invented detail in 7 of 30 questions, the Opus reviewer in 13 (agreement 73%, kappa 0.43; on clean, 60%, kappa 0.20). So the Opus reviewer's invented rates below are probably about twice too high, and it misses problems Fable reports: a secondary need written as the main one, and relative phrasing ("from a different paradigm") a search engine cannot use.

Pooled over all reviewed questions of each run. A question can carry several flags, so the flag rows overlap and do not add up to 100%.

| | big/ | big2/ | armB/ |
|---|---|---|---|
| Writer | Opus 5.5, medium | Opus 5.5, medium | Opus 5.5, high |
| Rules | before the conditions rule | conditions rule | same as big2 |
| Papers | 45 (seed 20261211) | 45 (seed 20261213) | big2's 45, same text |
| Questions reviewed | 85 | 94 | 91 |
| Clean (higher is better) | 17 (20%) | 36 (38%) | 42 (46%) |
| Invented detail (lower is better) | 57 (67%) | 49 (52%) | 44 (48%) |
| Identifying detail (lower is better) | 24 (28%) | 13 (14%) | 9 (10%) |
| Rule break (lower is better) | 18 (21%) | 18 (19%) | 13 (14%) |
| Need real (higher is better) | 77 (91%) | 87 (93%) | 86 (95%) |
| `used` correct (higher is better) | 83 (98%) | 94 (100%) | 91 (100%) |
| Kept by quote check | 83/85 | 89/94 | 91/91 |

big/ and big2/ hold different papers and different rules, so they are not a paired comparison. big/ led to the conditions rule and was superseded by big2/. armB/ and big2/ are paired: same papers, same blanked text, same writer prompt and same reviewer prompt. Only the writer's effort differs.

**Effort, paired (armB against big2).**
- Unit: the paper. For each paper, the share of its reviewed questions that are clean, over both writer runs.
- Papers compared: 37 of 45. In 7 papers, neither arm wrote a question (the writer judged there was no searchable need). In 1 paper, arm B wrote questions but big2 did not.
- Over the same 37 papers, papers weighted equally: 40.4% clean in big2, 43.9% in armB.
- Difference: +3.5 points. 95% bootstrap interval −12 to +18 (10,000 resamples over papers, seed 0). Two-sided paired sign-flip randomisation test: p = 0.68. 15 papers better, 10 worse, 12 the same.
- This differs from the pooled table (38% against 46%) because the table weights each question and includes the one paper only armB had questions for.

**Conclusion.** No detectable effect of effort on the clean rate. With 37 papers, the run is too small to rule out differences of less than about 15 points in either direction.

**Row definitions** (each comes from the reviewer's verdict on one question; prompt in `bigrun/review_prompt.txt`):
- *Need real*: the paper shows that the authors needed this data ("yes"). "Partly" means real but misstated: too broad, too narrow or wrong emphasis.
- *Invented detail*: the question contains at least one requirement (number, threshold, scan, file, population) that the paper does not support as a need.
- *Identifying detail*: the question contains at least one detail that points to the one dataset the authors used rather than a kind of data, such as a study or site name or a distinctive combination copied from the dataset's description.
- *Rule break*: any other writer rule is broken, for example a question written for tool demonstration data.
- *`used` correct*: the dataset placeholders listed as used are exactly the ones the authors analysed for this need.
- *Clean*: need real = yes, sentence reads as a search, `used` correct, and no invented detail, identifying detail or rule break.
- *Kept by quote check*: every quote the writer gave was found in the paper, and every listed placeholder is named in a found quote.

## Cost

Model calls ran through the `claude` CLI on a Claude Max plan, so nothing was billed in money. The dollar amounts are the API-equivalent costs the CLI reports. big/ and big2/ did not record costs.
- armB/: $16.61 for 45 papers (writer twice per paper, retries, reviewer).
- costtest/: $4.77 for 39 calls on 3 papers (33k, 63k and 110k characters), covering arms A–D and the reviewer. Per paper: writer twice on Opus 5.5 at high effort about $0.21; on Fable 5.2 at high effort about $0.49; arm D with attackers about $0.64 (about $0.45 if one attacker call covers both runs); reviewer about $0.15.
- Most of the cost is the paper itself (17k–45k tokens) sent with every call. Hidden thinking was small: 600–1,100 tokens for Opus 5.5 and 1,400–2,000 for Fable 5.2.
- The CLI's default 1-hour prompt cache doubles the price of a paper read once. The armB and costtest runners use the 5-minute cache for the two identical writer runs (`FORCE_PROMPT_CACHING_5M=1`) and turn caching off for calls that run once (`DISABLE_PROMPT_CACHING=1`).

## Glossary

- **Blanked text**: the paper with every dataset name and accession replaced by a placeholder (`[DATASET-1]`, …), and the authors and institutions of the datasets by `[AUTHORS]` and `[INSTITUTION]`. Produced by code (`blank.py` in the repository).
- **Checked text** (`PMCID.checked.txt`): the blanked text after two checker models (Opus 5.5 and Sonnet 5.5, prompt `qgen/task_d_cli.txt`) named passages that still gave a dataset away, and `apply_check.py` blanked them. This is what the writer reads.
- **NEW-label fix**: a checker that finds a reused dataset without a placeholder (no accession number in the paper) labels it `NEW-1`, `NEW-2`, …, and `apply_check.py` turns it into the next free `[DATASET-n]`. Tested in `fixtest/`.
- **Writer**: the model that writes the questions (prompt `qgen/task_a_cli.txt`).
- **r1, r2**: two independent writer runs on the same paper, used to see whether the writer is stable.
- **Quote check**: `check_quotes.py` verifies the writer's quotes against the paper. A question that fails goes back to the writer once, with the reason, and is dropped if it fails again.
- **Conditions rule**: the writer rule that a question's conditions hold only what the need requires, not how the chosen dataset happens to be. Added after big/.
- **Reviewer**: a separate model call that grades each question against the paper (prompt `bigrun/review_prompt.txt`). It sees both runs and the paper, but not the datasets or which arm wrote the questions.
- **Chain** (`chain/`): the first end-to-end dry run on 10 papers: blanking, checkers, writer and quote check.
- **Arms**: the variants compared on the same papers.
  - A: Opus 5.5 at medium effort; these are the big2/ results.
  - B: Opus 5.5 at high effort.
  - C: Fable 5.2 at high effort.
  - D: Opus 5.5 at high effort with the conditions as a list, each with a quote and a source (prompt `qgen/task_a_list.txt`), followed by an attacker.
  - Only A and B have run on all 45 papers. All four ran on 3 papers in costtest/.
- **Attacker** (arm D, prompt `qgen/attack.txt`): a model that names conditions to delete because they only describe the chosen dataset, are post-hoc limits, or restate the analysis design. It can only delete. A script applies the deletions. In arm D one Opus 5.5 and one Sonnet 5.5 attacker run, and their deletions are combined.
- **jdgrun/** holds the prompts and scripts for labelling: first reader, judge, decider and the metadata lookup tool. **judge-dryrun/** holds the inputs chosen for the first labelling test: 3 questions and 60 datasets (3 used, 21 similar, 36 random), with the download log. That test has not run yet.

## Folders

| Folder | What |
|---|---|
| qgen/ | Prompts: writer, writer with condition list (arm D), checkers, attacker |
| bigrun/ | Runner for big/ and big2/ (`run.py`), reviewer prompt, analysis (`analyze.py`) |
| big/, big2/, armB/ | One folder per paper, plus `sample.txt`, `summary.txt`, `per_paper.json` and `questions_all.json` |
| costtest/ | Cost measurement: one JSON per call with token usage and cost |
| chain/, fixtest/ | 10-paper chain dry run; tests of the writer retry and the NEW-label fix |
| jdgrun/, judge-dryrun/ | See the glossary |
| flags1.txt, flags2.txt | Every reviewer flag from big/ and big2/, one per line (`dump_flags.py`) |
| full/out/, new/out/ | Blanking logs that the quote check needs |
| rating/ | `rate.html`: blind human rating of 30 questions (15 big2 run 1, the same draw as `big2/rate_these.md`; 15 armB run 1), paper text with the writer's quotes marked. `key.json` says which arm wrote each question: do not open it before rating. Rebuild with `make_rating_page.py`. Rated by Claude Fable 5.2 (claude.ai browser session, fresh, default settings, 2026-12-11): `ratings_fable52.json`. `score_rating.py <ratings.json>` scores the Opus reviewers (v1, v2) and the harm pass against it, writing `score_report_<name>.md` |
| audit/ | Step 3: what the blanking hid and whether it explains reviewer flags (`report.md`; no model calls). `proposed/`: a protocol and `apply_check.py` change that blanks only the identifying part of a passage, not applied |
| reviewv2/ | Step 2: Opus reviewer with the protocol's rule for "invented", on big2's unchanged questions (`big2/*/review_v2.*`). `review_v2_report.md` compares it with v1; fields with unchanged definitions show the reviewer's run-to-run noise. About $7.70 |
| fablerev/ | The same 30 questions rated by Claude Fable 5.2 through the CLI (effort high, one call per paper, page text and form wording; `ratings_fable52_cli.json`). `compare_report.md`: against the browser ratings, invented 77% agreement (kappa 0.38), need real 73% (kappa 0.10), clean 73% (kappa 0.46). About $7.30. Run b (`RUN=out_b`, `ratings_fable52_cli_out_b.json`) repeats run a on identical input; `compare_same_input.md` (from `compare_same.py`): invented 90% (kappa 0.75), clean and keep 97% (kappa 0.93). $7.21 |
| rules/ | Proposed condition rules (`condition_rules.md`) and the protocol change (`protocol.diff`, `proposed/PROTOCOL.md`), not applied. Prompts: `qgen/task_a_rules.txt` (writer), `qgen/check_rules.txt` (checker) |
| rulestest/ | Section 8 test of the rules: 29 papers (`sample.txt`: 14 with narrowing details, 10 controls, 5 more Fable-rated), Opus medium writer r1/r2, Fable 5.2 high checker twice on r1. `report.md` from `analyze.py`. Checker per condition: 98% agreement, kappa 0.92. 16 of 16 narrowing details in papers that still have a question are gone. About $22 |
| harm/ | Each v2 "invented" detail labelled narrows / describes_chosen_dataset / none, twice (`big2/*/harm_a.*`, `harm_b.*`); `harm_report.md`, `extra.py` (intervals, blanking check on v2 flags). 22% of questions have a narrowing detail; passes agree 94%. About $8.80 |

Per paper folder:
- `blanked.txt` and `PMCID.checked.txt`: the paper text (big/, big2/; armB/ reads big2's);
- `questions_r1` and `questions_r2`: writer output;
- `final_r1.yaml` and `final_r2.yaml`: after the quote check;
- `review.raw`: reviewer verdicts with reasons.

In `armB/PMC13009207`, the reviewer's JSON had one stray `}`. It was removed by hand; the original is `review.raw.orig`.

## Rerunning

- Models: `claude-opus-5-5` (writer, Opus checker, reviewer, Opus attacker), `claude-sonnet-5-5` (Sonnet checker and attacker), `claude-fable-5-2` (arm C). The CLI also makes small `claude-haiku-5-5` calls of its own.
- CLI: Claude Code 2.1.336, called as `claude -p --model … --effort … --tools "" --no-session-persistence --strict-mcp-config`, from an empty folder, with the prompt and paper on stdin.
- Effort:
  - big/ and big2/ did not set it. The environment set `CLAUDE_EFFORT=medium`, and the CLI settings put Opus 5.5 at medium.
  - armB/ and costtest/ set it explicitly: the reviewer at medium every time.
- Prompts: the files in `qgen/` and `bigrun/review_prompt.txt` are the ones used. The rules they implement are in PROTOCOL.md: the conditions rule, retry and NEW labels at commit `9f949b0`; the latest protocol commit is `d72d1c0`.
- Samples: `sample.txt` in each run folder. big/ seed 20261211, big2/ seed 20261213; armB/ reuses big2's sample and checked text.
- Paths: the scripts read their working folder from `PAPER_REUSE_WORK`. They expect `qgen/`, `bigrun/`, `big2/`, `full/out/`, `new/out/` and an empty folder `empty/` inside it. Example: `PAPER_REUSE_WORK=~/Desktop/paper-reuse-runs python3 armB/run.py armB`. Without the variable, they fall back to the session scratchpad they ran from. jdgrun/ also needs `jdg/meta.sqlite` and `jdg/files/` (the dataset metadata, 1.1 GB, not copied; `fetch_meta.py` on the `cards-ci` branch downloads it again).
- Note: the CLI's own model and system prompt change between versions, so a rerun gives similar but not identical questions.

## Exposure and development set

- Commit `d0d1c59` (pushed) names PMC12137808 together with the dataset it used, in `judge1/run.py` and `judge1/datasets.tsv`. Commit `a54d51b` removed both from the files, but they stay in the history. The history is not rewritten (decision of 2026-12-11): a rewrite cannot undo the exposure, and it would change every later commit hash. PMC12137808 is tagged as exposed.
- All 29 papers in the `sample.txt` files are the development set: the rules, prompts and checks were tuned on them, and their IDs are public here. None of them is held out. They are all listed in `../dry_run_papers.txt`, whose papers the protocol already leaves out of the round. Held-out papers are drawn fresh from the pool.
- Before each push, the added lines of every commit being pushed are scanned for accession numbers, PMC IDs, names of used or drawn datasets, and six-word overlaps with question or condition text.
