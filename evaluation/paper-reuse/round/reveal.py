"""Step 13: check both hashes, score every run, and measure how far the labels can be trusted.

    reveal.py BUNDLE OUT --cards CARDS_DIR --bm25-all RUN.jsonl

BUNDLE holds what the earlier steps sealed and published: digest-1.txt and one/, digest-2.txt and two/, runs/.
It stops before any score is computed if a file is not the one that was hashed, if digest 2 changed anything of
digest 1, or if a run is not the one whose hash digest 2 names.
--bm25-all: BM25's ranking of all cards, for the wording check.
Writes OUT/scores/ (per run: summary with receipt, scores per question), OUT/report.json and OUT/report.md.
"""
import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
import digest  # noqa: E402
import label  # noqa: E402
import score  # noqa: E402
import yaml  # noqa: E402

K, DEPTH = 10, 100
STOP = set("a about all also an and any are as at be been both but by can did do each for from had has have how if in "
           "into is it its least more most no not of on one only or other our over own same so some such than that the "
           "their them then there these they this those to under up was we were what when where which while who whose "
           "will with within without would you".split())


def check(b):
    for n, d in ((1, "one"), (2, "two")):
        r = subprocess.run([sys.executable, str(HERE / "digest.py"), "check", str(b / d), str(b / f"digest-{n}.txt")])
        if r.returncode:
            sys.exit("stopped: nothing was scored")
    diff = digest.changed(b / "one", b / "two")
    if diff:
        sys.exit("stopped: digest 2 changes " + ", ".join(diff))
    want = (b / "two" / "runs.sha256").read_text()
    runs = sorted((b / "runs").glob("*.jsonl"))
    if want != "".join(f"{score.sha256(r.read_bytes())}  {r.name}\n" for r in runs):
        sys.exit("stopped: the runs are not the ones digest 2 names")
    print(f"digest 2 only adds labels to digest 1; {len(runs)} runs match")
    return runs


def kappa(pairs):
    """Cohen's kappa and the share that agree, for a list of (label, label)."""
    n = len(pairs)
    if not n:
        return {"n": 0}
    po = sum(x == y for x, y in pairs) / n
    a, b = Counter(x for x, _ in pairs), Counter(y for _, y in pairs)
    pe = sum(a[l] * b[l] for l in a) / n ** 2
    return {"n": n, "agree": round(po, 4), "kappa": round((po - pe) / (1 - pe), 4) if pe < 1 else None}


def bare(d):
    return d.split(":")[-1]


