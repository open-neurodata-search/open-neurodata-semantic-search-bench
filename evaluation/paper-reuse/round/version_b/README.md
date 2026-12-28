# Code of round 2026-12b

Prompts and code of steps 1 and 3 of [`PROTOCOL-2026-12b.md`](../../PROTOCOL-2026-12b.md), as run on the builder's computer. They need local
files that stay closed until the reveal (questions, blanked papers, labels), so they do not run from here.

| File | What it does |
|---|---|
| `conditions/check_support.py`, `finish_step1.py`, `third_vote.py` | Does the paper support each condition? Sonnet and Opus, then Fable on the disputed ones |
| `conditions/check_levels.py`, `levels_vote.py` | Need or wish? Opus, then Fable on the disputed ones; the limit of 4 conditions |
| `conditions/reasons.py` | One file with every condition, its level, the votes and the reason |
| `conditions/split_vote.py`, `finalize_parts.py`, `count_rejudge.py` | Step 1c: Fable on the open splits; the final conditions; how many pairs are judged again |
| `sentences/write_sentences.py` | Writes each sentence from its conditions; a second model checks it |
| `sentences/rewrite.py` | Version 6: writes the 71 changed sentences again |
| `conditions/reuse_answers.py`, `read_reasons.py` | Version 8: labels for the single conditions from stored answers and from the judges' written reasons |
| `conditions/build_top10.py`, `top10-main.age` | Step 6: the sealed list of the 3,318 results in the top 10 of the five main runs that have no label yet, for the stage `listed` |
| `top10-live.age` | Step 6: the sealed list of 1,324 more results, made by the same script: 1,320 in the top 10 of Scigantic and NEMAR, and 4 that enter a top 10 once the 7 datasets of version 12 are left out |
| `top10-rest.age` | Step 6: the sealed list of 141 results that both lists above lack. They enter a top 10 only when results that are not scored (outside the catalogue or withdrawn) are left out first, as the scorer does. The script and the check before digest 2b now count this way |
| `random_sample.py`, `random.age` | Version 14: draws 4,000 of the pairs nobody judged, and calculates precision and recall down to rank 100 with them; the sealed list |
| `digest-pieces.txt`, `top10-pieces.age` | Version 16: checksums of the run `embedding-pieces` and its needs, and the sealed list of the 831 results in its top 10 that have no label yet, for the stage `listed` |
| `conditions/build_rejudge.py` | Version 8: the sealed list `rejudge.age` for the stage `listed` of `round-labels`. `rejudge-kept.age` is the same list, and says which run keeps which files |
| `question_groups.py` | Version 8: which questions are linked by paper or dataset, and which sentences are nearly the same |
| `keywords/write_keywords.py` | Step 4: one keyword query per sentence; a second model checks it |
| `keywords/write_filters.py` | Version 9: turns each keyword query into a request to OpenNeuro's search with its filters; a second model checks it |
| `make_set.py`, `analyse.py` | Version 10: digests 1b and 2b, and the analysis of step 7. Tested in `tests/test_version_b.py` |
| `late.txt` | Version 12: the 7 datasets newer than the first pin of BIDS-Eye, left out for every engine |
| `run_engine_b.sh`, `openneuro_engine.py`, `openneuro_search/` | Version 10: one run per engine with the right input; the local copy of OpenNeuro's search |
| `open_questions.sh` | The questions for `.github/workflows/round-engines-b.yml`: 20 made-up ones to try it, or the sealed set of digest 1b |
| `digest-1b.txt`, `digest-1b.age` | Step 5: the hashes that fix the 188 questions and every engine's input, and the same set sealed until the reveal. Neurobagel's filters are a file of their own, sha256 `b83e4268679cbbc37a3dc494155a171bd6e0e1c30a9e7174df8d09c248f67eb4` |
| `digest-2b.txt`, `digest-2b.age` | Step 6: the hashes that fix the 11,503 labels, the two other label sets and the ten runs, and the same files sealed until the reveal |
| `neurobagel/` | Version 10: local copy of its index, and the step from a sentence to its filters. Version 11: `compare.py`, the comparison with the main runs |
| `keywords/*.json`, `conditions/test_reasons.json` | Made-up sentences, queries, requests and reasons the prompts were tested on |
| `sentences/*.json` | Made-up conditions and sentences the prompts were tested on |

The made-up papers for the checks in `conditions/` follow at the reveal, so that nothing in them can be compared with the questions.

`conditions/split.py` and `conditions/check_parts.py`, the prompts of step 1c, and their made-up tests also follow at the reveal, because examples in them resemble
conditions of the round. Their hashes are in [`closed_files.sha256`](closed_files.sha256).
