# Open neurodata semantic search bench

Questions about neuroscience data with checked answers, for comparing dataset
search engines across open archives (OpenNeuro, DANDI, NEMAR and others).

A question is a search request ("resting-state MEG from people with psychotic
disorders"). Its answers are the datasets of an archive labelled against a
written rule: relevant, partially relevant or not relevant. Engines return a
ranked list per question; a shared scorer compares it with the labels.

Every question states its origin (a real request with its quote and source,
written by a domain expert, or other), and every label states how it was
decided. Every set states who contributed it and which search engines its
contributors work on.

## Sets

| Set | Archive | Questions | Origin | Catalogue | Use | Labelled pairs | Contributed by |
|---|---|---|---|---|---|---|---|
| [`openneuro-demand-2026-11`](data/sets/openneuro-demand-2026-11/) | OpenNeuro | 70 (any modality) | real requests | 1,718 datasets, 2026-11-14 | development | 14,239 | BIDS-Eye team |
| [`openneuro-ephys-2026-12`](data/sets/openneuro-ephys-2026-12/) | OpenNeuro | 44 (EEG, MEG, iEEG) | real requests | 561 datasets, 2026-11-14 | development | 1,237 | BIDS-Eye team |

Each set's `set.yaml` describes its catalogue, how its labels were made, and
what each `decided_by` value means. For the two sets above: rules on recorded
facts (files, sidecars, participants.tsv) where those decide, otherwise LLM
judges (Claude) with a review, or two blind judges and a deciding pass. No
domain expert has checked these labels yet; reviews are welcome. BIDS-Eye was
tuned on both sets, so its scores on them are not a fair comparison. The ephys
set was first published as a test set and changed to development on 2026-12-08.
A new test set, made only after BIDS-Eye was frozen, will follow
([protocol](evaluation/paper-reuse/PROTOCOL.md)).

`data/raw/` keeps sets in the form they were contributed, with links to where
they were built; see [`data/raw/README.md`](data/raw/README.md).

## Scoring an engine

Write a run file, one line per question, best result first:

```
{"set": "openneuro-ephys-2026-12", "question": "e03", "ranking": ["openneuro:ds003061", "openneuro:ds002718"]}
```

Then:

```
pip install pyyaml
python3 evaluation/score.py score my_run.jsonl --out results/my-engine
```

It reports, per set and with 95% bootstrap intervals, metrics that answer
different questions, as precision and recall do: nDCG@10 (are the first
results right?), recall@100 (are the right answers found? relevant, and
relevant + partial; capped, so a question with more than 100 right answers can
still score 1), Q-measure (both over the whole list), rank-biased precision
with its residual (how much datasets without a label could still change the
score) and, for questions from papers, whether a dataset the authors used is
in the top 10. `score.py compare A.jsonl B.jsonl` gives paired differences
between two runs with intervals and p-values. Datasets nobody judged, or outside the catalogue
snapshot, count neither way and are reported separately. Details are in the
docstring of [`evaluation/score.py`](evaluation/score.py). The run format and the
scorer are a first proposal, open for change.

The summary carries a receipt: sha256 of the run file, the scorer and each
set's files. `python3 evaluation/score.py verify SUMMARY RUN` recomputes a published
score from the run file. For a hidden set, its digest
(`python3 evaluation/score.py digest`) is published before scoring, so the labels
can't be changed afterwards without it showing.

CI runs the scorer tests, validates every set and checks that the gold answers
score 1 and an empty run scores 0 ([`checks.yml`](.github/workflows/checks.yml)).
Results so far: [`results/`](results/).

## Contributing and maintainers

New questions and sets, for any archive, and corrections of existing labels
are welcome, by pull request or issue; see [CONTRIBUTING.md](CONTRIBUTING.md).

Maintainers list the search engines they work on, and don't decide alone on
sets their engines are scored on; see [MAINTAINERS.md](MAINTAINERS.md).

## Licence and citation

Data: CC-BY-4.0, code: Apache-2.0 ([LICENSE-DATA](LICENSE-DATA), [LICENSE](LICENSE)).
Quoted requests stay with their authors; see [NOTICE.md](NOTICE.md).
Cite with [CITATION.cff](CITATION.cff). The data files carry a canary string;
keep it in anything you publish from them.
