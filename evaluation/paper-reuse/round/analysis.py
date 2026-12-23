"""Totals over the round's labels, for planning the checks in EXPLORATORY.md. Workflow round-analysis runs it in public.

Usage: analysis.py judges|relevant|depth|recall QUESTIONS CATALOGUE.tsv --pool LABELS.jsonl [--known LABELS.jsonl...] [--runs RUN.jsonl...] [--cards DIR]

It prints totals only: no question, no dataset, no single label, and nothing per engine, so no score can be read from it.

judges    how the judges behave: does the decider side with the judge of its own model, or with the answer shown as A; which judge
          gives the higher label; do labels change with the length of the card. Needs --cards.
relevant  how many relevant datasets a question has.
depth     simulated error of the number of missed datasets at ranks 11 to 20: all pairs of n questions, or as many pairs drawn from all.
recall    simulated error of recall@100 as deep.py estimates it, by number of sampled pairs. The widest over the engines, without
          naming one. Needs --runs and --known.

depth and recall rest on ASSUMED shares of relevant pairs below rank 10 (YIELD, SHARES); the depth check replaces the guess.
"""
import argparse
import hashlib
import math
import os
import random
import statistics
from collections import Counter

import deep
import label

GOOD = ("relevant", "partially_relevant")
RANK = {"not_relevant": 0, "unsure": 1, "partially_relevant": 2, "relevant": 3}
YIELD = (0.1, 0.25, 0.5)            # datasets found per question at ranks 11 to 20, relative to its top 10
STRATA = ((11, 20), (21, 30), (31, 50), (51, 100))
SHARES = {"low": (.01, .005, .003, .001), "middle": (.025, .015, .008, .004), "high": (.05, .03, .02, .01)}
BUDGETS = (848, 1500, 2500, 4000)
SEED = 0


def sign_test(k, n):
    """Two-sided exact test of k out of n against one half, as text."""
    p = min(1.0, sum(math.comb(n, i) for i in range(n + 1) if math.comb(n, i) <= math.comb(n, k)) / 2 ** n) if n else 1.0
    return f"p={p:.3f}" if p >= .001 else "p<0.001"


def middle(values):
    """The 2.5% and 97.5% points."""
    v = sorted(values)
    return v[int(.025 * len(v))], v[int(.975 * len(v))]


