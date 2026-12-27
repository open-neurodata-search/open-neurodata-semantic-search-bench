"""Precision and recall down to rank 100, from every judged pair and a random sample of the pairs nobody judged (round 2026-12b).

    random_sample.py draw     QUESTIONS.jsonl CATALOGUE.tsv PAIRS.json --runs RUN... --extra RUN... --judged FILE... --sizes A,B,C,D,E,F --seed S
    random_sample.py estimate QUESTIONS.jsonl CATALOGUE.tsv OUT.json   (the same options, plus) --labels LABELS.jsonl... --sample LABELS.jsonl...

Judged pairs are no random choice: an engine had ranked them high, so more of them are relevant. They count as they are, once each. Every other pair of
a question and a scored dataset (in the catalogue, not withdrawn, not in late.txt) is in one of six strata, and from each a fixed number is drawn at random:
best rank over --runs of 11-20, 21-30, 31-50, 51-100; returned only by an --extra run; returned by none. A drawn pair stands for N/n pairs of its
stratum (N unjudged, n drawn), which gives an unbiased count of relevant pairs, also of those no engine found. The pairs are put in the seed's order, so
a larger sample holds the smaller one. QUESTIONS: id, paper, used. --judged: pairs judged before the draw, as labels or as lists of pairs.

estimate, for k = 10, 20, 50, 100 and over all questions together: precision = relevant results in the first k / results in the first k, and
recall = relevant results in the first k / all relevant pairs. Used datasets are relevant; unsure and refused count as not relevant. 95% intervals: `sampling`
draws the sample again within strata, `by_paper` draws papers. It gives scores per engine: only after digest 2b.
"""
import argparse, json, random, sys
from collections import Counter
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE.parent)]
import label
EDGE = (20, 30, 50, 100); STRATA = ("11-20", "21-30", "31-50", "51-100", "extra runs only", "never returned"); KS = (10, 20, 50, 100)
GOOD = {"relevant": ("relevant",), "relevant_or_partial": ("relevant", "partially_relevant")}


def ranks(path, ids, cat):
    """{pair: rank among the scored datasets}, the first 100."""
    out = {}
    for r in label.load(path):
        if r["question"] in ids:
            for n, d in enumerate([d for d in dict.fromkeys(x.split(":")[-1] for x in r["ranking"]) if d in cat][:100], 1): out[r["question"], d] = n
    return out


def setup(a):
    qs = {q["id"]: q for q in label.load(a.questions)}; cat = label.catalogue(a.catalogue) - label.withdrawn() - label.catalogue(a.late or HERE / "late.txt")
    runs = {Path(x).stem if Path(x).stem != "openneuro-paper-reuse-2026-12b" else Path(x).parent.name: ranks(x, qs, cat) for x in a.runs}
    extra = {k for x in a.extra for k in ranks(x, qs, cat)}; judged = {(q, d) for q in qs for d in qs[q]["used"]}
    for f in a.judged: judged |= {tuple(p) for p in json.load(open(f))} if f.endswith(".json") else {(r["question"], r["dataset"]) for r in label.load(f)}
    best = {}
    for r in runs.values():
        for k, n in r.items(): best[k] = min(n, best.get(k, n))
    pop = [[] for _ in STRATA]
    for q in sorted(qs):
        for d in sorted(cat):
            k = (q, d)
            if k in judged: continue
            if best.get(k, 99) <= 10: sys.exit("a result in a top 10 is not judged: judge those first")
            pop[next(i for i, e in enumerate(EDGE) if best[k] <= e) if k in best else 4 if k in extra else 5].append(k)
    sizes = [int(x) for x in a.sizes.split(",")]
    if len(sizes) != len(STRATA) or any(n < 1 and p for n, p in zip(sizes, pop)): sys.exit("--sizes: six numbers, each at least 1")
    return qs, cat, runs, pop, [label.draw(p, min(n, len(p)), a.seed + "random" + s, key=" ".join) for p, n, s in zip(pop, sizes, STRATA)]


