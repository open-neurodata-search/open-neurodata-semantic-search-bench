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
its labels and files are taken over, and only pairs without a label are judged.

A run that stops on the plan's usage limit is gone on with by the workflow `round-resume`: every half hour it re-runs the failed jobs of the
run named in the repository variable `RESUME_RUN`, if one of them stopped on that limit. It starts no run and changes no cap.

A dataset that OpenNeuro stops serving after the catalogue was built cannot be judged: its files cannot be fetched, and the job `files`
fails. `withdrawn.py` asks OpenNeuro about every dataset of the catalogue and writes `withdrawn.txt`; once that is committed, pairs with these
datasets are left out of pool, checks and set.

A run that reaches the plan's usage limit stops and keeps its finished calls: use "Re-run failed jobs" after the limit resets. Amounts in
USD are what the calls would cost at API prices.

Order: `round-instructions`, `round-questions`, `round-labels` (known), human check, `round-digests` (1), `round-engines`,
`round-labels` (pool, depth, rejected, sensitivity), human labels, `round-digests` (2), `round-reveal`.
