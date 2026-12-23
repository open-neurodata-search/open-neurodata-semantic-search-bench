"""Recall@10, and every score again under other label sets (exploratory, EXPLORATORY.md).

    rescore.py BUNDLE OUT.json [--coverage coverage.yaml] [--outside LABELS.jsonl]

BUNDLE is the reveal's: digest-1.txt and one/, digest-2.txt and two/, runs/. It stops before any score is computed if
reveal.py would. The scores are those of score.py, on the same questions, with each engine inside its declared index;
only the labels differ, and only in memory. A used dataset stays relevant in every label set, as the protocol's rule says.

    as_published         the round's labels
    first_judge          the first judge's label for every pair
    second_judge         the second judge's label where it judged; the others keep the first judge's rejection
    outside_judge        with --outside: the label of the judge of another provider where it judged; the others keep the first judge's
                         rejection. Under `outside_agreement`: how often it gives the published label, and Cohen's kappa
    unsure_relevant      as published, with unsure counted as relevant
    unsure_not_relevant  as published, with unsure counted as not relevant

Two metrics are added to those of score.py. recall_at_10: relevant datasets in the first 10 results as returned, divided by
the number relevant or 10, whichever is smaller; recall_at_10_lenient: the same for relevant and partially relevant. Every
result in a run's top 10 was judged, so a relevant dataset nobody found lowers all runs on a question by the same factor.

OUT.json holds, per label set: how many labels differ from the published ones, each run's means, the differences (BIDS-Eye minus
each other run) with interval and p-value, not corrected for several comparisons, and the runs in order of nDCG@10.
These are scores: the workflow round-analysis seals them until the reveal. Printed: counts only.
"""
import argparse
import json
import sys
from collections import Counter
from dataclasses import replace
from itertools import combinations
from pathlib import Path

import reveal  # puts evaluation/ on the path
import digest
import label
import score
import yaml

SETS = ("as_published", "first_judge", "second_judge", "unsure_relevant", "unsure_not_relevant")


@score.metric("recall_at_10", "secondary", "recall@10")
def _recall_at_10(c):
    return len(c.rel & set(c.ranking[:10])) / min(len(c.rel), 10) if c.rel else None


@score.metric("recall_at_10_lenient", "secondary", "recall@10 lenient")
def _recall_at_10_lenient(c):
    good = c.rel | c.part
    return len(good & set(c.ranking[:10])) / min(len(good), 10) if good else None


def relabel(name, published, judges):
    """The label of one judged pair in the label set `name`. judges: the labels of the first judge and, if it was asked, the second."""
    if name in ("first_judge", "outside_judge"):       # outside_judge: with outside_rows()
        return judges[0]
    if name == "second_judge":
        return judges[-1]
    if name.startswith("unsure_") and published == "unsure":
        return name.removeprefix("unsure_")
    return published


def outside_rows(pool, path):
    """The pool rows with the outside judge's label as the only one. It must have judged every pair that two judges saw."""
    theirs = label.labelled([path])
    if any(len(r["judges"]) == 2 and k not in theirs for k, r in pool.items()):
        sys.exit("stopped: the outside judge has not judged every pair that two judges saw")
    return {k: {**r, "judges": [theirs[k]["label"]]} if k in theirs else r for k, r in pool.items()}, [
        (r["label"], theirs[k]["label"]) for k, r in sorted(pool.items()) if k in theirs]


def with_labels(qs, name, pool):
    """(the set with the labels of `name`, how many labels changed, as {'old to new': pairs})."""
    changed, questions = Counter(), {}
    for q in qs.questions.values():
        used = set(score.used_ids(q, qs.meta["archive"]))
        new = {}
        for d, l in q.labels.items():
            new[d] = l
            if d in used:
                continue
            row = pool.get((q.id, reveal.bare(d)))
            if row is None or row["label"] != l:
                sys.exit("stopped: a label of the set is not in the pool labels")
            new[d] = relabel(name, l, row["judges"])
            if new[d] != l:
                changed[f"{l} to {new[d]}"] += 1
        questions[q.id] = replace(q, labels=new)
    return replace(qs, questions=questions), dict(changed)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bundle", type=Path); ap.add_argument("out", type=Path); ap.add_argument("--coverage", type=Path)
    ap.add_argument("--outside", type=Path)
    a = ap.parse_args()
    runs = {r.stem: score.read_run(r) for r in reveal.check(a.bundle)}
    pool = label.labelled([a.bundle / "two" / "pool_labels.jsonl"])
    qs = score.load_sets(a.bundle / "two" / "sets")[digest.SET]
    first = yaml.safe_load((reveal.HERE / "config.yaml").read_text())["paper_groups_of"]     # differences: this engine minus each other one
    declared = set(yaml.safe_load(a.coverage.read_text()) or {}) if a.coverage else set()
    index = {n: score.read_coverage(a.coverage, n) if n in declared else None for n in runs}
    out, agree = {}, None
    if a.outside:
        theirs, both = outside_rows(pool, a.outside)
        agree = {"all": reveal.kappa(both), "labels": {f"{x} / {y}": n for (x, y), n in sorted(Counter(both).items())}}
    for name in [*SETS, *(["outside_judge"] if a.outside else [])]:
        mine, changed = with_labels(qs, name, theirs if name == "outside_judge" else pool)
        scores = {n: score.score_run(run, {mine.id: mine if index[n] is None else score.within_index(mine, index[n])}, reveal.K, reveal.DEPTH)
                  for n, run in runs.items()}
        means = {n: score.summary(s) for n, s in scores.items()}
        diffs = {}
        for x, y in combinations(sorted(runs), 2):
            x, y = (y, x) if x == first else (x, y)
            diffs[f"{y} minus {x}"] = score.compare(scores[x], scores[y])
        out[name] = {"labels_changed": changed, "runs": means, "differences": diffs,
                     "order_by_ndcg": sorted(means, key=lambda n: -(means[n]["ndcg"]["mean"] or 0))}
    a.out.write_text(json.dumps({**out, **({"outside_agreement": agree} if agree else {})}, indent=1))
    print(f"{len(qs.questions)} questions, {len(runs)} runs, {len(out)} label sets; labels changed:",
          ", ".join(f"{n} {sum(v['labels_changed'].values())}" for n, v in out.items()))


if __name__ == "__main__":
    main()
