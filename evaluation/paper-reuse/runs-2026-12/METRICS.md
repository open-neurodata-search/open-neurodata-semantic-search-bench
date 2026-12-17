> Question text, condition text and dataset roles stay out of this file: it is published, and some dry-run papers stay in the round's pool.

# Metrics log

Every measured number from the paper-reuse runs, one row per measurement, newest last. A run that produces a metric adds a row here in the same step; nothing is overwritten. Costs are API-equivalent (Max 5x subscription, drawn from the weekly limit). The report column names the file with the details.

Kappa is Cohen's kappa. Intervals are 95%: Wilson, and a paper-cluster bootstrap (10,000 resamples, seed 0) where marked "cluster".

## Question quality (Opus 5.5 reviewer unless noted)

| date | run | what | n | value | report |
|---|---|---|---|---|---|
| 2026-12 | big/ (Opus medium, before conditions rule) | clean / invented / identifying / rule break / need real / used ok | 85 q | 20% / 67% / 28% / 21% / 91% / 98% | README.md |
| 2026-12 | big2/ (Opus medium, conditions rule) | clean / invented / identifying / rule break / need real / used ok | 94 q | 38% / 52% / 14% / 19% / 93% / 100% | README.md |
| 2026-12 | armB/ (Opus high, big2 papers) | clean / invented / identifying / rule break / need real / used ok | 91 q | 46% / 48% / 10% / 14% / 95% / 100% | README.md |
| 2026-12 | reviewv2/ (reviewer v2 on big2) | clean / invented / identifying / rule break | 94 q | 39% / 57% / 5% / 14% | reviewv2/review_v2_report.md |
| 2026-12 | reviewv2/ | invented flips v1→v2 | 94 q | 11 one way, 16 the other | reviewv2/review_v2_report.md |
| 2026-12 | harm/ (Opus, v2 flags fixed) | questions with a narrowing detail | 94 q, 30 papers | 22% (Wilson 15–32%, cluster 12–34%) | harm/harm_report.md |
| 2026-12 | harm/ | narrowing or describing the chosen dataset | 94 q | 29–30% (Wilson 21–40%, cluster 17–41%) | harm/harm_report.md |
| 2026-12 | harm/ | blanking explains a v2 flag | 182 terms | 0 blanked-only, 8 original-only, 77 nowhere | harm/ |

## Reviewer agreement

| date | comparison | input | field | n | agreement | kappa | report |
|---|---|---|---|---|---|---|---|
| 2026-12 | harm pass a vs b (Opus) | identical | harm label | 67 flags | 94% | 0.90 | harm/harm_report.md |
| 2026-12 | Opus reviewer v1 vs browser Fable 5.2 | same questions | invented | 30 q | 73% | 0.43 | rating/score_report_ratings_fable52.md |
| 2026-12 | Opus reviewer v2 vs browser Fable 5.2 | same questions | invented | 30 q | 60% | 0.29 | rating/score_report_ratings_fable52.md |
| 2026-12 | Opus reviewer v1 vs browser Fable 5.2 | same questions | clean | 30 q | 60% | 0.20 | rating/score_report_ratings_fable52.md |
| 2026-12 | browser Fable vs CLI Fable (high) | same questions, different setup | invented | 30 q | 77% | 0.38 | fablerev/compare_report.md |
| 2026-12 | browser Fable vs CLI Fable | same questions, different setup | clean / need real / keep | 30 q | 73% / 73% / 63% | 0.46 / 0.10 / 0.29 | fablerev/compare_report.md |
| 2026-12-11 | rules checker c1 vs c2 (Fable high) | identical | condition verdict | 165 cond | 98% | 0.92 | rulestest/report.md |
| 2026-12-11 | rules checker c1 vs c2 | identical | main need | 24 q | 96% | 0.78 | rulestest/report.md |
| 2026-12-11 | rules checker c1 vs c2 | identical | missing need | 24 q | 88% | −0.06 | rulestest/report.md |
| 2026-12-11 | old reviewer prompt, CLI Fable high, run a vs b | identical | invented | 30 q | 90% | 0.75 | fablerev/compare_same_input.md |
| 2026-12-11 | old reviewer prompt, run a vs b | identical | clean / keep | 30 q | 97% / 97% | 0.93 / 0.93 | fablerev/compare_same_input.md |
| 2026-12-11 | old reviewer prompt, run a vs b | identical | need real / identifying / sentence ok | 30 q | 100% / 100% / 90% | 1.00 / 1.00 / 0.37 | fablerev/compare_same_input.md |
| 2026-12-11 | rulestest2 checker v2 c1 vs c2 (Fable high) | identical | condition verdict (keep/generalise/delete) | 154 cond | 95% | 0.83 | rulestest2/report.md |
| 2026-12-11 | rulestest2 checker v2 c1 vs c2 | identical | keep vs not | 154 cond | 95% | 0.85 | rulestest2/report.md |
| 2026-12-11 | rulestest2 checker v2 c1 vs c2 | identical | main | 23 q | 100% | 1.00 | rulestest2/report.md |
| 2026-12-11 | rulestest2 checker v2 c1 vs c2 | identical | missing | 23 q | 91% | 0.62 | rulestest2/report.md |
| 2026-12-11 | rulestest2 checker v2 c1 vs c2 | identical | too_broad | 23 q | 100% | nan | rulestest2/report.md |
| 2026-12-11 | rulestest2 checker v2 c1 vs c2 | identical | own_data | 23 q | 100% | nan | rulestest2/report.md |

## Rules test (rulestest/, 29 papers, Opus medium writer, Fable high checker)

