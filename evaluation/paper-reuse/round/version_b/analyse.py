"""The analysis of protocol 2026-12b, step 7. Fixed before any engine has run.

    analyse.py BUNDLE OUT_DIR [--coverage coverage.yaml]

BUNDLE: digest-1.txt and one/, digest-2.txt and two/ (make_set.py), runs/ with a file per run, named as in MAIN and EXTRA. It stops before any score if a hash doesn't fit.
OUT_DIR gets report.json and report.md. These are scores: sealed until the reveal. Printed: counts only.

Headline   nDCG@10 of the five main runs and the difference of every pair, every engine on the whole catalogue (version 11). The rule before, where right answers outside an
           engine's declared index (--coverage) count neither way, is one of the checks. The datasets of late.txt, newer than
           the first pin of BIDS-Eye, are left out for every engine (version 12), but for one check. Intervals: 10,000 times whole groups of linked questions are drawn. p: the signs of a group's
           differences are flipped together. Holm's correction over all 10 pairs.
Verdict    Every pair of engines gets the same test in both directions: the first is ahead, the second is ahead (corrected p below 0.05), or no clear difference.
           OpenNeuro's search has two runs. BIDS-Eye against it: "BIDS-Eye ahead" only if it is ahead of both; "OpenNeuro ahead" if at least one of the two is ahead of BIDS-Eye;
           otherwise "no clear difference". So the choice of filters can't be used in favour of BIDS-Eye.
Checks     the headline again with other questions, labels or groups (CHECKS and two/variants/). They change no verdict; the report shows the verdict each would give.
Secondary  recall@100 of the known relevant datasets, used@10, the order when only the used datasets count as right, and the extra runs with the share of their top 10 nobody judged.
Live       Scigantic and NEMAR search, if their runs are there: not frozen, so in a table of their own, each next to BIDS-Eye on the same questions, p not corrected.
           NEMAR on the questions whose used datasets hold EEG, MEG or iEEG (`track`), because it holds little else.
           A result nobody judged is left out of the list in nDCG, as in the first protocol.
"""
import argparse, json, os, sys
from dataclasses import replace
from itertools import combinations
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]
import rescore, reveal  # puts evaluation/ on the path
import digest, label, score
ID = "openneuro-paper-reuse-2026-12b"; digest.SET = ID
FIRST, OPENNEURO = "BIDS-Eye", ("openneuro-all", "openneuro-reliable")
MAIN = (FIRST, "embedding", "bm25", *OPENNEURO); EXTRA = ("embedding-keywords", "bm25-sentence", "openneuro-plain"); LIVE = ("scigantic", "nemar")
ALPHA = 0.05
MARKS = {"lost_core": "without questions that lost a need in step 1", "too_strict": "without questions with a detail both models called too strict",
         "disputed_after_vote": "without questions with a condition disputed after the third vote", "over_4_needs": "without questions with more than 4 needs before splitting",
         "maybe_several_datasets": "without questions where one dataset may not have been enough"}
VARIANTS = {"no_paper_corrections": "without the 7 label corrections from papers", "no_disputed_conditions": "without the conditions still disputed after step 1c"}



def late():
    """The datasets of late.txt, as in the set. LATE names another list (tests)."""
    return {f"openneuro:{d}" for d in label.catalogue(os.environ.get("LATE") or HERE / "late.txt")}


def without(qs, gone):
    """The set as if the datasets in `gone` had never been in the catalogue."""
    return replace(qs, catalogue=qs.catalogue - gone, questions={i: replace(q, labels={d: l for d, l in q.labels.items() if d not in gone}) for i, q in qs.questions.items()})


def joined(info, *names):
    """One group per connected part when questions are linked by any of the named groupings."""
    top = {q: q for q in info}

    def find(x):
        while top[x] != x: x = top[x]
        return x
    for n in names:
        first = {}
        for q in sorted(info): a, b = find(first.setdefault(info[q][n], q)), find(q); top[b] = a
    return {q: find(q) for q in info}


def relabelled(qs, change):
    """The set with label change(question id, bare dataset, label) for each pair but the used datasets, which stay relevant. None: not judged."""
    out = {}
    for q in qs.questions.values():
        used = set(score.used_ids(q, "openneuro")); new = {d: l if d in used else change(q.id, reveal.bare(d), l) for d, l in q.labels.items()}
        out[q.id] = replace(q, labels={d: l for d, l in new.items() if l is not None})
    return replace(qs, questions=out)


def per_question(qs, runs, index, metric="ndcg"):
    out = {}
    for n, run in runs.items():
        mine = qs if index.get(n) is None else score.within_index(qs, index[n])
        out[n] = {s.question: getattr(s, metric) for s in score.score_run(run, {qs.id: mine}, reveal.K, reveal.DEPTH) if getattr(s, metric) is not None}
    return out


