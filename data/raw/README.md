# Raw question sets

Sets in the form they were contributed, before conversion to `../sets/`.
Corrections go to `../sets/`; the raw files stay as the record.

The two sets below were contributed by the BIDS-Eye team and copied from
[paul188/BIDS-Eye](https://github.com/paul188/BIDS-Eye), changed only by a
canary line (or a `canary` key / first line in JSON files) at the top. Paths
named in their comments (for example `docs/research/...`) refer to that
repository. `evaluation/convert_raw.py` converts them into `data/sets/`.

## openneuro/demand-2026-11

`requests.yaml`: 70 requests, collected 2026-11-14. 44 forum posts (NeuroStars,
Stack Exchange, MNE forum, GitHub), 12 requests for a search feature, 14
dataset-selection rules from papers. Each has the quote, its URL, a search
question in the asker's words, and the kinds of constraint it carries.

Source: [BIDS-Eye `benchmarks/demand/` at commit 9701b196](https://github.com/paul188/BIDS-Eye/tree/9701b1962bca26baa0476e432cd044982241a9f5/benchmarks/demand).
Answer files from `benchmarks/demand/gold/` at the same commit: `requests_gold.yaml`,
`requests_truth.json`, `judgments.jsonl`, `corrections.jsonl` (from `pipeline/`),
and its README as `gold_README.md` (the method).

Search changes in BIDS-Eye were tuned on these questions, so use this set for
development, not as an unbiased test set.

## openneuro/ephys-2026-12

`questions.yaml`: 44 EEG, MEG and iEEG questions, collected 2026-12-03 and
frozen before any search engine ran on them. Collected by agents with no
access to BIDS-Eye. Every quote was checked word for word against the source
page. Overlap with the demand set was removed.

Source: [BIDS-Eye `benchmarks/ephys_gold/` at commit 5c9b66ba](https://github.com/paul188/BIDS-Eye/tree/5c9b66bacb00c94f8624e52e844e57cce15cf735/benchmarks/ephys_gold)
(the judge instructions and intermediate files are there). Answer files from `benchmarks/ephys_gold/` at the same commit: `criteria.yaml`,
`labels.jsonl`, `catalogue.json` (from `read/`), and its `README.md` (rules and
method). Judge instructions and intermediate files stay in BIDS-Eye.

It was first published as a public test set. BIDS-Eye was later tuned on these
questions, so it is now a development set, not an unbiased test set. A new
test set, made after BIDS-Eye was frozen, will follow.