def words(text):
    return {w for w in re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", text.lower()) if w not in STOP and len(w) > 1}


def wording(qs, bm25_all, cards):
    """Does a used dataset come first among the relevant ones by BM25, and how many of the question's words are in their cards."""
    rank = {r["question"]: {bare(d): i for i, d in enumerate(r["ranking"])} for r in label.load(bm25_all)}
    first, chance, share = [], [], {}
    for q in qs.questions.values():
        rel = {bare(d) for d in q.with_label("relevant")}
        used = {bare(d) for d in score.used_ids(q, "openneuro")} & rel
        if len(rel) > 1 and used:
            order = rank.get(q.id, {})
            first.append(min(sorted(rel), key=lambda d: order.get(d, len(order) + 1)) in used)
            chance.append(len(used) / len(rel))
        mine, files = words(q.meta["question"]), [cards / f"{d}.md" for d in rel]
        got = [len(mine & words(f.read_text())) / len(mine) for f in files if f.exists()] if mine else []
        if got:
            share[q.id] = round(sum(got) / len(got), 4)
    n = len(first)
    return ({"questions": n, "used_first": round(sum(first) / n, 4) if n else None,
             "by_chance": round(sum(chance) / n, 4) if n else None}, share)


def report(b, runs, qs, a, cfg):
    two = b / "two"
    pool = label.labelled([two / "pool_labels.jsonl"])
    have = {**pool, **label.labelled([two / "known_labels.jsonl"])}
    checks = {f.stem: label.load(f) for f in (two / "checks").glob("*.jsonl")}
    tops = {r.stem: {(x["question"], bare(d)) for x in label.load(r) for d in list(dict.fromkeys(x["ranking"]))[:K]} for r in runs}
    good = ("relevant", "partially_relevant")
    rep = {"pooled_labels": dict(Counter(r["label"] for r in pool.values())),
           "partial_only_by_cant_tell": sum(r["label"] == "partially_relevant" and "not_met" not in r["answers"].values() for r in pool.values()),
           "added_to_the_pool": {n: {"pairs": len(t & set(pool)), "only_this_run": len(only := (t & set(pool)) - set().union(*(u for m, u in tops.items() if m != n))),
                                     "relevant_or_partial_only_this_run": sum(pool[p]["label"] in good for p in only)} for n, t in tops.items()}}
    human = {(q, d): l for q, d, l in digest.tsv(two / "human_labels.tsv", 3)}
    lm = set().union(*(tops[n] for n in cfg["language_model_engines"] if n in tops))
    pairs = lambda keep: kappa([(l, pool[p]["label"]) for p, l in human.items() if keep(p)])
    rep["human_check"] = {"all": pairs(lambda p: True), "returned_by_an_engine_with_a_language_model": pairs(lambda p: p in lm),
                          "others": pairs(lambda p: p not in lm)}
    if "rejected" in checks:
        rep["first_judges_rejections_again"] = {"pairs": len(checks["rejected"]),
                                                "second_judge_agrees": sum(r["judges"][1] == "not_relevant" for r in checks["rejected"])}
    if "sensitivity" in checks:
        rep["prompt_a_against_prompt_b"] = kappa([(have[k]["label"], r["label"]) for r in checks["sensitivity"]
                                                   if (k := (r["question"], r["dataset"])) in have])
    if "depth" in checks:
        rep["ranks_11_to_30"] = {"pairs": len(checks["depth"]), "questions": len({r["question"] for r in checks["depth"]}),
                                 **{l: sum(r["label"] == l for r in checks["depth"]) for l in good}}
    rep["wording"], rep["words_in_relevant_cards"] = wording(qs, a.bm25_all, a.cards)
    return rep


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bundle", type=Path); ap.add_argument("out", type=Path)
    ap.add_argument("--cards", type=Path, required=True); ap.add_argument("--bm25-all", type=Path, required=True)
    a = ap.parse_args()
    runs = check(a.bundle)
    cfg = yaml.safe_load((HERE / "config.yaml").read_text())
    root = a.bundle / "two" / "sets"
    sets, names = score.load_sets(root), {r.stem: r for r in runs}
    main_engine = cfg["paper_groups_of"]
    if score.main(["score", *map(str, runs), "--sets", str(root), "--out", str(a.out / "scores"), "--engine", main_engine, "--by", "track"]):
        sys.exit("scoring failed")
    for n, r in names.items():
        if score.main(["verify", str(a.out / "scores" / f"{n}.summary.json"), str(r), "--sets", str(root)]):
            sys.exit(f"{n}: the scores do not come out again")
    qs = sets[digest.SET]
    by_run = {n: score.score_run(score.read_run(r), sets, K, DEPTH) for n, r in names.items()}
    is_new = lambda s: main_engine not in (qs.questions[s.question].meta["development_for"] + qs.questions[s.question].meta["held_out_for"])
    diffs = {}
    for x, y in combinations(sorted(names), 2):
        x, y = (y, x) if x == main_engine else (x, y)
        diffs[f"{y} minus {x}"] = {g: score.compare([s for s in by_run[x] if keep(s)], [s for s in by_run[y] if keep(s)])
                                   for g, keep in (("new_papers", is_new), ("all", lambda s: True))}
    rep = {"comparisons": diffs, **report(a.bundle, runs, qs, a, cfg)}
    (a.out / "report.json").write_text(json.dumps(rep, indent=1))
    lines = [f"## Paper-reuse round\n\n{len(qs.questions)} questions, {sum(map(is_new, next(iter(by_run.values()))))} from papers new to {main_engine}\n",
             "| Run | nDCG@10, new papers | nDCG@10, all |", "|---|---|---|"]
    f = lambda scores: score.fmt_mean(score.summary(scores)["ndcg"])
    lines += [f"| {n} | {f([s for s in r if is_new(s)])} | {f(r)} |" for n, r in by_run.items()]
    lines += ["", "| Difference in nDCG@10, new papers | mean | 95% interval | p |", "|---|---|---|---|"]
    lines += [f"| {n} | {d['diff']} | {d['ci95']} | {d['p']} |" for n, v in diffs.items() for d in [v["new_papers"]["ndcg"]]]
    lines += ["", "Labels:", "", *(f"- {k}: {v}" for k, v in rep.items() if k not in ("comparisons", "words_in_relevant_cards"))]
    (a.out / "report.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
