# Code of the round

Runs the steps of [PROTOCOL.md](../PROTOCOL.md) in GitHub Actions. Draft: the steps that call Claude ran
with real models on development papers on the builder's computer; no workflow has run on GitHub yet.

| Step | Workflow | Code |
|---|---|---|
| 4 prompts | `round-instructions.yml` | `instructions.py`, `FORMATS.md` |
| 6 catalogue, table, cards | `cards.yml` | `../metadata_table/` |
| 7 blanking, questions, order | `round-questions.yml` | `../blanking/`, `questions.py` |
| 8, 12 labels | `round-labels.yml` | `label.py`, `lookup.py` |
| 10, 12 digests | `round-digests.yml` | `digest.py` |
| 11 engines and baselines | `round-engines.yml` | `bidseye.sh`, `bm25.sh`, `runs.py`, `../../run_engine.py` |
| 13 reveal | `round-reveal.yml` | `reveal.py`; makes a draft release |

`agent.py` makes every model call and keeps its transcript. `sandbox/run.sh` runs a step in a container whose only way
out is a logging proxy. `seal.sh` encrypts what must stay closed until the reveal. `config.yaml` names the models.

Tests: `python -m pytest tests/test_round.py` runs the steps on made-up papers with a stand-in for Claude
(`testing/fake_claude.py`), without network or cost.

Needed before the first run: `age.pub` (the round's public key), `inputs.tsv` (name and address of each guideline the
prompt writer reads), the secrets `ANTHROPIC_API_KEY` and `AGE_KEY` in the environment `bench`, and run A's and B's prompts
merged as `instructions/A/` and `instructions/B/`. For BIDS-Eye: the secret `GEMINI_API_KEY`, `bidseye.env` (its feature
switches as on bidseye.xyz, no secrets), a release with `bidseye_index.dump` (`pg_dump -Fc` without the tables that log
searches or users), and that file's hash in `bidseye_index.sha256`, committed before the questions exist.

The human check goes in as sealed files, made with `seal.sh seal DIR FILE.age` and committed in `human/`:
`question_check.age` holds `question_check.tsv` (question, keep or drop, why) for digest 1, `human_labels.age` holds
`human_labels.tsv` (question, dataset, label) for digest 2. The page for labelling the 100 pairs is not written yet.

Order: `round-instructions`, `round-questions`, `round-labels` (known), human check, `round-digests` (1), `round-engines`,
`round-labels` (pool, depth, rejected, sensitivity), human labels, `round-digests` (2), `round-reveal`.