def cmd_draw(a):
    _, _, _, pop, drawn = setup(a); pairs = sorted(k for s in drawn for k in s); json.dump(pairs, open(a.out, "w"))
    print(len(pairs), "pairs drawn;", ", ".join(f"{s}: {len(d)} of {len(p)}" for s, p, d in zip(STRATA, pop, drawn)))


def interval(v):
    v = sorted(x for x in v if x is not None); return [round(v[int(p * (len(v) - 1))], 4) for p in (.025, .975)] if v else None


def cmd_estimate(a):
    qs, cat, runs, pop, drawn = setup(a); rng = random.Random(a.seed); used = {(q, d) for q in qs for d in qs[q]["used"] if d in cat}
    key = lambda r: (r["question"], r["dataset"]); old = {key(r): r["label"] for f in a.labels for r in label.load(f)}; new = {key(r): r["label"] for f in a.sample for r in label.load(f)}
    if set(new) != {k for s in drawn for k in s}: sys.exit("the labels are not those of this draw, or it is not finished")
    papers = sorted({q["paper"] for q in qs.values()}); B = a.resamples; out = {"strata": [{"stratum": s, "unjudged": len(p), "drawn": len(d), **Counter(new[k] for k in d)} for s, p, d in zip(STRATA, pop, drawn)]}
    again = [[Counter(rng.choices(range(len(d)), k=len(d))) if d else Counter() for d in drawn] for _ in range(B)]; pick = [Counter(rng.choices(papers, k=len(papers))) for _ in range(B)]
    for name, good in GOOD.items():
        sure = used | {k for k, l in old.items() if l in good and k[0] in qs and k[1] in cat}
        hits = [(k, len(p) / len(d), i, j) for i, (p, d) in enumerate(zip(pop, drawn)) for j, k in enumerate(d) if new[k] in good]
        by = lambda ks: Counter(qs[k[0]]["paper"] for k in ks)
        def values(keep, size):
            """The relevant pairs `keep` lets through and all relevant pairs, as estimated, then with the sample and with the papers drawn again."""
            s, h, all_ = [k for k in sure if keep(k)], [x for x in hits if keep(x[0])], by(size); sp, tp = by(s), by(sure)
            def share(den): return lambda t, p: (sum(n * p(x) for x, n in sp.items()) + sum(w * t(i, j) * p(qs[k[0]]["paper"]) for k, w, i, j in h)) / d if (d := den(t, p)) else None
            total = lambda t, p: sum(n * p(x) for x, n in tp.items()) + sum(w * t(i, j) * p(qs[k[0]]["paper"]) for k, w, i, j in hits)
            one = lambda *_: 1; res = {}
            for what, den in (("precision", lambda t, p: sum(n * p(x) for x, n in all_.items())), ("recall", total)):
                f = share(den); v = f(one, one)
                res[what] = {"value": None if v is None else round(v, 4), "sampling": interval(f(lambda i, j, c=c: c[i][j], one) for c in again), "by_paper": interval(f(one, lambda x, c=c: c[x]) for c in pick)}
            return res
        out[name] = {"judged_relevant": len(sure), "estimated_not_judged": round(sum(h[1] for h in hits), 1), "found_in_the_sample": len(hits),
                     "runs": {e: {f"@{k}": values(lambda x, r=r, k=k: r.get(x, 999) <= k, [x for x, n in r.items() if n <= k]) for k in KS} for e, r in runs.items()}}
    json.dump(out, open(a.out, "w"), indent=1); print("written:", sum(map(len, drawn)), "drawn pairs,", len(runs), "runs")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest="cmd", required=True)
    for cmd in ("draw", "estimate"):
        s = sub.add_parser(cmd); [s.add_argument(x) for x in ("questions", "catalogue", "out")]; [s.add_argument(f"--{x}", nargs="+", required=True) for x in ("runs", "extra", "judged")]
        s.add_argument("--sizes", required=True); s.add_argument("--seed", required=True); s.add_argument("--late")
        if cmd == "estimate": s.add_argument("--labels", nargs="+", required=True); s.add_argument("--sample", nargs="+", required=True); s.add_argument("--resamples", type=int, default=2000)
    a = ap.parse_args(); globals()[f"cmd_{a.cmd}"](a)
