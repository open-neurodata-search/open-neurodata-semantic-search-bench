# Protocol

Rules that every set and every published result in this repository follows.
A bench can have its own protocol with more steps, for example
[paper reuse](evaluation/paper-reuse/PROTOCOL.md). It adds to these rules,
and where it is stricter, it applies. Where a set or run departs from them,
the departure is written in its `set.yaml` or result folder under
`deviations`, with date and reason.

The people who maintain this benchmark also build search engines that are
scored on it (see [MAINTAINERS.md](MAINTAINERS.md)). This protocol cannot
remove that conflict. It fixes each step in advance and says what is
recorded, so anyone can see where a choice was made and check it.

## 1. Questions

1. **Origin.** Each question records where it came from: a real request
   (quote, source URL or "site search, quote withheld"), a paper, an expert,
   or other.
2. **Wording.** The `question` field is the text every engine receives. It
   is written, or reworded from the request, before any engine output for
   that question has been seen. Who wrote it is recorded.
3. **Freeze.** A set is frozen at a recorded time (`questions_frozen`, UTC).
   After that, questions are not edited: a wrong question is marked
   `scored: false` with a reason, and a new question gets a new id.

## 2. Independence

An engine version is **independent** of a question when the version was
finished (its commit or release time) before anyone working on that engine
saw the question. Only independent pairs go into a `use: test` score.

- Each result folder states the engine version, its finish time, and for
  each set whether it is independent, and why.
- When an engine's team looks at a question (to debug it, tune on it, or
  read its labels), the set's `exposure` list records the engine, the date
  and the questions. From then on, later versions of that engine are not
  independent of those questions.
- A set is `use: development` for an engine once that engine is tuned on
  it.

## 3. Answer rules and labels

1. `relevant_if` and `partially_if` are written before any engine output for
   the question is seen. After freeze they change only through a correction
   pull request (see [CONTRIBUTING.md](CONTRIBUTING.md)), never to fit a run.
2. Labels cover a named catalogue snapshot. A dataset outside it counts
   neither way.
3. Judges, human or model, label blind to each other and to which engine
   returned a dataset, or whether any did. Disagreements go to a deciding
   pass. The models, prompts and what the judges saw are kept, and the
   agreement between judges is reported.
4. **Facts from an engine.** When labels rest on facts extracted by one of
   the scored engines (for example its database of participant diagnoses),
   `set.yaml` says so, since an error there helps that engine. A sample of
   those labels is checked against the archive's own records, and the error
   rate is reported.
5. **Pooling.** Before scores are published, datasets that the engines
   returned and nobody has labelled are judged the same way, down to a depth
   the set states. This only adds labels; it never changes one. Datasets
   still unlabelled count neither way, and the scorer reports how many each
   run returned.

## 4. Running engines

1. **Same input.** Every engine receives the `question` field as written.
   No engine gets a version tuned to it.
2. **Settings** are the defaults a user would get, unless the engine's
   documentation recommends others for this kind of search. The adapter
   (how the question is sent, the settings, how returned ids are mapped to
   `archive:id`) is public, in the result folder or linked from its
   `run.yaml`.
3. **Records.** For every question: the time it was sent, the request, the
   full raw response, and the engine version. A failed request is sent
   again, never recorded as an empty answer. At least the top 100 results
   are kept where the engine returns them.
4. **Repeats.** On a public set, an engine whose answers vary between runs
   (one that calls a language model) is run 3 times, and the mean and the
   spread are reported. On a hidden set, each engine version gets each
   question once, since every send shows the question to the engine's
   operator.
5. **Hidden questions** are sent in their `question` wording only, never
   with quotes, rules or labels.

## 5. Scoring and publishing

1. Scores come only from [`evaluation/score.py`](evaluation/score.py), with
   its receipt.
2. Headline metrics: nDCG@10, recall@100 (capped as the scorer does) and
   P@10. Each comparison reports paired bootstrap 95% intervals for the
   difference between engines (questions resampled, 10,000 draws) and the
   per-question table.
3. A result folder holds the run files, the scorer's summaries with
   receipts, a `run.yaml` (engine, version and finish time, settings,
   adapter, dates sent, independence per set, repeats) and any
   `deviations`.
4. A result from an engine whose team maintains this benchmark is
   published the same way as anyone else's, and its table row says so.