def table(of, groups, keep=None, as_one=None):
    """Means of the runs, differences of all pairs with interval, p and p_holm. as_one: {question: group whose questions count together as one}."""
    if as_one:
        def one(v):
            g = {}
            for q, x in v.items(): g.setdefault(as_one[q], []).append(x)
            return {k: sum(x) / len(x) for k, x in g.items()}
        of = {n: one({q: x for q, x in v.items() if keep is None or q in keep}) for n, v in of.items()}
    elif keep is not None: of = {n: {q: x for q, x in v.items() if q in keep} for n, v in of.items()}
    means = {n: rescore.by_paper(v, groups) for n, v in of.items()}
    for m in means.values(): m and m.pop("p")
    pairs = {f"{a} minus {b}": rescore.by_paper({q: of[a][q] - of[b][q] for q in of[a] if q in of[b]}, groups) for a, b in combinations([n for n in MAIN if n in of], 2)}
    for k, p in rescore.holm({k: d["p"] for k, d in pairs.items() if d}).items(): pairs[k]["p_holm"] = p
    for k, d in pairs.items():
        if d: d["ahead"] = {1: k.split(" minus ")[0], -1: k.split(" minus ")[1], 0: "no clear difference"}[ahead(d)]
    for d in (*means.values(), *pairs.values()):
        if d: d["groups"] = d.pop("papers")
    return {"runs": means, "differences": pairs, "against_openneuro": verdict(pairs)}


def ahead(d):
    """1: the first of the pair is ahead, -1: the second is, 0: no clear difference."""
    return 0 if not d or d["p_holm"] >= ALPHA else 1 if d["mean"] > 0 else -1


def verdict(pairs):
    a = [ahead(pairs.get(f"{FIRST} minus {o}")) for o in OPENNEURO]
    return "OpenNeuro ahead" if -1 in a else "BIDS-Eye ahead" if a == [1, 1] else "no clear difference"


def analyse(qs, runs, info, variants, declared):
    index = {}      # version 11: nobody is scored inside a declared index, but for one check
    every, qs = qs, without(qs, late())
    main = {n: runs[n] for n in MAIN}; linked = {q: i["linked"] for q, i in info.items()}; of = per_question(qs, main, index)
    out = {"questions": len(qs.questions), "headline": table(of, linked), "checks": {}}; add = lambda name, t: out["checks"].__setitem__(name, t)
    for m, text in MARKS.items():
        keep = {q for q, i in info.items() if m not in i["marks"]}
        add(text, {"same_as_headline": "no such question"} if len(keep) == len(info) else table(of, linked, keep))
    for v, text in VARIANTS.items():
        rows = variants.get(v)
        add(text, {"missing": "no label set given"} if rows is None else table(per_question(relabelled(qs, lambda q, d, l: rows.get((q, d), l)), main, index), linked))
    both = joined(info, "linked", "similar"); similar = {q: i["similar"] for q, i in info.items()}
    add("questions with nearly the same sentence count as one", table(of, both, as_one=similar))
    add("intervals by paper", table(of, {q: i["paper"] for q, i in info.items()}))
    add("needs only", table(per_question(relabelled(qs, lambda q, d, l: "relevant" if l == "partially_relevant" else l), main, index), linked))
    add("right only if every condition is met", table(per_question(relabelled(qs, lambda q, d, l: "not_relevant" if l == "partially_relevant" else l), main, index), linked))
    add("right answers outside BIDS-Eye's declared index count neither way", table(per_question(qs, main, declared), linked) if any(declared.values()) else {"missing": "no declared index given"})
    add("with the datasets newer than the first pin of BIDS-Eye", table(per_question(every, main, index), linked))
    sec = out["secondary"] = {k: {n: (r := rescore.by_paper(v, linked)) and {"mean": r["mean"], "ci95": r["ci95"]} for n, v in per_question(qs, main, index, k).items()} for k in ("recall", "used_at_k")}
    only = per_question(relabelled(replace(qs, meta={**qs.meta, "unlisted": "not_relevant"}), lambda q, d, l: "not_relevant"), main, index)
    m = {n: sum(v.values()) / len(v) for n, v in only.items()}; sec["order_if_only_used_datasets_count"] = [[n, round(m[n], 4)] for n in sorted(m, key=lambda n: -m[n])]
    ex = {n: runs[n] for n in EXTRA if n in runs}; nd = per_question(qs, ex, index); sec["extra_runs"] = {}
    for n, run in ex.items():
        top = [(q, d) for (_, q), r in run.items() for d in list(dict.fromkeys(r))[:reveal.K] if d in qs.catalogue]; r = rescore.by_paper(nd[n], linked)
        sec["extra_runs"][n] = {"mean": r["mean"], "ci95": r["ci95"], "top_10_not_judged": round(sum(d not in qs.questions[q].labels for q, d in top) / max(1, len(top)), 4)}
    lv = per_question(qs, {n: runs[n] for n in LIVE if n in runs}, index); out["live"] = {}
    for n, v in lv.items():
        if n == "nemar": v = {q: x for q, x in v.items() if "ephys" in qs.questions[q].meta.get("track", [])}
        both = {q: of[FIRST][q] - x for q, x in v.items() if q in of[FIRST]}; pick = lambda r: r and {"mean": r["mean"], "ci95": r["ci95"], "questions": r["questions"]}
        out["live"][n] = {"run": pick(rescore.by_paper({q: v[q] for q in both}, linked)), FIRST: pick(rescore.by_paper({q: of[FIRST][q] for q in both}, linked)), "difference": rescore.by_paper(both, linked)}
    return out


