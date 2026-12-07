# Results

One folder per engine version. Each holds the run file(s) and the summary
`tools/score.py score RUN --out DIR` wrote, with its receipt. Check any of
them with

    python3 tools/score.py verify DIR/<set>.summary.json DIR/<set>.jsonl

| Engine | Set | recall@100 | P@10 | nDCG@10 | Note |
|---|---|---|---|---|---|
| BIDS-Eye 5221a86 (2026-12-04) | openneuro-demand-2026-11 | 0.584 | 0.668 | 0.756 | development set: BIDS-Eye was tuned on it, so this is not a fair comparison |
