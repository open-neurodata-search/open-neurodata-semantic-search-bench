"""Phrasing dry run summary: report.md (local: holds question text), sheet.md + key.json for a human check of
round-trip verdicts (verdict hidden), and with --metrics number-only rows in ../METRICS.md. No model calls."""
import glob, json, os, random, re, sys
from collections import defaultdict
from itertools import combinations

H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
D = json.load(open(f"{H}/result.json")); RES, CORE = D["results"], D["core"]
tok = lambda s: set(re.findall(r"[a-z0-9]+", s.lower()))
jac = lambda a, b: len(tok(a) & tok(b)) / max(1, len(tok(a) | tok(b)))

cells = sorted({k for v in RES.values() for k in v})
eq = defaultdict(list); to_v3 = defaultdict(list)
for p, v in RES.items():
    for k, r in v.items():
        eq[k].append(r["equivalent"])
        if k != "v3":
            to_v3[k].append(jac(r["text"], v["v3"]["text"]))
within = []
for p, v in RES.items():
    ks = [k for k in v if k != "v3"]
    within.append(sum(jac(v[a]["text"], v[b]["text"]) for a, b in combinations(ks, 2)) / max(1, len(list(combinations(ks, 2)))))
allv = [r["equivalent"] for v in RES.values() for k, r in v.items() if k != "v3"]
cost = sum(json.load(open(f)).get("total_cost_usd", 0) or 0 for f in glob.glob(f"{H}/out/*.json"))
ncalls = len(glob.glob(f"{H}/out/*.json"))

out = ["# Phrasing dry run (local; holds question text)", "",
       f"Variants (not counting v3): {len(allv)}; equivalent by round trip: {sum(allv)} ({sum(allv)/len(allv):.0%}). "
       f"Original v3 sentences equivalent: {sum(eq['v3'])}/{len(eq['v3'])}.",
       f"Mean pairwise word overlap (Jaccard) among a question's variants: {sum(within)/len(within):.2f}. Calls {ncalls}, ${cost:.2f}.", "",
       "| cell | style | equivalent | mean Jaccard to v3 |", "|---|---|---|---|"]
for k in cells:
    out.append(f"| {k} | {D['cells'].get(k[:2], 'original' if k == 'v3' else '')}{' + typos' if k.endswith('t') else ''} | "
               f"{sum(eq[k])}/{len(eq[k])} | {sum(to_v3[k])/len(to_v3[k]):.2f} |" if k != "v3" else f"| v3 | original sentence | {sum(eq[k])}/{len(eq[k])} | 1 |")
for p, v in RES.items():
    out += ["", f"## {p}", "", "Core conditions:", ""] + [f"{i}. {c}" for i, c in enumerate(CORE[p], 1)] + [""]
    for k, r in v.items():
        out.append(f"- **{k}** {'OK' if r['equivalent'] else 'NOT EQUIVALENT'}: {r['text']}"
                   + ("" if r["equivalent"] else f"  (not kept: {r['not_kept']}, extra: {r['extra']}; extracted: {r['extracted']})"))
open(f"{H}/report.md", "w").write("\n".join(out) + "\n")
print("\n".join(out[:20]))

# human sheet: 30 variants, half judged equivalent, half not (as far as available), verdict hidden
rnd = random.Random(20261211)
items = [(p, k) for p, v in RES.items() for k in v]
yes = [x for x in items if RES[x[0]][x[1]]["equivalent"]]; no = [x for x in items if not RES[x[0]][x[1]]["equivalent"]]
pick = rnd.sample(no, min(15, len(no))); pick += rnd.sample(yes, min(30 - len(pick), len(yes))); rnd.shuffle(pick)
sheet = ["# Is this search the same need as the list? (local)", "",
         "For each item: does the search ask for every requirement in the list, and nothing more, neither looser nor stricter? "
         "Write yes or no, and which requirement differs.", ""]
for n, (p, k) in enumerate(pick, 1):
    sheet += [f"## {n}", "", "Requirements:", ""] + [f"- {c}" for c in CORE[p]] + ["", f"Search: {RES[p][k]['text']}", "", "Same need? ___", ""]
open(f"{H}/sheet.md", "w").write("\n".join(sheet))
json.dump([{"n": n, "paper": p, "cell": k, "round_trip_equivalent": RES[p][k]["equivalent"]} for n, (p, k) in enumerate(pick, 1)],
          open(f"{H}/key.json", "w"), indent=1)

if "--metrics" in sys.argv:
    M = f"{R}/METRICS.md"; t = open(M).read()
    if "phrase/report.md" in t:
        sys.exit("already recorded")
    rows = [("variants equivalent by blind round trip", f"{len(allv)} variants, 5 questions", f"{sum(allv)} ({sum(allv)/len(allv):.0%})"),
            ("original v3 sentences equivalent by round trip (core conditions only)", f"{len(eq['v3'])}", f"{sum(eq['v3'])}")]
    rows += [(f"cell {k}: equivalent", f"{len(eq[k])}", f"{sum(eq[k])}") for k in cells if k != "v3"]
    rows += [("mean pairwise word overlap among a question's variants (Jaccard)", f"{len(within)} questions", f"{sum(within)/len(within):.2f}"),
             ("phrasing dry run cost", f"{ncalls} calls", f"${cost:.2f}")]
    sec = ("## Phrasing dry run (phrase/, 5 stage-2 questions, 8 styles + 2 typo variants, Sonnet low)\n\n"
           "Feeds: (1) headline score as mean over a fixed variant set; (2) whether the round trip certifies equivalence "
           "or needs a human-rated sample (sheet.md, 30 items, verdict hidden).\n\n"
           "| date | what | n | value | report |\n|---|---|---|---|---|\n"
           + "".join(f"| 2026-12-11 | {a} | {n} | {v} | phrase/report.md |\n" for a, n, v in rows) + "\n")
    i = t.index("## Cost")
    t = t[:i] + sec + t[i:]
    t = t.rstrip("\n") + f"\n| 2026-12-11 | phrase/ phrasing dry run | {ncalls} | ${cost:.2f} |\n"
    open(M, "w").write(t)
    print("metrics recorded")