| date | what | value | report |
|---|---|---|---|
| 2026-12-11 | questions r1 / r2 | 24 / 23 | rulestest/report.md |
| 2026-12-11 | papers with no question (r1, r2; big2 same papers: 5) | 8 / 8 of 29 | rulestest/report.md |
| 2026-12-11 | conditions r1 (core/secondary; stated/necessary) | 165 (116/49; 57/108) | rulestest/report.md |
| 2026-12-11 | checker c1 verdicts keep / too_specific / delete | 144 / 10 / 11 | rulestest/report.md |
| 2026-12-11 | harm narrowing details removed (of 25) | 16 by rules in kept questions, 9 with dropped questions | rulestest/report.md |

## Rules test v2 (rulestest2/, same 29 papers, v2 prompts, Opus medium writer r1 only, Fable high checker)

| date | what | value | report |
|---|---|---|---|
| 2026-12-11 | questions before checker / final | 23 / 23 | rulestest2/report.md |
| 2026-12-11 | papers with no final question | 8 of 29 | rulestest2/report.md |
| 2026-12-11 | c1 verdicts keep / generalise / delete | 127 / 20 / 7 | rulestest2/report.md |
| 2026-12-11 | change 1: generalise verdicts / adopted in final | 20 / 20 | rulestest2/counters.json |
| 2026-12-11 | change 2: pattern hits first / after retry A / final | 2 / 0 / 0 | rulestest2/counters.json |
| 2026-12-11 | change 3: relative reasons rewritten, before checker / final | 5 / 4 | rulestest2/counters.json |
| 2026-12-11 | change 4: named_instance=yes (kept/generalised/deleted); 'or equivalent' final | 1 (1/0/0); 1 | rulestest2/counters.json |
| 2026-12-11 | change 5: missing=yes (logged only) | 3 | rulestest2/counters.json |
| 2026-12-11 | retries A / B | 2 / 17 | rulestest2/counters.json |
| 2026-12-11 | harm narrowing details (from big2) in papers that still give a question: gone / still there | 14 / 2 of 16 (one kept as stated, one brought back by a generalise verdict); 9 more went with dropped questions | read by hand from final.yaml |

## Labelling stage 1 (judge1/, 1 question, 16 datasets, per-condition judges Opus + Sonnet medium, decider Opus)

| date | what | n | value | report |
|---|---|---|---|---|
| 2026-12-11 | can't tell, condition 1 (core) | 32 answers | 0 (0%) | judge1/report.md |
| 2026-12-11 | can't tell, condition 2 (core) | 32 answers | 0 (0%) | judge1/report.md |
| 2026-12-11 | can't tell, condition 3 (core) | 32 answers | 3 (9%) | judge1/report.md |
| 2026-12-11 | can't tell, condition 4 (core) | 32 answers | 1 (3%) | judge1/report.md |
| 2026-12-11 | can't tell, condition 5 (core) | 32 answers | 0 (0%) | judge1/report.md |
| 2026-12-11 | can't tell, condition 6 (secondary) | 32 answers | 0 (0%) | judge1/report.md |
| 2026-12-11 | condition answers opus vs sonnet | 96 | 96%, kappa 0.92 | judge1/report.md |
| 2026-12-11 | labels opus vs sonnet | 16 pairs | 88%, kappa 0.67 | judge1/report.md |
| 2026-12-11 | pairs sent to decider | 16 | 3 | judge1/report.md |
| 2026-12-11 | final labels | 16 | {'partially_relevant': 1, 'unsure': 2, 'not_relevant': 12, 'relevant': 1} | judge1/report.md |
| 2026-12-11 | known item (the used dataset) | 1 | partially_relevant | judge1/report.md |
| 2026-12-11 | first-reader misses (relevant or partial, unflagged) | 16 | 0 | judge1/report.md |

## Checker v3 pass (rulestest3/, checkable-property rule, rulestest2's questions, Fable high, one pass)

| date | what | value | report |
|---|---|---|---|
| 2026-12-11 | conditions checked; keep / generalise / delete | 147; 137 / 6 / 4 | rulestest3/report.md |
| 2026-12-11 | checkable rule fired: conditions / questions / papers | 2 (1%) / 1 of 23 / 1 | rulestest3/report.md |
| 2026-12-11 | verdicts where it fired: generalise / delete / keep | 2 / 0 / 0 | rulestest3/report.md |
| 2026-12-11 | final questions | 23 | rulestest3/report.md |

## Author overlap (authors/, 29 test papers, code only)

| date | what | n | value | report |
|---|---|---|---|---|
| 2026-12-11 | author overlap (surname + first initial) between test papers and the catalogue datasets they cite, by code | 38 pairs, 28 papers | 5 pairs with overlap | authors/overlap.json |
| 2026-12-11 | of those, writer had already treated the dataset as the authors' own (not in used) | 5 | 3 | authors/overlap.json |
| 2026-12-11 | of those, dataset still in used: authors reused their own earlier shared dataset (checked by hand: they are its creators) | 5 | 2 (2 of 23 questions) | authors/overlap.json |

## Labelling stage 2 (judge2/, 5 v3 questions, 56 datasets drawn by code, judges Opus + Sonnet medium, decider Opus)

| date | what | n | value | report |
|---|---|---|---|---|
| 2026-12-11 | known items with a condition not met (either judge) | 6 used pairs | 3 | judge2/report.md |
| 2026-12-11 | known items, per used pair (judged with all conditions, no stopping, no decider; outside the 48 judged pairs) | 6 used pairs, 5 questions | relevant by both judges 3; partially relevant by both 2; judges split 1 | judge2/report.md |
| 2026-12-11 | known items partially relevant: failing condition | 2 used pairs, same question | secondary condition 3 of 3 not met, both judges, both pairs | judge2/report.md |
| 2026-12-11 | known item with split judges: failing condition | 1 used pair | core condition 2 of 6: Opus met, Sonnet not_met | judge2/report.md |
| 2026-12-11 | questions whose used datasets all came out relevant by both judges | 5 questions | 3 | judge2/report.md |
| 2026-12-11 | first readers: own-question pairs flagged (either) | 50 pairs | 34 | judge2/report.md |
| 2026-12-11 | condition answers opus vs sonnet (both answered) | 131 | 98%, kappa 0.95 | judge2/report.md |
| 2026-12-11 | can't-tell answers | 262 answers | 9 | judge2/report.md |
| 2026-12-11 | labels opus vs sonnet | 48 pairs | 96%, kappa 0.65 | judge2/report.md |
| 2026-12-11 | single judge vs final label (opus / sonnet) | 48 pairs | 98% / 98% | judge2/report.md |
| 2026-12-11 | decider used | 48 pairs | 2 | judge2/report.md |
| 2026-12-11 | partials resting only on cant_tell | 48 pairs | 0 | judge2/report.md |
| 2026-12-11 | stage 2 cost | 222 calls | $38.67 | judge2/report.md |

