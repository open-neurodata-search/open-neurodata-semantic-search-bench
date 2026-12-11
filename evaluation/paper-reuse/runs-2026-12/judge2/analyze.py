"""Stage 2 summary: report.md (local: names datasets and conditions), and with --metrics number-only rows
appended to ../METRICS.md (once). No model calls."""
import glob, json, os, sys
from collections import Counter

H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
res = json.load(open(f"{H}/result.json"))
P, K, F = res["pairs"], res["known"], res["flags"]
LEV = {p: {int(i): l for i, l in v.items()} for p, v in res["levels"].items()}
ROLE = {f"{p} {d}": r for p, d, r in res["draw"]}
DONE = ("met", "not_met", "cant_tell")


def kappa(xs, ys):
    n = len(xs)
    if not n:
        return float("nan"), float("nan")
    po = sum(a == b for a, b in zip(xs, ys)) / n
    ca, cb = Counter(xs), Counter(ys)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n / n
    return po, (po - pe) / (1 - pe) if pe < 1 else 1.0


def cost(prefix):
    t = 0.0
    for f in glob.glob(f"{H}/out/{prefix}*.json"):
        t += json.load(open(f)).get("total_cost_usd", 0) or 0
    return t, len(glob.glob(f"{H}/out/{prefix}*.json"))


out = ["# Labelling stage 2 (local; names datasets)", ""]
# known items
out += ["## Known-item check", "", "| pair | opus | sonnet | conditions not met (opus / sonnet) | can't tell |", "|---|---|---|---|---|"]
ki_fail = 0
for k, v in sorted(K.items()):
    nm = {m: [i for i, a in v[m]["answers"].items() if a == "not_met"] for m in v}
    ct = {m: [i for i, a in v[m]["answers"].items() if a == "cant_tell"] for m in v}
    ki_fail += any(nm.values())
    out.append(f"| {k} | {v['opus']['label']} | {v['sonnet']['label']} | {nm['opus']} / {nm['sonnet']} | {ct['opus']} / {ct['sonnet']} |")
# first readers
fl = {k: v for k, v in F.items() if ROLE.get(k) != "used"}
own = {k: v for k, v in fl.items() if k in ROLE}
cross = {k: v for k, v in fl.items() if k not in ROLE}
cnt = lambda d, m: sum(v[m] for v in d.values())
anyf = lambda d: sum(any(v.values()) for v in d.values())
out += ["", "## First readers", "",
        f"Own-question pairs (drawn for that question, used excluded): {len(own)}; flagged opus {cnt(own,'opus')}, sonnet {cnt(own,'sonnet')}, either {anyf(own)}.",
        f"By draw: bm25 {sum(any(v.values()) for k, v in own.items() if ROLE[k]=='bm25')}/{sum(ROLE[k]=='bm25' for k in own)}, "
        f"random {sum(any(v.values()) for k, v in own.items() if ROLE[k]=='random')}/{sum(ROLE[k]=='random' for k in own)}.",
        f"Cross-question pairs: {len(cross)}; flagged either {anyf(cross)}.",
        f"Used pairs flagged by either: {sum(any(F[k].values()) for k in F if ROLE.get(k)=='used')}/{sum(1 for k in F if ROLE.get(k)=='used')}."]
# judges
xs, ys, per = [], [], {}
skipped = Counter(); answered = Counter()
for k, v in P.items():
    p = k.split()[0]
    for i in LEV[p]:
        a, b = v["opus"].get(str(i), v["opus"].get(i)), v["sonnet"].get(str(i), v["sonnet"].get(i))
        for m, x in (("opus", a), ("sonnet", b)):
            (answered if x in DONE else skipped)[m] += 1
        if a in DONE and b in DONE:
            xs.append(a); ys.append(b); per.setdefault(f"{p} c{i} ({LEV[p][i]})", []).append((a, b))
