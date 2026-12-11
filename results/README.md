# Results

One folder per engine version. Each holds the run file(s) and the summary
`evaluation/score.py score RUN --out DIR` wrote, with its receipt. Check any of
them with

    python3 evaluation/score.py verify DIR/<set>.summary.json DIR/<set>.jsonl

The scorer moved from `tools/score.py` to `evaluation/score.py` on 2026-12-08,
which changed one line (where the sets are). Receipts written before that name
the old scorer's hash, so `verify` notes that the scorer differs; the scores
themselves must still match.

Since 2026-12-09 recall@100 is capped: relevant datasets found in the top 100,
divided by the number relevant or 100, whichever is smaller (as in BEIR).
Before, a question with more than 100 relevant datasets could not reach 1.
The summaries below were rescored with the capped scorer (BIDS-Eye
5221a86 on the demand set: recall 0.584 → 0.735, lenient 0.459 → 0.612;
P@10, nDCG@10 and AP did not change). The uncapped value stays in the per-question table as
`recall_uncapped`.

Since 2026-12-10 the scorer reports nDCG@10, recall@100, Q-measure,
rank-biased precision with its residual and `used`@10, each with a 95%
bootstrap interval; P@10 and average precision were dropped
([protocol](../evaluation/paper-reuse/PROTOCOL.md#scoring)). The summary below
was rescored; nDCG@10 and recall did not change.

| Engine | Set | nDCG@10 | recall@100 | Q | RBP (+ residual) | Note |
|---|---|---|---|---|---|---|
| BIDS-Eye 5221a86 (2026-12-04) | openneuro-demand-2026-11 | 0.756 [0.68–0.83] | 0.735 [0.65–0.81] | 0.546 [0.46–0.63] | 0.610 (+0.252) | development set: BIDS-Eye was tuned on it, so this is not a fair comparison |
