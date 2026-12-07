# Raw question sets

The files here are copied unchanged from the repository they were built in,
[paul188/BIDS-Eye](https://github.com/paul188/BIDS-Eye). Paths named in
their comments (for example `docs/research/...`) refer to that repository.
They will be converted to a common format later. The raw copies stay as the
record of what was collected.

## openneuro/demand-2026-11

`requests.yaml`: 70 requests, collected 2026-11-14. 44 forum posts (NeuroStars,
Stack Exchange, MNE forum, GitHub), 12 requests for a search feature, 14
dataset-selection rules from papers. Each has the quote, its URL, a search
question in the asker's words, and the kinds of constraint it carries.

Source: BIDS-Eye `benchmarks/demand/requests.yaml` at commit 9701b196.
Answer labels and method: BIDS-Eye `benchmarks/demand/gold/`.

Search changes in BIDS-Eye were tuned on these questions, so use this set for
development, not as an unbiased test set.

## openneuro/ephys-2026-12

`questions.yaml`: 44 EEG, MEG and iEEG questions, collected 2026-12-03 and
frozen before any search engine ran on them. Collected by agents with no
access to BIDS-Eye. Every quote was checked word for word against the source
page. Overlap with the demand set was removed.

Source: BIDS-Eye `benchmarks/ephys_gold/questions.yaml` at commit 5c9b66ba
(branch `ephys-gold`). Rules, answer labels and method: BIDS-Eye
`benchmarks/ephys_gold/`.

No engine has been tuned on this set. It is the held-out test set.
