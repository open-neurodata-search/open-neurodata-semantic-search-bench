# Code of the round

Runs the steps of [PROTOCOL.md](../PROTOCOL.md) in GitHub Actions. Draft: not run with a real model yet.

| Step | Workflow | Code |
|---|---|---|
| 4 prompts | `round-instructions.yml` | `instructions.py`, `FORMATS.md` |
| 6 catalogue, table, cards | `cards.yml` | `../metadata_table/` |
| 7 blanking, questions, order | `round-questions.yml` | `../blanking/`, `questions.py` |
| 8, 12 labels | `round-labels.yml` | `label.py`, `lookup.py` |
| 10 digests, 11 engines, 13 reveal | not written yet | |

`agent.py` makes every model call and keeps its transcript. `sandbox/run.sh` runs a step in a container whose only way
out is a logging proxy. `seal.sh` encrypts what must stay closed until the reveal. `config.yaml` names the models.

Tests: `python -m pytest tests/test_round.py` runs the steps on made-up papers with a stand-in for Claude
(`testing/fake_claude.py`), without network or cost.

Needed before the first run: `age.pub` (the round's public key), `inputs.tsv` (name and address of each guideline the
prompt writer reads), the secrets `ANTHROPIC_API_KEY` and `AGE_KEY` in the environment `bench`, and run A's and B's prompts
merged as `instructions/A/` and `instructions/B/`.
