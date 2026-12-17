# Paper-reuse bench: question-writing runs (December 2026)

**Purpose.** The paper-reuse bench measures how well dataset search engines find data for real research needs. Each question comes from an open-access paper that reused an OpenNeuro dataset: a model reads the paper, with every dataset name hidden, and writes down what data the authors needed, as they would have searched for it. Under the proposed condition rules (`rules/condition_rules.md`), a requirement enters a question only if it passes one of two tests, each shown by a quote: the paper states it as a reason for choosing the data, or an analysis step the paper reports could not have run without it. These runs test whether those questions are good enough to build a benchmark on: does the writer capture the real need, without inventing requirements and without describing the one dataset the authors happened to use?

**Status.** The writer finds the right datasets and real needs (`used` correct 98–100%, need real 91–95%). Under the older writer prompt (big/, big2/, armB/; the Results table below), it adds detail the paper does not support as a need in about half of its questions. Raising the writer's effort from medium to high made no detectable difference. The condition rules address the invented detail. In rulestest/, all 16 narrowing details in papers that still have a question are gone, and two checker passes agree on 98% of conditions (kappa 0.92). In rulestest2/, with the v2 prompts, the same 29 papers give 23 questions, 8 papers get none, and the checker agrees with itself on 95% of 154 conditions (kappa 0.83). Open: (1) the rules are not in PROTOCOL.md yet (`rules/protocol.diff`); (2) a domain check by a neuroscientist; (3) arm D has run on 3 papers only (costtest/). The 30 questions in `rating/` were rated by Claude Fable 5.2 in a fresh claude.ai browser session, which is now the reference reviewer; no person has checked the ratings.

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
- **Checked text** (`PMCID.checked.txt`): the blanked text after two checker models (Opus 5.5 and Sonnet 5.5, prompt `qgen_prompts/task_d_cli.txt`) named passages that still gave a dataset away, and `apply_check.py` blanked them. This is what the writer reads.
- **NEW-label fix**: a checker that finds a reused dataset without a placeholder (no accession number in the paper) labels it `NEW-1`, `NEW-2`, …, and `apply_check.py` turns it into the next free `[DATASET-n]`. Tested in `fixtest/`.
- **Writer**: the model that writes the questions (prompt `qgen_prompts/task_a_cli.txt`).
- **r1, r2**: two independent writer runs on the same paper, used to see whether the writer is stable.
- **Quote check**: `check_quotes.py` verifies the writer's quotes against the paper. A question that fails goes back to the writer once, with the reason, and is dropped if it fails again.
- **Conditions rule**: the writer rule that a question's conditions hold only what the need requires, not how the chosen dataset happens to be. Added after big/.
- **Reviewer**: a separate model call that grades each question against the paper (prompt `bigrun/review_prompt.txt`). It sees both runs and the paper, but not the datasets or which arm wrote the questions.
- **Chain** (`chain/`): the first end-to-end dry run on 10 papers: blanking, checkers, writer and quote check.
- **Arms**: the variants compared on the same papers.
  - A: Opus 5.5 at medium effort; these are the big2/ results.
  - B: Opus 5.5 at high effort.
  - C: Fable 5.2 at high effort.
  - D: Opus 5.5 at high effort with the conditions as a list, each with a quote and a source (prompt `qgen_prompts/task_a_list.txt`), followed by an attacker.
  - Only A and B have run on all 45 papers. All four ran on 3 papers in costtest/.
