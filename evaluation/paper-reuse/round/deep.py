"""Recall@100 corrected for relevant datasets below the pooled top 10 (exploratory, README.md, Recall below the pool).

Only top-10 results are judged in the round, so recall@100 there is the recall of the datasets known to be relevant. Here
a random sample of the unjudged results at ranks 11 to 100 is judged like the pool, and its hits are scaled up.

Usage:
    deep.py draw     QUESTIONS CATALOGUE.tsv PAIRS.json --runs RUN.jsonl... --labels LABELS.jsonl... --sizes 11-20:300,21-30:200 --seed S [--done LABELS.jsonl...]
    deep.py estimate QUESTIONS CATALOGUE.tsv OUT.json   --runs RUN.jsonl... --labels LABELS.jsonl... --sizes ... --seed S --deep LABELS.jsonl...

--labels: every label made before the draw (known-item check, pool, depth check), the same files both times. A pair's stratum is its
best rank over the runs. In each stratum the pairs without a label are put in the seed's order and the first n are drawn, so
a larger sample holds the smaller one. --done: labels an earlier run of this draw made, unfinished or with smaller sizes; these pairs
are not judged again. Both commands stop if those labels hold a pair twice or one that was not drawn: they are then of another draw.

estimate: for each run, over all questions together, (relevant datasets in its first 100) / (relevant datasets in any run's
first 100, or used). A labelled pair counts once, a drawn one N/n times (N pairs in its stratum, n drawn). Unsure counts as not
relevant, also where a judge's model refused the pair three times (decided_by refused, counted per stratum). Two 95% intervals:
`these_questions` resamples the drawn pairs within strata; `by_paper` resamples the papers. It stops if a drawn pair has no label.
It gives scores per engine: run it only when the round's scores may be computed.
"""
import argparse
import json
import random
import sys
from collections import Counter

import label

DEPTH = 100
GRADES = {"relevant": ("relevant",), "relevant_or_partial": ("relevant", "partially_relevant")}


def sizes(text):
    """[(first rank, last rank, pairs to draw)] of '11-20:300,21-30:200'."""
    out = []
    for part in text.split(","):
        ranks, n = part.split(":")
        lo, hi = map(int, ranks.split("-"))
        out.append((lo, hi, int(n)))
    if any(lo > hi or n < 1 for lo, hi, n in out) or any(a[1] >= b[0] for a, b in zip(out, out[1:])) or out[-1][1] > DEPTH:
        sys.exit("--sizes: strata in order, without overlap, at most to rank 100, each with at least one pair")
    return out


def results(runs, ids, cat):
    """({pair: best rank}, {pair: runs that hold it in their first 100}, questions any run answered)."""
    best, held, asked, gone = {}, {}, set(), label.withdrawn()
    for e, run in enumerate(runs):
        for r in label.load(run):
            if r["question"] not in ids:
                continue
            asked.add(r["question"])
            for n, d in enumerate(list(dict.fromkeys(r["ranking"]))[:DEPTH], 1):
                k = (r["question"], d.split(":")[-1])
                if k[1] in cat and k[1] not in gone:
                    best[k] = min(n, best.get(k, n))
                    held.setdefault(k, set()).add(e)
    return best, held, asked


def drawn(best, have, strata, seed):
    """[(pairs in the stratum without a label, the drawn ones)]."""
    out = []
    for lo, hi, n in strata:
        pop = [k for k, r in best.items() if lo <= r <= hi and k not in have]
        out.append((len(pop), label.draw(pop, n, seed + "deep", key=" ".join)))
    return out


def made(paths, strata):
    """The labels of this draw. Stops if they are of another one, whose weights would be wrong."""
    gone = label.withdrawn()
    rows = [r for p in paths or [] for r in label.load(p) if r["dataset"] not in gone]
    out = {(r["question"], r["dataset"]): r for r in rows}
    if len(out) < len(rows):
        sys.exit(f"{len(rows) - len(out)} pairs are labelled twice")
    if other := len(set(out) - {k for _, some in strata for k in some}):
        sys.exit(f"{other} labelled pairs are not in this draw: sizes, seed, runs or earlier labels differ")
    return out


def setup(a):
    qs = {q["id"]: q for q in label.load(a.questions)}
    cat, have = label.catalogue(a.catalogue), label.labelled(a.labels)
    best, held, asked = results(a.runs, set(qs), cat)
    return qs, cat, have, held, asked, drawn(best, have, sizes(a.sizes), a.seed)