## v4 rules (qgen_prompts/*_v4.txt, retry_patterns_v4.txt): code patterns counted on the v3 output, before any v4 run

| date | what | n | value | report |
|---|---|---|---|---|
| 2026-12-11 | per-person pattern hits (would trigger retry A, never delete) | 143 v3 conditions | 29 | qgen_prompts/retry_patterns_v4.txt |
| 2026-12-11 | evaluative-word pattern hits | 143 conditions / 23 sentences | 1 / 2 | qgen_prompts/retry_patterns_v4.txt |
| 2026-12-11 | comparative-wording pattern hits (v2 pattern) | 143 conditions | 0 | qgen_prompts/retry_patterns_v4.txt |

## Phrasing dry run (phrase/, 5 stage-2 questions, 8 styles + 2 typo variants, Sonnet low)

Feeds: (1) headline score as mean over a fixed variant set; (2) whether the round trip certifies equivalence or needs a human-rated sample (sheet.md, 30 items, verdict hidden).

| date | what | n | value | report |
|---|---|---|---|---|
| 2026-12-11 | variants equivalent by blind round trip | 50 variants, 5 questions | 28 (56%) | phrase/report.md |
| 2026-12-11 | original v3 sentences equivalent by round trip (core conditions only) | 5 | 0 | phrase/report.md |
| 2026-12-11 | cell i1: equivalent | 5 | 0 | phrase/report.md |
| 2026-12-11 | cell k1: equivalent | 5 | 3 | phrase/report.md |
| 2026-12-11 | cell k1t: equivalent | 5 | 3 | phrase/report.md |
| 2026-12-11 | cell k2: equivalent | 5 | 2 | phrase/report.md |
| 2026-12-11 | cell k3: equivalent | 5 | 4 | phrase/report.md |
| 2026-12-11 | cell q1: equivalent | 5 | 3 | phrase/report.md |
| 2026-12-11 | cell q2: equivalent | 5 | 1 | phrase/report.md |
| 2026-12-11 | cell s1: equivalent | 5 | 5 | phrase/report.md |
| 2026-12-11 | cell s1t: equivalent | 5 | 4 | phrase/report.md |
| 2026-12-11 | cell s2: equivalent | 5 | 3 | phrase/report.md |
| 2026-12-11 | mean pairwise word overlap among a question's variants (Jaccard) | 5 questions | 0.29 | phrase/report.md |
| 2026-12-11 | phrasing dry run cost | 115 calls | $2.13 | phrase/report.md |
| 2026-12-11 | comparison v2 (reference: full condition list; equivalent = every core present, nothing outside the list; implied allowed): variants equivalent, opus medium / sonnet medium / sonnet low / first comparer re-scored | 50 variants | 34 / 35 / 33 / 28 | phrase/compare2.py |
| 2026-12-11 | same, original v3 sentences | 5 | 2 / 3 / 1 / 2 | phrase/compare2.py |
| 2026-12-11 | same, but an implied item counts as extra: opus medium / sonnet medium / sonnet low | 50 variants | 26 / 26 / 27 | phrase/compare2.py |
| 2026-12-11 | comparer agreement on the same extractions: opus medium vs sonnet medium / opus medium vs sonnet low / sonnet medium vs sonnet low | 55 items | 41 / 37 / 47 | phrase/compare2.py |
| 2026-12-11 | comparer outputs repaired (two JSON objects, the model's own correction kept), sonnet only | 165 outputs | 5 | phrase/compare2.py |
| 2026-12-11 | comparison v2 cost | 165 calls | $4.67 | phrase/compare2.py |

## v4 regeneration of two questions with conditions v4 bans (rulestest4/, before judging the hard pairs)

| date | what | n | value | report |
|---|---|---|---|---|
| 2026-12-11 | retry A pattern hits: comparative / per-person / evaluative | 2 papers | 0 / 1 / 0 | rulestest4/*/fails_A.json |
| 2026-12-11 | checker verdicts: keep / generalise / delete | 21 conditions | 17 / 4 / 0 | rulestest4/*/check_c1.raw |
| 2026-12-11 | questions dropped by checker too_broad (core-only test) | 3 questions | 1 | rulestest4/*/final.yaml |
| 2026-12-11 | final questions; core / secondary conditions | 2 questions | 9 / 4 | rulestest4/*/final.yaml |
| 2026-12-11 | conditions matching the evaluative pattern in final | 13 conditions | 0 | rulestest4/*/final.yaml |
| 2026-12-11 | cost | 7 calls | $2.11 | rulestest4/run.py |

## v4 regeneration, second run (rulestest4b/: bare magnitude secondary, no named datasets, positive kinds, level_ok)

| date | what | n | value | report |
|---|---|---|---|---|
| 2026-12-11 | retry A hits: per-person / name-like token / bare magnitude in core | 2 papers | 1 / 0 / 0 | rulestest4b/*/fails_A.json |
| 2026-12-11 | checker verdicts: keep / generalise / delete | 24 conditions | 21 / 3 / 0 | rulestest4b/*/check_c1.raw |
| 2026-12-11 | checker level_ok other than yes | 24 conditions | 2 | rulestest4b/*/check_c1.raw |
| 2026-12-11 | questions dropped by checker too_broad | 3 questions | 1 | rulestest4b/*/final.yaml |
| 2026-12-11 | final questions; core / secondary conditions | 2 questions | 11 / 6 | rulestest4b/*/final.yaml |
| 2026-12-11 | name check on v2 and v3 questions (false positives, all one disease abbreviation) | 336 texts | 4 | rulestest4/run.py |
| 2026-12-11 | cost | 6 calls | $2.28 | rulestest4/run.py |

## v4 regeneration, third run (rulestest4c/: one paper, bare magnitude words flagged anywhere in a sentence)

| date | what | n | value | report |
|---|---|---|---|---|
| 2026-12-11 | retry A hits: per-person / name-like token / bare magnitude in core / bare magnitude in sentence | 1 paper | 1 / 0 / 0 / 0 | rulestest4c/*/fails_A.json |
| 2026-12-11 | bare magnitude words in final sentences | 2 questions | 0 | rulestest4c/*/final.yaml |
| 2026-12-11 | checker verdicts: keep / generalise / delete | 21 conditions | 15 / 5 / 1 | rulestest4c/*/check_c1.raw |
| 2026-12-11 | final questions; core / secondary conditions | 2 questions | 13 / 7 | rulestest4c/*/final.yaml |
| 2026-12-11 | cost | 4 calls | $1.87 | rulestest4/run.py |
| 2026-12-11 | level check (level_ok) changed a condition's level, rulestest4b + 4c | 45 conditions | 2 | rulestest4b, rulestest4c |
| 2026-12-11 | papers dropped for a generic need (one by human rating, one by the v4 checker); of these, methods papers | 2 | 2 | rules/condition_rules.md 5.5 |

## v4 on the development papers (rulestest5/, against v3 finals)

| date | what | n | value | report |
|---|---|---|---|---|
| 2026-12-11 | questions v3 / v4 | 29 papers | 23 / 18 | rulestest5/report.md |
| 2026-12-11 | papers with a question v3 / v4 | 29 papers | 21 / 17 | rulestest5/report.md |
| 2026-12-11 | conditions per question v3 / v4 | 29 papers | 6.2 / 7.0 | rulestest5/report.md |
| 2026-12-11 | questions dropped by checker: too_broad / own_data | 29 papers | 1 / 0 | rulestest5/report.md |
| 2026-12-11 | dropped by code: question (name in sentence) / condition (name) | 29 papers | 0 / 0 | rulestest5/report.md |
| 2026-12-11 | retry A hits: comparative / per-person / evaluative / name / bare in core / bare in sentence | 29 papers | 0 / 7 / 0 / 7 / 0 / 1 | rulestest5/report.md |
| 2026-12-11 | checker verdicts keep / generalise / delete; level changed | 140 conditions | 111 / 22 / 7; 6 | rulestest5/report.md |
| 2026-12-11 | final: demoted by code / secondary in sentence / bare word in sentence / single core | 18 questions | 0 / 0 / 0 / 0 | rulestest5/report.md |
| 2026-12-11 | cost | 70 calls | $21.26 | rulestest5/report.md |
| 2026-12-11 | papers losing their question under v4: intended (no stated reason, generic method need) / over-drop (one rare trait, a diagnosis or a paradigm, counted as broad) — reading by Claude | 4 papers | 2 / 2 | rulestest5/report.md |
| 2026-12-11 | of the lost papers, methods papers | 4 papers | 2 | rulestest5/report.md |
| 2026-12-11 | retry A name-like hits that were technical terms (false positives), all resolved by writing the term out | 7 hits | 7 | rulestest5/*/fails_A.json |

## v4 rare-trait fix: rerun of the development papers without a v4 question (rulestest5b/)

| date | what | n | value | report |
|---|---|---|---|---|
| 2026-12-11 | papers given a question: over-drops restored / intended drops kept / other papers without a question that gained one | 12 papers | 2 of 2 / 2 of 2 / 0 of 8 | rulestest5b/*/final*.yaml |
| 2026-12-11 | v4 development set after the fix: questions / papers with a question | 29 papers | 20 / 19 | rulestest5, rulestest5b |
| 2026-12-11 | cost | 16 calls | $3.31 | rulestest4/run.py |

## Hard pairs, part 1: cross pairs (judge3/, used datasets of the 23 v3 questions, first readers Opus + Sonnet medium)

| date | what | n | value | report |
|---|---|---|---|---|
| 2026-12-11 | used pairs flagged by either first reader | 29 pairs | 29 | judge3/flags.json |
| 2026-12-11 | cross pairs (a question with another question's used dataset) flagged: opus / sonnet / either / both | 546 pairs | 47 / 58 / 70 / 35 | judge3/flags.json |
| 2026-12-11 | cross pairs flagged by one reader only: opus only / sonnet only | 546 pairs | 12 / 23 | judge3/flags.json |
| 2026-12-11 | first readers cost | 50 calls | $5.09 | judge3/flags.json |

## Hard pairs on the v4 questions (judge4/, 20 questions, 23 used datasets, first readers Opus + Sonnet medium)

| date | what | n | value | report |
|---|---|---|---|---|
| 2026-12-11 | used pairs flagged by either first reader | 26 pairs | 26 | judge4/out/first_*.json |
| 2026-12-11 | cross pairs flagged: both / opus only / sonnet only / either | 434 pairs | 10 / 7 / 25 / 42 | judge4/out/first_*.json |
| 2026-12-11 | questions with a flagged cross pair | 20 questions | 15 | judge4/out/first_*.json |
| 2026-12-11 | first readers cost | 46 calls | $4.67 | judge4/out/first_*.json |
| 2026-12-13 | flagged cross pairs judged: relevant / partially relevant / unsure / not relevant | 42 pairs | 2 / 1 / 1 / 38 | judge4/claude_result.json |
| 2026-12-13 | Opus and Sonnet judges agree on the label | 42 pairs | 42 | judge4/claude_result.json |
| 2026-12-13 | conditions answered by both judges, same answer | 102 | 100 | judge4/claude_result.json |
| 2026-12-13 | decider calls | 42 pairs | 0 | judge4/claude_result.json |
| 2026-12-13 | pairs not labelled not relevant, by first readers: both / one only | 4 pairs | 4 / 0 | judge4/claude_result.json |
| 2026-12-13 | pairs flagged by one reader only that were labelled not relevant | 32 pairs | 32 | judge4/claude_result.json |
| 2026-12-13 | cost per judge call: Opus / Sonnet | 42 / 42 calls | $0.59 / $0.25 | judge4/out/judge_*.json |
| 2026-12-13 | judges cost | 84 calls | $35.49 | judge4/out/judge_*.json |
| 2026-12-13 | cross pairs flagged: same modality / other modality | 294 / 140 pairs | 41 / 1 | judge4/out/first_*.json |
| 2026-12-13 | stage-2 random same-modality draws flagged by either reader | 25 pairs | 11 | judge2/result.json |
| 2026-12-13 | judge cost per call, pairs labelled not relevant: Opus / Sonnet | 38 pairs | $0.54 / $0.23 | judge4/out/judge_*.json |
| 2026-12-13 | judge cost per call, other pairs: Opus / Sonnet | 4 pairs | $1.07 / $0.51 | judge4/out/judge_*.json |
| 2026-12-13 | not-relevant pairs by the shown core condition that failed: 1 / 2 / 3 | 38 pairs | 10 / 24 / 4 | judge4/claude_result.json |
| 2026-12-13 | Codex single review (made 2026-12-11, before the Claude judges ran) against the Claude label | 38 pairs | 38 same | judge4/compare_codex.py |
| 2026-12-13 | Codex reviews citing a source outside the dataset files | 38 pairs | 2 | judge4/compare_codex.py |

## Pooling dry run: first reader with core conditions (pooldry/, 25 needs x 74 cards, effort medium)

| date | what | n | value | report |
|---|---|---|---|---|
| 2026-12-13 | used pairs flagged: opus+sonnet / opus / sonnet / haiku / sonnet+haiku / opus+haiku | 32 pairs | 32 / 32 / 28 / 31 / 32 / 32 | pooldry/compare.json |
| 2026-12-13 | judged relevant, partially relevant or unsure, flagged: opus+sonnet / opus / sonnet / haiku | 7 pairs | 7 / 7 / 6 / 7 | pooldry/compare.json |
| 2026-12-13 | judged not relevant, still flagged: opus+sonnet / opus / sonnet / haiku (old sentence-only readers: 77) | 83 pairs | 23 / 16 / 19 / 26 | pooldry/compare.json |
| 2026-12-13 | same-modality non-used pairs flagged, pairs with old flags: old readers / new opus+sonnet / new opus / new opus+haiku | 414 pairs | 80 / 30 / 23 / 63 | pooldry/compare.json |
| 2026-12-13 | same-modality non-used pairs flagged, all: opus+sonnet / opus / sonnet / haiku / sonnet+haiku / opus+haiku | 1017 pairs | 78 / 49 / 69 / 148 / 172 / 153 | pooldry/compare.json |
| 2026-12-13 | sonnet's missed used pairs: from one question | 4 pairs | 4 | pooldry/compare.json |
| 2026-12-13 | cost per card: opus / sonnet / haiku | 74 cards | $0.124 / $0.062 / $0.006 | pooldry/out/core_*.json |
| 2026-12-13 | cost | 222 calls | $14.22 | pooldry/out/core_*.json |
| 2026-12-13 | stage-2 random same-modality draws flagged by new opus+sonnet / old readers | 25 pairs | 6 / 11 | pooldry/compare.json |
| 2026-12-13 | Sonnet judge, prompt caching on vs off (judge4), same 8 pairs: cost off / on | 8 calls | $2.97 / $1.34 | pooldry/cachetest/out |
| 2026-12-13 | Sonnet judge, caching on, same label as the cache-off call | 8 pairs | 8 | pooldry/cachetest/out |
| 2026-12-13 | judge input tokens per call, caching off: Opus / Sonnet | 42 / 42 calls | 141682 / 118711 | judge4/out/judge_*.json |

## Cost

| date | run | calls | cost |
|---|---|---|---|
| 2026-12 | reviewv2/ (+ pilot) | | $6.57 + $1.10 |
| 2026-12 | harm/ | 60 | $8.80 |
| 2026-12 | fablerev/ run a | 22 | $7.30 |
| 2026-12-11 | rulestest/ | 102 | $22.07 |
| 2026-12-11 | fablerev/ run b (same input as run a) | 22 | $7.21 |
| 2026-12-11 | rulestest2/ | 90 | $23.45 |
| 2026-12-11 | judge1/ stage 1 | 66 | $11.62 |
| 2026-12-11 | rulestest3/ checker v3 pass | 28 | $10.37 |
| 2026-12-11 | judge2/ stage 2 (known items, first readers, judges, decider) | 222 | $38.67 |
| 2026-12-11 | phrase/ phrasing dry run | 115 | $2.13 |
| 2026-12-11 | phrase/ comparison v2, three arms | 165 | $4.67 |
| 2026-12-11 | judge3/ cross-pair first readers | 50 | $5.09 |
| 2026-12-11 | rulestest4/ v4 regeneration, 2 papers | 7 | $2.11 |
| 2026-12-11 | rulestest4b/ v4 regeneration, second run, 2 papers | 6 | $2.28 |
| 2026-12-11 | rulestest4c/ v4 regeneration, third run, 1 paper | 4 | $1.87 |
| 2026-12-11 | rulestest5/ v4 on the 29 development papers | 70 | $21.26 |
| 2026-12-11 | judge4/ first readers on the v4 questions | 46 | $4.67 |
| 2026-12-13 | judge4/ judges on the 42 flagged cross pairs (three runs: usage limit, budget cap) | 84 | $35.49 |
| 2026-12-13 | pooldry/ first readers with core conditions, 3 models | 222 | $14.22 |
| 2026-12-13 | pooldry/cachetest/ Sonnet judges with caching | 8 | $1.34 |
| 2026-12-11 | rulestest5b/ v4 rare-trait fix, 12 papers | 16 | $3.31 |

## Card build on GitHub Actions with the OpenNeuro GitHub mirror (cards-ci 1b3ab05, run 49108053632, 2026-12-13)
| measure | value |
|---|---|
| mirror check: pinned commit present (random 6 + 4 newest) | 9/10 (ds009191 mirror empty) |
| local test, files from git / secs: ds002723, ds004009, ds007056 | 160/2.7, 472/12.6, 865/31.9 |
| part 2: datasets, files ok, from git, failed, job minutes | 42, 14677, 14656, 0, 2 |
| run 49106817082 (no mirror), first part finished after (min) | 6 |

## Card build on GitHub Actions, complete (cards-ci 5af3f60, run 49334689544, 2026-12-14)

| measure | value |
|---|---|
| cause of the failure of part 14 in run 49108053632 | ds008192: 1,310 motion-capture .csv files under sourcedata/, each under the 10 MB limit, 8.3 GB together; `NA` values make their columns count as text (156,561 rows kept from one 6.4 MB file) |
| fix | spreadsheets whose names differ only in sub-/ses- labels and digits form a group; a group over 50 MB becomes placeholders (ds008192: 3 groups, 1,310 files skipped, 1,378 spreadsheets kept, 50 MB) |
| parts reused from run 49108053632 / built again | 47 / 1 (part 14, 7 min) |
| cards | 1,975 of 1,975 catalogue datasets |
| cards kept per part | each part's artifact holds its cards; a failed part no longer loses the others' |
| merge of the 48 tables | 5 min |
| not checked | whether a reused part holds a spreadsheet group over 50 MB that built without trouble |

## Depth-100 pooling: BM25 run and pool (pool100/, 20 v4 questions, 1,975 cards, 2026-12-14)

| date | what | n | value | report |
|---|---|---|---|---|
| 2026-12-14 | BM25 (Anserini 2.4.0 SearchCollection, defaults k1 0.9, b 0.4), rank of the used datasets: top 1 / top 10 / 11 to 100 / not in the top 100 | 26 used pairs | 5 / 11 / 8 / 7 | pool100/runs/bm25.jsonl |
| 2026-12-14 | pool from BM25 alone, used datasets left out: pairs / datasets | 20 questions | 1,981 / 776 | pool100/pool.json |
| 2026-12-14 | pairs / datasets in band 1 (ranks 1 to 10), bands 1 to 2, bands 1 to 3 | | 189 / 143, 387 / 257, 585 / 351 | pool100/pool.json |
| 2026-12-14 | band 1 pairs already judged in judge4 | 189 pairs | 4 | judge4/claude_result.json |

## Known-item check on the v4 questions (judge4/ --known, 20 questions, 26 used pairs, Opus + Sonnet medium, all conditions, no stopping, caching on)

| date | what | n | value | report |
|---|---|---|---|---|
| 2026-12-14 | used pairs with every condition met by both judges | 26 used pairs | 13 (one more: Opus all met, Sonnet's output unparsable) | judge4/known_result.json |
| 2026-12-14 | used pairs with a condition not met or can't tell (either judge) | 26 used pairs | 12, in 8 of 20 questions | judge4/known_result.json |
| 2026-12-14 | labels Opus: relevant / partially relevant / unsure / not relevant | 26 | 15 / 2 / 5 / 4 | judge4/known_result.json |
| 2026-12-14 | labels Sonnet: relevant / partially relevant / unsure / not relevant | 26 | 13 / 3 / 9 (1 of them unparsable) / 1 | judge4/known_result.json |
| 2026-12-14 | same label by both judges | 26 | 21 | judge4/known_result.json |
| 2026-12-14 | condition answers, same by both judges | 170 conditions | 153 (9 of the 17 others are the unparsable output) | judge4/known_result.json |
| 2026-12-14 | not met by both judges | 26 used pairs | 1 pair (3 conditions: behavioural measure and stimulus files are outside the dataset) | judge4/known_result.json |
| 2026-12-14 | can't tell on a brain-coverage condition (image files are not fetched) | 5 used pairs, 3 questions | 5 | judge4/known_result.json |
| 2026-12-14 | cost per call: Opus / Sonnet | 26 / 26 calls | $0.28 / $0.12 | judge4/out/known_*.json |
| 2026-12-14 | cost | 52 calls | $10.44 | judge4/out/known_*.json |

## Checker v5 on the v4 questions (rulestest6/, stricter checkable rule, Fable high, checker only, one pass)

| date | what | n | value | report |
|---|---|---|---|---|
| 2026-12-14 | papers / conditions checked | | 19 / 136 | rulestest6/report.md |
| 2026-12-14 | conditions a used dataset did not clearly meet in the known-item check: flagged uncheckable / generalise or delete | 17 conditions | 8 / 9 | rulestest6/report.md |
| 2026-12-14 | of these, the ones no dataset's files could show (brain coverage 3, matched groups 3, same scanner 1, genres evoking emotions 1): flagged | 8 conditions | 8 | rulestest6/rows.json |
| 2026-12-14 | of these, the ones a file could show but the used dataset does not (word list and timings, narration, diagnostic system, chronic stage, attention measure, stimulus files, shared stimuli): flagged | 9 conditions | 0 (1 generalised for another reason) | rulestest6/rows.json |
| 2026-12-14 | conditions every used dataset met: flagged uncheckable / generalise or delete | 119 conditions | 0 / 4 | rulestest6/report.md |
| 2026-12-14 | questions with a failing condition in the known-item check whose failing conditions are all removed or reworded by v5 | 8 questions | 3 | rulestest6/rows.json |
| 2026-12-14 | cost | 19 calls | $9.07 | rulestest6/out |

### v5 edits applied to three questions (rulestest6/apply.py, 2026-12-14)

One writer call per paper (Opus medium, caching off, `qgen_prompts/task_a_rules_v5.txt`), then the quote check and the render by code. Cost $0.45.

| question | change | conditions before | after |
|---|---|---|---|
| PMC10526135 q1 | the three matched-groups conditions became "recorded" conditions for the same three variables (secondary) | 7 | 7 |
| PMC10933283 q1 | core condition on whole-brain coverage removed | 5 | 4 |
| PMC12272199 q1 | secondary condition on brain coverage removed | 8 | 7 |

No other condition changed, no quote failed, the three sentences and the used datasets are the same, so the BM25 run and `pool100/pool.json` stay valid. `pool100/run.py` reads `rulestest6/<paper>/final.yaml` where it exists. Known-item check of the reworded PMC10526135 q1 on its used dataset (`rulestest6/known.py`, judge prompt v2, $0.21): Opus and Sonnet answer met on all 7 conditions, label relevant.

### Decisions on the questions whose own dataset fails a condition (2026-12-15)

Rule: a condition that the question's own used dataset does not show goes out. Decisions in `rulestest6/manual_verdicts.json`, applied by `rulestest6/apply.py` (one writer call per paper, $0.65).

| question | removed | conditions before | after | sentence changed |
|---|---|---|---|---|
| PMC10471501 q1 | the diagnostic-system condition; the same-scanner condition (its recorded form fails too: two of three used datasets record no scanner) | 7 | 5 | yes |
| PMC11995574 q1 | whole-brain coverage (v5 checker); chronic stage (the used dataset records no illness stage or duration) | 8 | 6 | yes |
| PMC13009207 q1 | attention measure for the movie runs; movie files; task images | 7 | 4 | yes |

- PMC9708069 q1 kept as is (one judge of two answered can't tell on one secondary condition).
- PMC10160115 q1 open. The file tree of its used dataset on GitHub (OpenNeuroDatasets, HEAD, 5,241 entries) holds face annotation files only under `stimuli/`: no word list, no word timings. It is no gap in our fetch.
- Three sentences changed, so BM25 ran again on the 20 questions and the pool was rebuilt. Old run and pool kept in `pool100/v4_1214/`. New pool: 1,980 pairs, 771 datasets; band 1: 189 pairs, 144 datasets, of which 9 pairs and 5 datasets are new. Only the three edited questions have a different ranking.
- PMC10160115 q1 decided later on 2026-12-15: kept as a broad question. Removed: word list, word timings, genres and emotions, narration (8 conditions to 4, $0.16). Left: 1 core and 3 secondary conditions. Reason: no artificial inclusion or exclusion criteria; many people search for just fMRI and movie. BM25 and the pool were rebuilt once more (previous state in `pool100/v5_1215a/`).

### Band 1 of the pool judged (pool100/, 2026-12-15)

Files of the 143 band 1 datasets fetched (`cards_run/`), ds004212 built without two files that return HTTP 404 at the source (`ALLOW_FAILED`). Questions: the 20 questions with the edits of `rulestest6/` (7 edited). Judge prompt: `judge3/judge_conditions_v2.txt` (silence is not met). Run started by `pool100/chain_band1.sh`; 15 minutes.

| | |
|---|---|
| pairs (BM25 ranks 1-10, used datasets left out) | 190 |
| calls | Sonnet 190, Opus 40, decider 5 |
| cost | $31.23 (Sonnet $18.52, Opus $11.39, decider $1.31); $0.164 per pair |
| relevant | 19 |
| partially relevant | 18 |
| unsure | 0 |
| not relevant | 153 |

- Sonnet alone called 150 pairs not relevant; Opus judged the other 40 and gave the same label as Sonnet on 35.
- 10 of the 20 questions have a relevant dataset in BM25's top 10 besides their own; 13 have a relevant or partially relevant one. 10 used datasets sit in the top 10.
- No question has more than 4 relevant datasets in the top 10. The broad movie question (PMC10160115 q1) has 2 relevant and 8 partially relevant: none not relevant.
- Per question: `pool100/result_band1.json` (`analyze_band1.py`), local only.

### Second opinion on Sonnet's rejections in band 1 (pool100/sample_check.py, 2026-12-15)

Opus judged a seeded random 30 of the 150 band 1 pairs that Sonnet alone had called not relevant, with the same prompt and tools. Cost $6.45.

- Opus: not relevant 29, relevant 1.
- The one difference (PMC11540040 q1 with one pool dataset): the README presents a healthy volunteer cohort that excludes mental illness; Sonnet answered from the card without a lookup. Opus read the SCID-5 table and found participants with current diagnoses in several categories. Open whether those participants have scans; the eligibility table marks exclusions for mental health.
- 1 of 30 is 3% (95% interval about 0.1% to 17%). Scaled to the 150 rejections: about 5 missed datasets, next to the 37 found.

### Judge prompt v3 tested and not adopted (pool100/sample_check_v3.py, 2026-12-15)

`judge3/judge_conditions_v3.txt` adds one sentence to v2: the README's summary does not settle not_met; look at the tables that record the condition first. Sonnet reran with it on the same 30 pairs. Cost $3.05.

- Labels: not relevant 30 of 30. The pair Opus called relevant (PMC11540040 q1 with one pool dataset) stayed not relevant; Sonnet again answered it in one turn, from the README.
- Calls without any lookup: 13 of 30 with v3, 14 of 30 with v2. Mean cost per call $0.102 against $0.100.
- The sentence changes nothing measurable. `pool100/run.py` stays on v2. In band 1 Sonnet answered 76 of 190 calls without a lookup, Opus 5 of 70.

### Code check pilot (codecheck/, 2026-12-15)

Analysis code as a second witness for the questions. 5 development papers drawn by seed from the 12 with a question and a GitHub link. Stages: clone and pin (`repos.py`), classify the repository (Sonnet), code summary blind to the question (Opus), code checker per condition, run twice (Opus). Read-only tool on the one repository, nothing run. Cost $3.59. Report: `codecheck/report.md` (local only).

| | |
|---|---|
| repositories linked by the 5 papers | 8 |
| gone from GitHub | 1 |
| classified tool | 3 |
| classified analysis | 4 |
| conditions checked (6 question-repository pairs) | 34 |
| supported | 14 |
| contradicted | 0 |
| not in code | 20 |
| same verdict in both runs | 31 of 34 |
| quotes not found in the named file | 0 (checker and summary, 106 summary demands) |
| demands the question lacks (run a) | 19 |

My reading of the outputs:
- Stage 1 was wrong on 2 of 7 repositories. One "analysis" repository belongs to another paper, from which this paper took a validation dataset (all 4 conditions came back not in code, its 3 "missing demands" are noise). One "tool" repository holds the paper's own scripts in a subfolder, so that paper dropped out.
- All 3 true analysis repositories start from derived data (contrast maps, connectivity matrices, single-trial estimates). Conditions about raw data, events timing and preprocessing can therefore never be supported or contradicted: 16 of the 20 "not in code".
- On the 3 true repositories, 14 of 30 conditions are supported, each with a code line.
- No contradiction occurred, so the pilot says nothing yet on whether the checker finds real ones.
- Of the 19 missing demands most are derived products (template space, masks, atlas, motion estimates) and no dataset properties. Three could be conditions: separate conditioning, extinction and recall phases (PMC10933283); several sessions per participant (PMC9708069 q1); several sites with a site label (PMC11995574, a property of the pooled collection more than of one dataset).
- 2 of 5 papers ended with no usable repository (one gone, one tool only).

### Code check, version 2 (codecheck/run2.py, 2026-12-15)

Three fixes over the pilot: stage 1 judges folders (kinds analysis, mixed, tool, other, with `analysis_paths`); the checker separates "step absent" from "unsettled" and leaves derived products out of the missing demands. All 12 development papers with a question and a GitHub link. Cap $10; spent $10.83 (the cap is tested before a call, calls in flight finish). 3 repositories stopped at the cap: PMC12736484, PMC13009207, PMC13582014. Report: `codecheck/report_v2.md`.

| | |
|---|---|
| repositories linked by the 12 papers | 22 |
| gone from GitHub | 2 |
| tool or other | 8 |
| analysis or mixed | 12 (9 finished, 3 stopped at the cap) |
| conditions checked (11 question-repository pairs) | 77 |
| supported | 45 |
| contradicted | 0 |
| step absent | 25 |
| unsettled | 7 |
| same verdict in both runs | 67 of 77 |
| quotes not found in the named file | 0 (239 summary demands, all checker quotes) |
| demands the question lacks (run a) | 27 |

My reading:
- Stage 1: the repository with paper scripts in a subfolder is now "mixed" and went through (PMC12137808). The repository of another paper is still called "analysis" (PMC10933283, cocoanlab). New doubtful case: the GLMsingle toolbox counted as "mixed" for its example scripts.
- Still no contradiction in 77 conditions. Where a step is in the repository, the code backs the condition: 45 supported against 7 unsettled.
- The missing demands are fewer and closer to dataset properties. Candidates worth a look: healthy controls beside the patients (PMC11540040); acquisition site per participant (PMC10471501, PMC11995574); separate conditioning, extinction and recall phases (PMC10933283); several sessions per participant and at least three repetitions per image (PMC9708069 q1); demographic covariates (PMC11675173).
- One finding touches a condition: the code of PMC11995574 also classifies unmedicated first-episode patients and reads illness duration, while the question asks for medicated patients (test "stated", so the checker may not call it contradicted).

### Code check: all 12 papers finished, and the planted-condition test (codecheck/plant.py, 2026-12-15)

Version 2 complete on the 12 papers (`report_v2.md`), total cost $12.43: 93 conditions over 14 question-repository pairs; supported 54, contradicted 0, step absent 31, unsettled 8; same verdict in both runs 81 of 93; no quote missing (315 summary demands).

Planted-condition test: does the checker call a false condition contradicted? 13 pairs (the repository of another paper left out). A planter (Opus, no tools) wrote 2 false conditions per pair from the code summary, each tied to a code line; they went into the question at seeded positions; the checker judged all conditions once, not told about the plants. Cost $4.28. `plant_report.md`.

| | planted (26) | real, same calls (89) |
|---|---|---|
| contradicted | 22 | 0 |
| supported | 0 | 53 |
| step absent | 3 | 24 |
| unsettled | 1 | 12 |

- Detection 22 of 26 (85%), false alarms 0 of 89. Every plant line and every one of the 22 checker quotes exists in the code.
- The 4 misses: 3 plants ask for something no step of the code uses (two diagnostic groups, a second session, a follow-up visit); the checker answered "step absent" where the definition says contradicted (the analysis ran without it). 1 plant (speech stimuli where the code has five music genres) came back unsettled.
- Reading: the zero contradictions on the real conditions come from the questions, not from a checker that cannot say contradicted.
- Cost of the code check today: pilot $3.59, version 2 $12.43, plant test $4.28.

### Note on the v5 prompts (2026-12-15)

One example phrase in `qgen_prompts/task_a_rules_v5.txt` and `check_rules_v5.txt` was reworded after the checker test above: the example of a relation taken on trust read like a condition of a development question and now says "two groups recorded on one device". Nothing else in the prompts changed.
