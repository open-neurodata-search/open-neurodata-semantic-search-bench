# Open neurodata semantic search bench

Real requests for neuroscience data, with checked answers, for comparing
dataset search engines across open archives (OpenNeuro, DANDI, NEMAR and
others).

Every question comes from something a person actually asked for: a forum or
mailing-list post, a feature request, or the dataset-selection criteria in a
paper's methods. Each keeps its verbatim quote and source URL.

## Status

Early. `raw/` holds the question sets as they were first collected, unchanged.
A common format for questions, answers and engine results, and a scorer, come
next. They will be agreed with the people who want to use the benchmark.

| Set | Archive | Questions | Collected | Answers |
|---|---|---|---|---|
| [`raw/openneuro/demand-2026-11`](raw/openneuro/demand-2026-11/) | OpenNeuro | 70 (any modality) | 2026-11-14 | labelled, not yet added here |
| [`raw/openneuro/ephys-2026-12`](raw/openneuro/ephys-2026-12/) | OpenNeuro | 44 (EEG, MEG, iEEG) | 2026-12-03 | labelled, not yet added here |

See [`raw/README.md`](raw/README.md) for where each set comes from and how it
was built.

## Contributing

New questions are welcome, for any archive. Please use the pull request
template: every question needs a real source (quote and URL), what makes a
dataset a right answer, and how the answers were found.
