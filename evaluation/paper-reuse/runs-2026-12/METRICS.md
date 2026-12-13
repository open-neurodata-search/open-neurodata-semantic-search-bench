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

## v4 rules (qgen/*_v4.txt, retry_patterns_v4.txt): code patterns counted on the v3 output, before any v4 run

| date | what | n | value | report |
|---|---|---|---|---|
| 2026-12-11 | per-person pattern hits (would trigger retry A, never delete) | 143 v3 conditions | 29 | qgen/retry_patterns_v4.txt |
| 2026-12-11 | evaluative-word pattern hits | 143 conditions / 23 sentences | 1 / 2 | qgen/retry_patterns_v4.txt |
| 2026-12-11 | comparative-wording pattern hits (v2 pattern) | 143 conditions | 0 | qgen/retry_patterns_v4.txt |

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
