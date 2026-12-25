"""Neurobagel next to the main runs (protocol 2026-12b, step 7, version 11). Fixed before anyone has seen a match of a real question.

    compare.py BUNDLE FILTERS.jsonl INDEX.json OUT_DIR [--sample LABELS.jsonl]

BUNDLE is the one of analyse.py. FILTERS and INDEX are the files of write_neurobagel.py and index.py; it stops before any score if a hash doesn't fit.
OUT_DIR gets report.json and report.md, and sample.jsonl if the rule below asks for it. These are scores: sealed until the reveal. Printed: counts only.

Whole catalogue  nDCG@10 on all questions. Every engine is scored on the whole catalogue without the datasets of late.txt, as in the headline.
                 Neurobagel doesn't rank, so its score is the mean over all orders of its matches: mean gain of the matches times the discounts of the first 10 places.
                 No match, or no filter for the question: 0.
Missing labels   Its matches were not pooled, so it gets two scores: `low` counts a match without a label as not relevant, `high` leaves it out, as for the other engines. `high` is no upper bound.
                 Per score: Neurobagel against each main run, Holm's correction over the 5 pairs. If the two scores differ in who is ahead in any pair, 3 matches without a label per question,
                 drawn by SEED, are judged (sample.jsonl), and the score `sampled` decides: the mean gain of the 3 stands for all matches without a label.
                 The new labels count for every engine in that table and nowhere else.
Shared datasets  The same scores on the datasets that both the catalogue and Neurobagel's index hold. A question without a right answer among them is left out for every engine.
Same number      On the shared datasets and the questions with a match: Neurobagel and one run, both cut to the shorter of their two lists. Share of the results that are relevant,
                 share of the known relevant datasets found, share of the results without a label. For Neurobagel the mean over all orders.
"""
import argparse, json, statistics, sys
from dataclasses import replace
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]
import analyse, index  # analyse puts round/ and evaluation/ on the path
import label, rescore, reveal, score
NAME, K, DRAWN = "Neurobagel", reveal.K, 3
FILTERS_SHA = "b83e4268679cbbc37a3dc494155a171bd6e0e1c30a9e7174df8d09c248f67eb4"      # in round/version_b/README.md since digest 1b
INDEX_SHA = "2a0ec127061e6a0430d833e4d84bcd3a9ce26b04cc51fe4c7b29e46886cdc84a"        # index.py build at index.COMMIT
SEED = FILTERS_SHA
gain = lambda l: score.GAIN.get(l, 0)
key = " ".join


def matches(filters, datasets, catalogue):
    """{question: its matches in the catalogue}; none for a question without a filter."""
    gone = {f"openneuro:{d}" for d in label.withdrawn()}
    return {r["question"]: {f"openneuro:{d}" for d in index.search(r["request"], datasets)} & catalogue - gone if r["request"] else set() for r in filters}


def expected(gains_sum, n, q):
    """nDCG@10 averaged over all orders of n matches whose gains add up to gains_sum."""
    ideal = sorted(filter(None, map(gain, q.labels.values())), reverse=True)
    if not ideal: return None
    return min(1.0, gains_sum / n * score.dcg([1] * min(K, n)) / score.dcg(ideal[:K])) if n else 0.0


def draw(q, found):
    return label.draw([(q.id, reveal.bare(d)) for d in found if d not in q.labels], DRAWN, SEED, key=key)


def scores(qs, found, how, sample=None):
    """{question: Neurobagel's score}. how: low, high or sampled."""
    out = {}
    for q in qs.questions.values():
        if not q.scored: continue
        M = found[q.id]; total, n = sum(gain(q.labels.get(d)) for d in M), len(M)
        if how == "high": n = sum(q.labels.get(d) in score.JUDGED for d in M)
        if how == "sampled" and (S := draw(q, M)): total += sum(d not in q.labels for d in M) * statistics.mean(gain(sample[p]) for p in S)
        judged = q if how != "sampled" else with_sample(q, sample)
        if (x := expected(total, n, judged)) is not None: out[q.id] = x
    return out


def with_sample(q, sample):
    return replace(q, labels={**{f"openneuro:{d}": l for (i, d), l in sample.items() if i == q.id}, **q.labels})


def table(qs, runs, linked, found, how, sample=None):
    mine = replace(qs, questions={i: with_sample(q, sample) for i, q in qs.questions.items()}) if how == "sampled" else qs
    of = analyse.per_question(mine, runs, {}); nb = scores(qs, found, how, sample); pick = lambda r: r and {k: r[k] for k in ("mean", "ci95", "questions")}
    diff = {n: rescore.by_paper({q: nb[q] - x for q, x in v.items() if q in nb}, linked) for n, v in of.items()}
    for n, p in rescore.holm({n: d["p"] for n, d in diff.items() if d}).items(): diff[n]["p_holm"] = p
    return {"runs": {n: pick(rescore.by_paper(v, linked)) for n, v in ((NAME, nb), *of.items())}, "neurobagel_minus": diff,
            "ahead": {n: {1: NAME, -1: n, 0: "no clear difference"}[analyse.ahead(d)] for n, d in diff.items()}}


def same_number(qs, runs, found):
    """Per run: both lists cut to the length of the shorter one, means over the questions where both have a result."""
    out = {}
    for name, run in runs.items():
        rows, shorter = [], 0
        for q in qs.questions.values():
            M = found[q.id]; R = [d for d in dict.fromkeys(run.get((qs.id, q.id), [])) if d in qs.catalogue]; n = min(len(M), len(R))
            if not q.scored or not n: continue
            shorter += len(R) < len(M); rel = q.with_label("relevant"); T = set(R[:n]); no = lambda D: sum(q.labels.get(d) not in score.JUDGED for d in D)
            rows.append([(len(M & rel) / len(M), len(T & rel) / n), (len(M & rel) / len(M) * n / len(rel), len(T & rel) / len(rel)) if rel else None, (no(M) / len(M), no(T) / n)])
        mean = lambda i: {who: round(statistics.mean(x), 4) for who, x in zip((NAME, name), zip(*[r[i] for r in rows if r[i]]))}
        out[name] = {"questions": len(rows), "cut_to_the_run": shorter, "relevant": mean(0), "known_relevant_found": mean(1), "without_label": mean(2)}
    return out