def markdown(o):
    f = lambda d: f"{d['mean']:.3f} | {d['ci95'][0]:.3f} to {d['ci95'][1]:.3f}"; h = o["headline"]
    L = [f"# Results of round 2026-12b\n\n{o['questions']} questions. BIDS-Eye against OpenNeuro's search: **{h['against_openneuro']}**.\n",
         "| Run | nDCG@10 | 95% interval |\n|---|---|---|", *(f"| {n} | {f(d)} |" for n, d in h["runs"].items()),
         "\n| Difference | nDCG@10 | 95% interval | p, corrected | Ahead |\n|---|---|---|---|---|", *(f"| {n} | {f(d)} | {d['p_holm']} | {d['ahead']} |" for n, d in h["differences"].items()),
         "\n| Check | " + " | ".join(MAIN) + " | BIDS-Eye against OpenNeuro |\n|" + "---|" * (len(MAIN) + 2)]
    for n, t in o["checks"].items():
        L.append(f"| {n} | " + (" | ".join(f"{t['runs'][m]['mean']:.3f}" for m in MAIN) + f" | {t['against_openneuro']} |" if "runs" in t else " | ".join([next(iter(t.values()))] + [""] * len(MAIN)) + " |"))
    s = o["secondary"]; L += ["\n| Main run | Recall@100 of known relevant datasets | Used datasets in the top 10 |\n|---|---|---|", *(f"| {n} | {s['recall'][n]['mean']:.3f} | {s['used_at_k'][n]['mean']:.3f} |" for n in MAIN)]
    L += ["\nOrder when only the used datasets count as right: " + ", ".join(f"{n} {x:.3f}" for n, x in s["order_if_only_used_datasets_count"]),
          "\n| Extra run | nDCG@10 | 95% interval | Top 10 nobody judged |\n|---|---|---|---|", *(f"| {n} | {f(d)} | {d['top_10_not_judged']:.0%} |" for n, d in s["extra_runs"].items())]
    if any(d["run"] for d in o["live"].values()):
        L += ["\nLive services, not frozen, asked on the dates in their manifests. p is not corrected.\n\n| Service | Questions | nDCG@10 | 95% interval | BIDS-Eye on the same questions | BIDS-Eye minus service | 95% interval | p |\n|---|---|---|---|---|---|---|---|",
              *(f"| {n} | {d['run']['questions']} | {f(d['run'])} | {d[FIRST]['mean']:.3f} | {f(d['difference'])} | {d['difference']['p']} |" for n, d in o["live"].items() if d["run"])]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bundle", type=Path); ap.add_argument("out", type=Path); ap.add_argument("--coverage", type=Path); a = ap.parse_args(); b = a.bundle
    runs = {r.stem: score.read_run(r) for r in reveal.check(b)}; qs = score.load_sets(b / "two" / "sets")[ID]; info = json.loads((b / "two" / "info.json").read_text())
    if set(MAIN) - set(runs) or set(runs) - set(MAIN) - set(EXTRA) - set(LIVE) or set(info) != set(qs.questions): sys.exit("stopped: runs or questions are not the expected ones")
    variants = {f.stem: {(r["question"], r["dataset"]): r["label"] for r in map(json.loads, open(f))} for f in (b / "two" / "variants").glob("*.jsonl")}
    if set(variants) - set(VARIANTS): sys.exit("stopped: an unknown label set")
    declared = set(score.yaml.safe_load(a.coverage.read_text()) or {}) if a.coverage else set()
    o = analyse(qs, runs, info, variants, {n: score.read_coverage(a.coverage, n) if n in declared else None for n in runs})
    a.out.mkdir(parents=True); (a.out / "report.json").write_text(json.dumps(o, indent=1)); (a.out / "report.md").write_text(markdown(o))
    print(f"{o['questions']} questions, {len(runs)} runs, {len(o['checks'])} checks, {sum('missing' in c for c in o['checks'].values())} of them without their label set")


if __name__ == "__main__": main()
