# Code of round 2026-12b

Prompts and code of steps 1 and 3 of [`PROTOCOL-2026-12b.md`](../../PROTOCOL-2026-12b.md), as run on the builder's computer. They need local
files that stay closed until the reveal (questions, blanked papers, labels), so they do not run from here.

| File | What it does |
|---|---|
| `conditions/check_support.py`, `finish_step1.py`, `third_vote.py` | Does the paper support each condition? Sonnet and Opus, then Fable on the disputed ones |
| `conditions/check_levels.py`, `levels_vote.py` | Need or wish? Opus, then Fable on the disputed ones; the limit of 4 conditions |
| `conditions/reasons.py` | One file with every condition, its level, the votes and the reason |
| `sentences/write_sentences.py` | Writes each sentence from its conditions; a second model checks it |
| `sentences/*.json` | Made-up conditions and sentences the prompts were tested on |

The made-up papers for the checks in `conditions/` follow at the reveal, so that nothing in them can be compared with the questions.
