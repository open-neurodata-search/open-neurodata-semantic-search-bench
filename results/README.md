# Results

One folder per engine version. Each holds the run file(s) and the summary
`evaluation/score.py score RUN --out DIR` wrote, with its receipt. Check any of
them with

    python3 evaluation/score.py verify DIR/<set>.summary.json DIR/<set>.jsonl

The scorer moved from `tools/score.py` to `evaluation/score.py` on 2026-12-08,
which changed one line (where the sets are). Receipts written before that name
the old scorer's hash, so `verify` notes that the scorer differs; the scores
themselves must still match.

| Engine | Set | recall@100 | P@10 | nDCG@10 | Note |
|---|---|---|---|---|---|
| BIDS-Eye 5221a86 (2026-12-04) | openneuro-demand-2026-11 | 0.584 | 0.668 | 0.756 | development set: BIDS-Eye was tuned on it, so this is not a fair comparison |
