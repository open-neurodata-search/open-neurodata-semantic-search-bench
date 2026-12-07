# Open neurodata semantic search bench

Real requests for neuroscience data, with checked answers, for comparing
dataset search engines across open archives (OpenNeuro, DANDI, NEMAR and
others).

Every question comes from something a person actually asked for: a forum or
mailing-list post, a feature request, or the dataset-selection criteria in a
paper's methods. Each keeps its verbatim quote and source URL.

## Status

Early. Two question sets, one folder per question with its answer labels.
A common interface for engine results and a scorer come next; they will be
agreed with the people who want to use the benchmark.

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

## Contributing

New questions, for any archive, and corrections of existing labels are
welcome. There is a fixed pull request template for each; see
[CONTRIBUTING.md](CONTRIBUTING.md).

## Licence and citation

Data: CC-BY-4.0. Code: Apache-2.0. Cite with [CITATION.cff](CITATION.cff).
The data files carry a canary string; keep it in anything you publish from
them.