def compare(qs, runs, info, filters, datasets, sample=None):
    qs = analyse.without(qs, analyse.late()); runs = {n: runs[n] for n in analyse.MAIN}; linked = {q: i["linked"] for q, i in info.items()}; found = matches(filters, datasets, qs.catalogue)
    near = score.within_index(qs, {f"openneuro:{d}" for d in datasets}); M = [m for m in found.values() if m]
    pairs = [p for q in qs.questions.values() for p in draw(q, found[q.id])]
    if sample is not None and set(sample) != set(pairs): sys.exit("stopped: the sample is not the pairs the seed draws")
    hows = ("low", "high") + (("sampled",) if sample is not None else ())
    whole = {h: table(qs, runs, linked, found, h, sample) for h in hows}; agree = whole["low"]["ahead"] == whole["high"]["ahead"]
    out = {"questions": len(qs.questions), "every_need_as_filter": sum(not r["not_expressed"] for r in filters), "no_filter": sum(not r["request"] for r in filters),
           "no_match": sum(bool(r["request"]) and not found[r["question"]] for r in filters), "median_matches": statistics.median(map(len, M)) if M else 0,
           "matches_without_label": round(sum(d not in qs.questions[q].labels for q, m in found.items() for d in m) / max(1, sum(map(len, M))), 4),
           "whole_catalogue": whole, "low_and_high_agree": agree, "conclusion": whole["low"]["ahead"] if agree else whole["sampled"]["ahead"] if sample is not None else None,
           "shared": {"datasets": len(near.catalogue), "scores": {h: table(near, runs, linked, found, h, sample) for h in ("low", "high")}, "same_number": same_number(near, runs, found)}}
    return out, [] if agree or sample is not None else pairs


def markdown(o):
    f = lambda d: f"{d['mean']:.3f} | {d['ci95'][0]:.3f} to {d['ci95'][1]:.3f}" if d else "- | -"
    L = [f"# Neurobagel next to the main runs\n\nFilters set by a model, applied to a copy of its public index. {o['questions']} questions; every need put as a filter in {o['every_need_as_filter']}, "
         f"no filter in {o['no_filter']} and no match in {o['no_match']} (both score 0). Median number of matches, where there are any: {o['median_matches']:g}. Matches without a label: {o['matches_without_label']:.0%}.\n",
         "Ahead: " + ("; ".join(f"against {n}: {a}" for n, a in o["conclusion"].items()) if o["conclusion"] else "open until the sample is judged") + "."]
    for title, T in (("Whole catalogue", o["whole_catalogue"]), (f"Only the {o['shared']['datasets']} datasets Neurobagel also holds", o["shared"]["scores"])):
        for h, t in T.items():
            L += [f"\n## {title}, {h}\n\n| Run | nDCG@10 | 95% interval | Neurobagel minus run | 95% interval | p, corrected | Ahead |\n|---|---|---|---|---|---|---|",
                  *(f"| {n} | {f(r)} | " + ("| | | |" if n == NAME else f"{f(d := t['neurobagel_minus'][n])} | {d['p_holm'] if d else '-'} | {t['ahead'][n]} |") for n, r in t["runs"].items())]
    L += ["\n## Same number of results, shared datasets\n\nEach cell: Neurobagel / run.\n\n| Run | Questions | Relevant | Known relevant found | Without a label |\n|---|---|---|---|---|"]
    two = lambda d: " / ".join(f"{x:.3f}" for x in d.values())
    L += [f"| {n} | {r['questions']} | {two(r['relevant'])} | {two(r['known_relevant_found'])} | {two(r['without_label'])} |" for n, r in o["shared"]["same_number"].items()]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for x in ("bundle", "filters", "index", "out"): ap.add_argument(x, type=Path)
    ap.add_argument("--sample", type=Path); a = ap.parse_args(argv); b = a.bundle; rd = lambda p: [json.loads(l) for l in open(p) if l.strip()]
    for p, h in ((a.filters, FILTERS_SHA), (a.index, INDEX_SHA)):
        if score.sha256(p.read_bytes()) != h: sys.exit(f"stopped: {p.name} is not the file that was fixed")
    runs = {r.stem: score.read_run(r) for r in reveal.check(b)}; qs = score.load_sets(b / "two" / "sets")[analyse.ID]; info = json.loads((b / "two" / "info.json").read_text()); filters = rd(a.filters)
    if set(analyse.MAIN) - set(runs) or not set(info) == set(qs.questions) == {r["question"] for r in filters} or len(filters) != len(info): sys.exit("stopped: runs or questions are not the expected ones")
    sample = {(r["question"], r["dataset"]): r["label"] for r in rd(a.sample)} if a.sample else None
    o, ask = compare(qs, runs, info, filters, json.loads(a.index.read_text())["datasets"], sample)
    a.out.mkdir(parents=True); (a.out / "report.json").write_text(json.dumps(o, indent=1)); (a.out / "report.md").write_text(markdown(o))
    if ask: (a.out / "sample.jsonl").write_text("".join(json.dumps({"question": q, "dataset": d}) + "\n" for q, d in ask))
    print(f"{o['questions']} questions, {len(analyse.MAIN)} main runs compared")


if __name__ == "__main__": main()