- **Attacker** (arm D, prompt `qgen_prompts/attack.txt`): a model that names conditions to delete because they only describe the chosen dataset, are post-hoc limits, or restate the analysis design. It can only delete. A script applies the deletions. In arm D one Opus 5.5 and one Sonnet 5.5 attacker run, and their deletions are combined.
- **labelling_prompts/** holds the prompts and scripts for labelling: first reader, judge, decider and the metadata lookup tool. **judge-dryrun/** holds the inputs chosen for the first labelling test: 3 questions and 60 datasets (3 used, 21 similar, 36 random), with the download log. That test has not run yet.

## Folders

| Folder | What |
|---|---|
| qgen_prompts/ | Prompts: writer, writer with condition list (arm D), checkers, attacker |
| bigrun/ | Runner for big/ and big2/ (`run.py`), reviewer prompt, analysis (`analyze.py`) |
| big/, big2/, armB/ | One folder per paper, plus `sample.txt`, `summary.txt`, `per_paper.json` and `questions_all.json` |
| costtest/ | Cost measurement: one JSON per call with token usage and cost |
| chain/, fixtest/ | 10-paper chain dry run; tests of the writer retry and the NEW-label fix |
| labelling_prompts/, judge-dryrun/ | See the glossary |
| flags1.txt, flags2.txt | Every reviewer flag from big/ and big2/, one per line (`dump_flags.py`) |
| full/out/, new/out/ | Blanking logs that the quote check needs |
| rating/ | `rate.html`: blind human rating of 30 questions (15 big2 run 1, the same draw as `big2/rate_these.md`; 15 armB run 1), paper text with the writer's quotes marked. `key.json` says which arm wrote each question: do not open it before rating. Rebuild with `make_rating_page.py`. Rated by Claude Fable 5.2 (claude.ai browser session, fresh, default settings, 2026-12-11): `ratings_fable52.json`. `score_rating.py <ratings.json>` scores the Opus reviewers (v1, v2) and the harm pass against it, writing `score_report_<name>.md` |
| audit/ | Step 3: what the blanking hid and whether it explains reviewer flags (`report.md`; no model calls). `proposed/`: a protocol and `apply_check.py` change that blanks only the identifying part of a passage, not applied |
| reviewv2/ | Step 2: Opus reviewer with the protocol's rule for "invented", on big2's unchanged questions (`big2/*/review_v2.*`). `review_v2_report.md` compares it with v1; fields with unchanged definitions show the reviewer's run-to-run noise. About $7.70 |
| fablerev/ | The same 30 questions rated by Claude Fable 5.2 through the CLI (effort high, one call per paper, page text and form wording; `ratings_fable52_cli.json`). `compare_report.md`: against the browser ratings, invented 77% agreement (kappa 0.38), need real 73% (kappa 0.10), clean 73% (kappa 0.46). About $7.30. Run b (`RUN=out_b`, `ratings_fable52_cli_out_b.json`) repeats run a on identical input; `compare_same_input.md` (from `compare_same.py`): invented 90% (kappa 0.75), clean and keep 97% (kappa 0.93). $7.21 |
| rules/ | Proposed condition rules (`condition_rules.md`) and the protocol change (`protocol.diff`, `proposed/PROTOCOL.md`), not applied. Prompts: `qgen_prompts/task_a_rules.txt` (writer), `qgen_prompts/check_rules.txt` (checker) |
| rulestest/ | Section 8 test of the rules: 29 papers (`sample.txt`: 14 with narrowing details, 10 controls, 5 more Fable-rated), Opus medium writer r1/r2, Fable 5.2 high checker twice on r1. `report.md` from `analyze.py`. Checker per condition: 98% agreement, kappa 0.92. 16 of 16 narrowing details in papers that still have a question are gone. About $22 |
| rulestest2/ | The same 29 papers with the v2 prompts (`qgen_prompts/task_a_rules_v2.txt`, `qgen_prompts/check_rules_v2.txt`): the checker's `too_specific` verdict becomes `generalise` with a proposed wording, relative reasons are rewritten as a property (`from_relative`), a named instance needs "or equivalent". Opus medium writer r1 only, Fable 5.2 high checker twice. 23 final questions; checker verdicts keep 127, generalise 20, delete 7; all 20 generalisations adopted. `report.md`, `counters.json`. About $23.50 |
| rulestest3/ | One checker pass (v3, checkable-property rule) on rulestest2's questions. The rule fired on 2 of 147 conditions, both in one question. About $10.40 |
| rulestest4/, rulestest4b/, rulestest4c/ | v4 question rules (`qgen_prompts/*_v4.txt`) on one or two chosen papers, three runs while the rules were adjusted |
| rulestest5/, rulestest5b/ | v4 on the 29 development papers; 5b reruns the papers that had no v4 question after the rare-trait fix. Together they hold the 20 v4 questions (`final.yaml` per paper), frozen on 2026-12-11 |
| authors/ | Author overlap between the 29 test papers and their datasets, by code |
| phrase/ | Phrasing variants of five questions (Sonnet, low effort) and their comparison |
| judge1/ | Labelling stage 1: 1 question, 16 datasets, per-condition judges (Opus, Sonnet) and decider |
| judge2/ | Labelling stage 2: 5 v3 questions, 56 datasets drawn by code; includes the known-item check for 6 used pairs |
| judge3/ | First readers on the datasets used by the 23 v3 questions (cross pairs); also holds the cards, table and files of those datasets, which judge4/ reads |
| judge4/ | The 20 v4 questions: first readers, two judges on the 42 flagged cross pairs (`claude_result.json`), and the known-item check on the 26 used pairs (`run.py --known`, `known_result.json`, 2026-12-14). `JUDGING_NOTES.md`, `report.md`, `result.json` and `gold_test_set/` describe the mixed Claude and Codex state of 2026-12-11 |
| rulestest6/ | Checker v5 (`qgen_prompts/check_rules_v5.txt`: conditions must be decidable from a dataset's descriptive files) on the 20 v4 questions, checker only, compared with the known-item check. `report.md`. About $9. `apply.py` applied the edits to three questions (`<paper>/final.yaml`), which `pool100/run.py` reads in place of the v4 files |
| pooldry/ | Pooling dry run: first readers that see the core conditions, three models, and the prompt-caching test |
| cards_all/ | `cards/`: the 1,975 cards of GitHub Actions run 49334689544 (2026-12-14), archive next to it. `cards_local_1213/`, `tables/`, `mirror/`, `logs/`: the local build of 2026-12-13, stopped at 87 datasets |
| cards_run/ | Files and table rows of the pooled datasets, fetched with the run's code and pinned catalogue (`pool100/fetch_files.py`), for the judges' lookup tools. `cards` links to `cards_all/cards` |
| pool100/ | Depth-100 pooling test on the 20 v4 questions: baselines (`bm25_only.py`, `baselines.py`), the pool by rank band (`run.py --pool`), judging band by band (`run.py --judge --upto N`). Band 1 (BM25 ranks 1-10, 190 pairs) judged 15 Dec for $31; `chain_band1.sh` ran fetch, merge, check and judging; `result_band1.json`. Earlier runs and pools in `v4_1214/`, `v5_1215a/` |
| codecheck/ | Pilot of 15 Dec: the authors' analysis code as a second witness for the questions. `repos.py` clones and pins linked GitHub repositories (code and text only, never run), `run.py` classifies them, summarises what the code demands of its data, and checks each condition against the code (supported / contradicted / not in code). 5 papers, $3.59, `report.md`. Version 2 (`run2.py`, `report_v2.md`): all 12 papers with a link, 93 conditions, none contradicted. `plant.py`: planted false conditions, 22 of 26 caught, no false alarm |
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
- Prompts: the files in `qgen_prompts/` and `bigrun/review_prompt.txt` are the ones used. The rules they implement are in PROTOCOL.md: the conditions rule, retry and NEW labels at commit `9f949b0`; the latest protocol commit is `d72d1c0`.
- Samples: `sample.txt` in each run folder. big/ seed 20261211, big2/ seed 20261213; armB/ reuses big2's sample and checked text.
- Paths: the scripts read their working folder from `PAPER_REUSE_WORK`. They expect `qgen_prompts/`, `bigrun/`, `big2/`, `full/out/` and `new/out/` inside it. Each script starts the CLI from a temporary empty folder (`.cwd_…`) that it creates inside the working folder and removes when it ends; until 2026-12-15 this was a fixed folder `empty/`. Example: `PAPER_REUSE_WORK=~/Desktop/paper-reuse-runs python3 armB/run.py armB`. Without the variable, the scripts that need it stop with a message. jdgrun/ also needs `jdg/meta.sqlite` and `jdg/files/` (the dataset metadata, 1.1 GB, not copied; `fetch_meta.py` on the `cards-ci` branch downloads it again).
- Note: the CLI's own model and system prompt change between versions, so a rerun gives similar but not identical questions.