po_c, k_c = kappa(xs, ys)
la = [v["label_opus"] for v in P.values()]; lb = [v["label_sonnet"] for v in P.values()]; lf = [v["label"] for v in P.values()]
po_l, k_l = kappa(la, lb)
po_of, _ = kappa(la, lf); po_sf, _ = kappa(lb, lf)
ct = sum((a == "cant_tell") + (b == "cant_tell") for a, b in zip(xs, ys))
partial_ct = sum(1 for k, v in P.items() if v["label"] == "partially_relevant"
                 and not any(x == "not_met" for i, x in v["final"].items() if LEV[k.split()[0]][int(i)] != "core"))
out += ["", "## Judges", "",
        f"Pairs judged: {len(P)} (audit {sum(v['audit'] for v in P.values())}). Decider used on {sum(bool(v['disputed']) for v in P.values())}.",
        f"Condition answers both judges gave (primary): {len(xs)}, agreement {po_c:.0%}, kappa {k_c:.2f}; can't tell {ct} of {2*len(xs)} answers.",
        f"Skipped after a core not_met: opus {skipped['opus']}, sonnet {skipped['sonnet']} (answered {answered['opus']} / {answered['sonnet']}).",
        f"Labels opus vs sonnet: {po_l:.0%}, kappa {k_l:.2f}. Opus alone vs final: {po_of:.0%}; Sonnet alone vs final: {po_sf:.0%}.",
        f"Final labels: {dict(Counter(lf))}. Partials resting only on cant_tell: {partial_ct}.", "",
        "| condition | n | agree | can't tell (opus+sonnet) |", "|---|---|---|---|"]
for c, v in sorted(per.items()):
    out.append(f"| {c} | {len(v)} | {sum(a == b for a, b in v)} | {sum((a=='cant_tell')+(b=='cant_tell') for a, b in v)} |")
out += ["", "| pair | drawn as | audit | opus | sonnet | final | disputed |", "|---|---|---|---|---|---|---|"]
for k, v in sorted(P.items()):
    out.append(f"| {k} | {ROLE.get(k, 'cross')} | {'yes' if v['audit'] else ''} | {v['label_opus']} | {v['label_sonnet']} | {v['label']} | {v['disputed']} |")
costs = {s: cost(s) for s in ("known_", "first_", "judge_", "decide_")}
out += ["", "## Cost", ""] + [f"- {s.rstrip('_')}: {n} calls, ${c:.2f}" for s, (c, n) in costs.items()]
tot_c, tot_n = sum(c for c, _ in costs.values()), sum(n for _, n in costs.values())
out.append(f"- total: {tot_n} calls, ${tot_c:.2f}")
open(f"{H}/report.md", "w").write("\n".join(out) + "\n")
print("\n".join(out))

if "--metrics" in sys.argv:
    M = f"{R}/METRICS.md"
    if "judge2/report.md" in open(M).read():
        sys.exit("metrics already recorded")
    rows = [
        ("known items with a condition not met (either judge)", f"{len(K)} used pairs", f"{ki_fail}"),
        ("first readers: own-question pairs flagged (either)", f"{len(own)} pairs", f"{anyf(own)}"),
        ("condition answers opus vs sonnet (both answered)", f"{len(xs)}", f"{po_c:.0%}, kappa {k_c:.2f}"),
        ("can't-tell answers", f"{2*len(xs)} answers", f"{ct}"),
        ("labels opus vs sonnet", f"{len(P)} pairs", f"{po_l:.0%}, kappa {k_l:.2f}"),
        ("single judge vs final label (opus / sonnet)", f"{len(P)} pairs", f"{po_of:.0%} / {po_sf:.0%}"),
        ("decider used", f"{len(P)} pairs", f"{sum(bool(v['disputed']) for v in P.values())}"),
        ("partials resting only on cant_tell", f"{len(P)} pairs", f"{partial_ct}"),
        ("stage 2 cost", f"{tot_n} calls", f"${tot_c:.2f}"),
    ]
    new = "".join(f"| 2026-12-11 | {a} | {n} | {v} | judge2/report.md |\n" for a, n, v in rows)
    t = open(M).read()
    assert "<!-- stage2 rows -->\n" in t
    open(M, "w").write(t.replace("<!-- stage2 rows -->\n", new))
    print("metrics appended")
