# Open neurodata semantic search bench

Real requests for neuroscience data, with checked answers, for comparing
dataset search engines across open archives (OpenNeuro, DANDI, NEMAR and
others).

Every question comes from something a person actually asked for: a forum or
mailing-list post, a feature request, or the dataset-selection criteria in a
paper's methods. Each keeps its verbatim quote and source URL.

## Status

Early. Two question sets, one folder per question with its answer labels.
A first run format and scorer are below; both are open for change with the
people who want to use the benchmark.

| Set | Archive | Questions | Catalogue | Use | Labelled pairs |
|---|---|---|---|---|---|
| [`openneuro-demand-2026-11`](sets/openneuro-demand-2026-11/) | OpenNeuro | 70 (any modality) | 1,718 datasets, 2026-11-14 | development | 14,239 |
| [`openneuro-ephys-2026-12`](sets/openneuro-ephys-2026-12/) | OpenNeuro | 44 (EEG, MEG, iEEG) | 561 datasets, 2026-11-14 | public test | 1,237 |

Labels come from rules on recorded facts (files, sidecars, participants.tsv)
where those decide, and otherwise from LLM judges (Claude) with a review or a
second blind judge and a deciding pass. No domain expert has checked them
yet; reviews are welcome. Each row says how it was decided.

A hidden holdout set, with labels kept private and only scores published,
will follow.

`raw/` keeps the sets as first collected, unchanged; see
[`raw/README.md`](raw/README.md) for where they come from and how they were
built. `tools/convert_raw.py` rebuilds `sets/` from them.

## Scoring an engine

Write a run file, one line per question, best result first:

```
{"set": "openneuro-ephys-2026-12", "question": "e03", "ranking": ["openneuro:ds003061", "openneuro:ds002718"]}
```

Then:

```
pip install pyyaml
python3 tools/score.py score my_run.jsonl --out results/my-engine
```

It reports recall@100 (relevant, and relevant + partial), P@10, nDCG@10 and
average precision per set. Datasets nobody judged, or outside the catalogue
snapshot, count neither way and are reported separately. Details are in the
docstring of [`tools/score.py`](tools/score.py).

The summary carries a receipt: sha256 of the run file, the scorer and each
set's files. `python3 tools/score.py verify SUMMARY RUN` recomputes a published
score from the run file. For a hidden set, its digest
(`python3 tools/score.py digest`) is published before scoring, so the labels
can't be changed afterwards without it showing.

CI runs the scorer tests, validates every set and checks that the gold answers
score 1 and an empty run scores 0 ([`checks.yml`](.github/workflows/checks.yml)).
Results so far: [`results/`](results/).

## Contributing

New questions, for any archive, and corrections of existing labels are
welcome. There is a fixed pull request template for each; see
[CONTRIBUTING.md](CONTRIBUTING.md).

## Licence and citation

Data: CC-BY-4.0. Code: Apache-2.0. Cite with [CITATION.cff](CITATION.cff).
The data files carry a canary string; keep it in anything you publish from
them.