def cmd_draw(a):
    *_, strata = setup(a)
    done = made(a.done, strata)
    pairs = sorted(k for _, some in strata for k in some if k not in done)
    json.dump(pairs, open(a.out, "w"))
    print(f"{sum(len(s) for _, s in strata)} pairs drawn, {len(pairs)} without a label;",
          ", ".join(f"ranks {lo}-{hi}: {len(s)} of {n}" for (lo, hi, _), (n, s) in zip(sizes(a.sizes), strata)))


def ratio(items, times, e):
    """Recall of run e over items [(pair, weight, runs)], each counted times(index, pair) times."""
    top = all_ = 0.0
    for i, (k, w, who) in enumerate(items):
        t = w * times(i, k)
        all_ += t
        top += t if e in who else 0
    return top / all_ if all_ else None


def interval(values):
    v = sorted(x for x in values if x is not None)
    return [round(v[int(p * (len(v) - 1))], 4) for p in (.025, .975)] if v else None


def cmd_estimate(a):
    qs, cat, have, held, asked, strata = setup(a)
    deep, gone, rng = made(a.deep, strata), label.withdrawn(), random.Random(a.seed)
    missing = sum(k not in deep for _, some in strata for k in some)
    if missing:
        sys.exit(f"{missing} drawn pairs have no label: the sample is not finished")
    used = {(q, d) for q in asked for d in qs[q]["used"] if d in cat and d not in gone}
    papers = sorted({qs[q]["paper"] for q in asked})
    out = {"questions": len(asked), "papers": len(papers), "strata": [
        {"ranks": f"{lo}-{hi}", "unjudged": n, "drawn": len(s), **Counter(deep[k]["label"] for k in s),
         "refused": sum(deep[k]["decided_by"] == "refused" for k in s)}
        for (lo, hi, _), (n, s) in zip(sizes(a.sizes), strata)]}
    # the drawn pairs of a stratum, hits or not, are resampled together; labelled pairs are certain
    picks = [[rng.choices(range(len(s)), k=len(s)) for _ in range(a.resamples)] for _, s in strata]
    chosen = [Counter(rng.choices(papers, k=len(papers))) for _ in range(a.resamples)]
    for name, good in GRADES.items():
        sure = used | {k for k, r in have.items() if r["label"] in good and k[0] in asked and k[1] not in gone and k in held}
        known = [(k, 1.0, held.get(k, set())) for k in sorted(sure)]
        hits = [(k, n / len(s), held[k], (j, i)) for j, (n, s) in enumerate(strata) for i, k in enumerate(s) if deep[k]["label"] in good]
        items = known + [h[:3] for h in hits]
        rep = out[name] = {"known": len(known), "found_in_the_sample": len(hits), "estimated_missed": round(sum(h[1] for h in hits), 1), "runs": {}}
        here = []
        for b in range(a.resamples):
            c = [Counter(p[b]) for p in picks]
            here.append([1] * len(known) + [c[j][i] for *_, (j, i) in hits])
        for e, run in enumerate(a.runs):
            rep["runs"][run.split("/")[-1].removesuffix(".jsonl")] = {
                "recall_of_known": round(ratio(known, lambda i, k: 1, e), 4),
                "recall_corrected": round(ratio(items, lambda i, k: 1, e), 4),
                "these_questions": interval(ratio(items, lambda i, k: t[i], e) for t in here),
                "by_paper": interval(ratio(items, lambda i, k: c[qs[k[0]]["paper"]], e) for c in chosen)}
    json.dump(out, open(a.out, "w"), indent=1)
    print(f"written: {len(asked)} questions, {sum(len(s) for _, s in strata)} drawn pairs")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for cmd in ("draw", "estimate"):
        s = sub.add_parser(cmd)
        for x in ("questions", "catalogue", "out"):
            s.add_argument(x)
        s.add_argument("--runs", nargs="+", required=True); s.add_argument("--labels", nargs="+", required=True)
        s.add_argument("--sizes", required=True); s.add_argument("--seed", required=True)
        if cmd == "draw":
            s.add_argument("--done", nargs="*")
        else:
            s.add_argument("--deep", nargs="+", required=True); s.add_argument("--resamples", type=int, default=2000)
    a = ap.parse_args()
    globals()[f"cmd_{a.cmd}"](a)
