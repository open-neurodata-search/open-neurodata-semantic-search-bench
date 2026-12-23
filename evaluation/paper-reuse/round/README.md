# Code of the round

Runs the steps of [PROTOCOL.md](../PROTOCOL.md) in GitHub Actions. Draft: the steps that call Claude ran
with real models on development papers on the builder's computer; no workflow has run on GitHub yet.

| Step | Workflow | Code |
|---|---|---|
| 4 prompts | `round-instructions.yml` | `inputs.py`, `inputs.tsv`, `instructions.py`, `FORMATS.md` |
| 6 catalogue, table, cards | `cards.yml` | `../metadata_table/` |
| 7 blanking, questions, order | `round-questions.yml` | `../blanking/`, `questions.py` |
| 8, 12 labels | `round-labels.yml` | `label.py`, `lookup.py`, `files.py` |
| 10, 12 digests | `round-digests.yml` | `digest.py` |
| 11 engines and baselines | `round-engines.yml` | `bidseye.sh`, `bm25.sh`, `runs.py`, `../../run_engine.py` |
| 13 reveal | `round-reveal.yml` | `reveal.py`; makes a draft release |

`agent.py` makes every model call and keeps its transcript. `sandbox/run.sh` runs a step in a container whose only way
out is a logging proxy. `seal.sh` encrypts what must stay closed until the reveal. `config.yaml` names the models.

Tests: `python -m pytest tests/test_round.py` runs the steps on made-up papers with a stand-in for Claude
(`testing/fake_claude.py`), without network or cost.

Needed before the first run: `age.pub` and `age-papers.pub` (the public keys of the round and of the paper texts; the second
private key is never published), the secrets `CLAUDE_CODE_OAUTH_TOKEN` (from `claude setup-token`; or `ANTHROPIC_API_KEY`, which then
is used instead), `AGE_KEY` and `AGE_PAPERS_KEY` in the environment `bench`, and run A's and B's prompts
merged as `instructions/A/` and `instructions/B/`. For BIDS-Eye: the secret `GEMINI_API_KEY`, and a release with
`bidseye_index.age`: the dump `bidseye_index.dump` (`pg_dump -Fc` without the contents of the tables that log searches or users),
sealed for the paper key with `seal.sh seal DIR bidseye_index.age papers`, because it holds abstracts and text from papers.

Freezing BIDS-Eye, shortly before run A's prompts are merged: choose the commit, make the dump, read the switches again
(`bidseye.env`), add papers used in development since to `../seen_papers.txt`, and commit `bidseye_freeze.txt` with the lines
`commit <40 hex>` and `index_sha256 <64 hex>`. `check_freeze.sh` stops the round if any of these changes after the seed.

The human check goes in as sealed files, made with `seal.sh seal DIR FILE.age` and committed in `human/`:
`question_check.age` holds `question_check.tsv` (question, keep or drop, why) for digest 1, `human_labels.age` holds
`human_labels.tsv` (question, dataset, label) for digest 2. `human_page.sh`, run on
the builder's computer after the pooled judging, makes the page for these 100 labels; digest 2 stops if other pairs were labelled.

The files of the judged datasets are fetched once, by the job `files`, and kept sealed as artifacts for 90 days: re-runs of a judging
shard read them from the run. They are kept in 8 parts, and judging shard K judges the pairs whose dataset is in part K, so it loads one
part. To go on in a new run (more budget, or a run that never finished), give the earlier one as `continue_run`:
its labels and files are taken over, and only pairs without a label are judged. For `pool`, `depth` and `deep` the answers of half-judged
pairs are taken over too.

A run that stops on the plan's usage limit is gone on with by the workflow `round-resume`: every half hour it re-runs the failed jobs of the
run named in the repository variable `RESUME_RUN`, if one of them stopped on that limit. It starts no run and changes no cap.

A dataset that OpenNeuro stops serving after the catalogue was built cannot be judged: its files cannot be fetched, and the job `files`
fails. `withdrawn.py` asks OpenNeuro about every dataset of the catalogue and writes `withdrawn.txt`; once that is committed, pairs with these
datasets are left out of pool, checks and set.

A run that reaches the plan's usage limit stops and keeps its finished calls: use "Re-run failed jobs" after the limit resets. Amounts in
USD are what the calls would cost at API prices.

Order: `round-instructions`, `round-questions`, `round-labels` (known), human check, `round-digests` (1), `round-engines`,
`round-labels` (pool, depth, rejected, sensitivity), human labels, `round-digests` (2), `round-reveal`.

## Checks of the judges

The plan, and what was known when it was made: [`EXPLORATORY.md`](../EXPLORATORY.md).

Added on 22 December 2026, after the pooled judging and before any score. They are not part of the protocol, change no
label and enter no digest. Each judges pairs again that already carry a label; the results are reported as exploratory.

| Stage of `round-labels` | Pairs | What differs | What it shows |
|---|---|---|---|
| `retest` | the 200 of `sensitivity` | nothing | how much two runs of the same judging differ |
| `order` | the same 200 | core conditions numbered last to first, then the secondary ones last to first | what the order of the conditions does, against `retest` |
| `outside` | every pair two judges saw, and the 100 of `rejected` | an OpenAI model judges alone, with the same prompt and tools (`outside.py`, `outside.yaml`; needs the secret `OPENAI_API_KEY`) | whether labels and scores depend on the provider of the judges |
| `decider` | every pair a decider settled | where the judges differ again, the first judge's model decides as well, from the same two answers | whether the decider sides with the judge of its own model |

The depth check can also run wider than the protocol's 20 questions and ranks 11 to 30: the inputs `depth_questions` and
`depth_ranks` of `round-labels`. The questions are the first in the seed's order, so a wider run holds the protocol's 20, and
with the earlier depth run among `labels_runs` only the pairs without a label are judged. Digest 2 takes the protocol's run.
Why: the relevant datasets are spread unevenly over the questions (most have one or two, a few have ten or more), so 20
questions give the number of datasets below rank 10 only to within a factor of about two.

Why: the decider is the second judge's model, and in the pooled judging its label matched the second judge's in 109 of the
122 pairs where it matched one of the two. All judges of the round are of one model family; only `outside` tests what that does.

## Recall below the pool

Added on 23 December 2026, before any score; exploratory, and in no digest. Engines return up to 100 results, but only their
top 10 are judged. So recall@100 is the recall of the datasets known to be relevant: too high, and unfair to an engine with
a relevant dataset at rank 11 to 100 that no engine had in its top 10.

The stage `deep` of `round-labels` judges a random sample of the results at ranks 11 to 100 that have no label, drawn by the
seed within ranges of ranks (`deep_sizes`). Give the known-item, pool and depth runs as `labels_runs`. `deep.py estimate`
scales the sample's hits up and gives each engine's recall@100 with intervals, over all questions together and not as the mean
per question, because a question has too few sampled pairs. It gives scores, so the workflow `round-analysis` (`recall`) runs it
only on the labels of digest 2 and seals the result. The same workflow (`totals`) prints the totals the checks were planned with.

`rescore.py` (`rescore` in `round-analysis`, after digest 2, sealed) gives recall@10 and scores every run again under other label
sets: the first judge's labels, the second judge's where it judged, and `unsure` counted as relevant or as not relevant. It also gives intervals and tests by paper, since some papers gave more than
one question, with Holm's correction for BIDS-Eye against the other runs.

What it cannot show: relevant datasets in no engine's first 100. Where few pairs are relevant, wrong labels weigh more, so the
sample's hits should also be checked by a person.