def cmd_judges(a, qs, cat, pool):
    rows = list(pool.values())
    print(f"{len(rows)} pairs. Decided by: {dict(Counter(r['decided_by'] for r in rows))}. Labels: {dict(Counter(r['label'] for r in rows))}")
    side, shown = Counter(), Counter()
    for r in rows:
        if r["decided_by"] == "decider":
            first, second = r["judges"]
            who = "first" if r["label"] == first else "second" if r["label"] == second else "neither"
            side[who] += 1
            second_is_a = hashlib.sha256(f"{r['question']}.{r['dataset']}".encode()).digest()[0] % 2     # as label.py shows them
            if who != "neither":
                shown["A" if (who == "second") == bool(second_is_a) else "B"] += 1
    print(f"Decider's label equals the label of judge: {dict(side)}, {sign_test(side['first'], side['first'] + side['second'])}")
    print(f"Decider's label equals the answer shown as: {dict(shown)}, {sign_test(shown['A'], shown['A'] + shown['B'])}")
    both = [r["judges"] for r in rows if len(r["judges"]) == 2]
    high = Counter("same" if x == y else "second higher" if RANK[y] > RANK[x] else "first higher" for x, y in both)
    print(f"Pairs both judged, by who gave the higher label: {dict(high)}, {sign_test(high['first higher'], high['first higher'] + high['second higher'])}")
    size = {d: os.path.getsize(f"{a.cards}/{d}.md") for d in {d for _, d in pool}}
    order = sorted(rows, key=lambda r: (size[r["dataset"]], r["dataset"], r["question"]))
    for n in range(4):
        part = order[len(order) * n // 4:len(order) * (n + 1) // 4]
        print(f"Cards by length, quarter {n + 1}: {100 * sum(r['label'] in GOOD for r in part) / max(1, len(part)):.1f}% relevant or partially relevant")


def cmd_relevant(a, qs, cat, pool):
    ids = sorted({q for q, _ in pool})
    count = {g: Counter(q for (q, d), r in pool.items() if r["label"] == g and d not in qs[q]["used"]) for g in GOOD}
    used = {q: len(qs[q]["used"]) for q in ids}
    papers = Counter(Counter(qs[q]["paper"] for q in ids).values())
    print(f"{len(ids)} questions from {sum(papers.values())} papers; papers by number of questions: {dict(sorted(papers.items()))}")
    for name, v in (("used", [used[q] for q in ids]), ("relevant, with used", [used[q] + count[GOOD[0]][q] for q in ids]),
                    ("relevant or partially, with used", [used[q] + count[GOOD[0]][q] + count[GOOD[1]][q] for q in ids])):
        print(f"{name}: mean {sum(v) / len(v):.1f}, median {statistics.median(v)}, most {max(v)}; questions with 1: {sum(x == 1 for x in v)}, "
              f"2 to 4: {sum(2 <= x <= 4 for x in v)}, 5 to 9: {sum(5 <= x <= 9 for x in v)}, 10 or more: {sum(x >= 10 for x in v)}")


def poisson(rng, mean):
    k, p, t = 0, math.exp(-mean), rng.random()
    total = p
    while t > total and k < 500:
        k += 1
        p *= mean / k
        total += p
    return k


def cmd_depth(a, qs, cat, pool):
    rng, hits = random.Random(SEED), Counter(q for (q, d), r in pool.items() if r["label"] in GOOD and d not in qs[q]["used"])
    top = [hits[q] for q in sorted({q for q, _ in pool})]
    for y in YIELD:
        for n in (20, 60, 100):
            if n >= len(top):
                continue
            whole, share = [], []
            for _ in range(a.rounds * 5):
                new = [poisson(rng, y * (x + 0.2)) for x in top]
                if sum(new):
                    whole.append(sum(rng.sample(new, n)) * len(top) / n / sum(new) - 1)
                    share.append(sum(rng.random() < n / len(top) for _ in range(sum(new))) * len(top) / n / sum(new) - 1)
            (l1, h1), (l2, h2) = middle(whole), middle(share)
            print(f"ranks 11-20 yield {y} of the top 10, as many pairs as {n} questions have: whole questions {100 * l1:+.0f}% to {100 * h1:+.0f}%, "
                  f"random share of all questions {100 * l2:+.0f}% to {100 * h2:+.0f}%")


def cmd_recall(a, qs, cat, pool):
    rng, have = random.Random(SEED), {**label.labelled(a.known), **pool}
    best, held, asked = deep.results(a.runs, set(qs), cat)
    gone = label.withdrawn()
    known = {k for k, r in have.items() if r["label"] in GOOD and k in held} | {(q, d) for q in asked for d in qs[q]["used"] if d in cat and d not in gone}
    strata = [[k for k, r in sorted(best.items()) if lo <= r <= hi and k not in have] for lo, hi in STRATA]
    per, runs = Counter(q for q, _ in known), range(len(a.runs))
    found = [sum(e in held.get(k, ()) for k in known) for e in runs]
    print("Results without a label, by best rank:", ", ".join(f"{lo}-{hi}: {len(s)}" for (lo, hi), s in zip(STRATA, strata)))
    for name, shares in SHARES.items():
        size = [math.sqrt(p) * len(s) for p, s in zip(shares, strata)]
        odds = [[min(1, p * per[q] * len(s) / max(1, sum(per[x] for x, _ in s))) for q, _ in s] for p, s in zip(shares, strata)]
        for budget in BUDGETS:
            ns = [min(len(s), round(budget * x / (sum(size) or 1))) for x, s in zip(size, strata)]
            off = [[] for _ in runs]
            for _ in range(a.rounds):
                true, got = [0.0] * (len(runs) + 1), [0.0] * (len(runs) + 1)        # hits per run, and in all
                for s, n, odd in zip(strata, ns, odds):
                    hit = [i for i, p in enumerate(odd) if rng.random() < p]
                    drawn = set(rng.sample(range(len(s)), n))
                    for i in hit:
                        for e in [*held[s[i]], len(runs)]:
                            true[e] += 1
                            got[e] += len(s) / n if i in drawn else 0
                for e in runs:
                    off[e].append((found[e] + got[e]) / (len(known) + got[-1]) - (found[e] + true[e]) / (len(known) + true[-1]))
            width = max((h - l) / 2 for l, h in map(middle, off))
            print(f"share relevant {name} {shares}: {sum(ns)} pairs {ns}: recall@100 within {100 * width:.0f} points")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["judges", "relevant", "depth", "recall"])
    ap.add_argument("questions"); ap.add_argument("catalogue")
    ap.add_argument("--pool", nargs="+", required=True); ap.add_argument("--known", nargs="*")
    ap.add_argument("--runs", nargs="*"); ap.add_argument("--cards"); ap.add_argument("--rounds", type=int, default=400)
    a = ap.parse_args()
    globals()[f"cmd_{a.cmd}"](a, {q["id"]: q for q in label.load(a.questions)}, label.catalogue(a.catalogue), label.pooled(a.pool))
