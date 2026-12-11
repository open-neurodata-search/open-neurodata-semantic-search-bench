"""Summarise the harm pass: rates per flag and per question, run-a vs run-b agreement, cross with v2 type.
Writes harm/harm_report.md."""
import collections, glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run import RUNS, flags, parse

V = ["narrows", "describes_chosen_dataset", "none"]
repairs, rows = [], []
for f in sorted(glob.glob(f"{RUNS}/big2/*/review_v2.raw")):
    p = os.path.basename(os.path.dirname(f))
    fl = flags(p)
    if not fl:
        continue
    lab = {}
    for t in "ab":
        raw = open(f"{RUNS}/big2/{p}/harm_{t}.raw").read() if os.path.exists(f"{RUNS}/big2/{p}/harm_{t}.raw") else None
        if raw is None:
            lab[t] = {}
            continue
        try:
            d = json.loads(raw[raw.find("{"): raw.rfind("}") + 1])
        except Exception:
            d = parse(raw); repairs.append(f"{p} harm_{t}: trailing commas removed")
        lab[t] = {x["id"]: x for x in d.get("labels", [])}
    for x in fl:
        rows.append(dict(x, pmcid=p, a=lab["a"].get(x["id"], {}).get("harm"), b=lab["b"].get(x["id"], {}).get("harm"),
                         why_a=lab["a"].get(x["id"], {}).get("why", "")))

out = ["# Harm of the v2 'invented' details (big2)", "",
       f"Flagged details: {len(rows)} in {len({r['pmcid'] for r in rows})} papers. Two independent passes (a, b), Opus 5.5 medium, same input.", ""]
missing = [r for r in rows if r["a"] is None or r["b"] is None]
out.append(f"Missing labels: {len(missing)}" + "".join(f"\n- {r['pmcid']} {r['id']} a={r['a']} b={r['b']}" for r in missing))
out += ["", "| harm | pass a | pass b |", "|---|---|---|"]
for v in V:
    out.append(f"| {v} | {sum(r['a']==v for r in rows)} | {sum(r['b']==v for r in rows)} |")
both = [r for r in rows if r["a"] and r["b"]]
agree = sum(r["a"] == r["b"] for r in both)
n = len(both); po = agree / n
pe = sum((sum(r['a']==v for r in both)/n) * (sum(r['b']==v for r in both)/n) for v in V)
out += ["", f"Agreement a vs b, 3 values: {agree}/{n} = {po:.0%}, Cohen's kappa {(po-pe)/(1-pe):.2f}"]
nb = [(r["a"] == "narrows", r["b"] == "narrows") for r in both]
po2 = sum(x == y for x, y in nb) / n
pa, pb = sum(x for x, _ in nb) / n, sum(y for _, y in nb) / n
pe2 = pa * pb + (1 - pa) * (1 - pb)
out.append(f"Agreement on narrows vs not: {po2:.0%}, kappa {(po2-pe2)/(1-pe2):.2f}")
out += ["", "Confusion (rows a, columns b):", "", "| a \\ b | " + " | ".join(V) + " |", "|---|---|---|---|"]
for v in V:
    out.append(f"| {v} | " + " | ".join(str(sum(r['a']==v and r['b']==w for r in both)) for w in V) + " |")

# per question, over all 94 reviewed questions
nq = 0
for f in sorted(glob.glob(f"{RUNS}/big2/*/review_v2.raw")):
    v2 = parse(open(f).read())
    nq += sum(len(v2.get(k) or []) for k in ("run1", "run2"))
qa = {(r["pmcid"], r["id"].rsplit("-e", 1)[0]) for r in rows if r["a"] == "narrows"}
qb = {(r["pmcid"], r["id"].rsplit("-e", 1)[0]) for r in rows if r["b"] == "narrows"}
qinv = {(r["pmcid"], r["id"].rsplit("-e", 1)[0]) for r in rows}
out += ["", f"Questions reviewed by v2: {nq}. With any invented detail: {len(qinv)} ({len(qinv)/nq:.0%}).",
        f"With at least one 'narrows' detail: pass a {len(qa)} ({len(qa)/nq:.0%}), pass b {len(qb)} ({len(qb)/nq:.0%}), both {len(qa&qb)} ({len(qa&qb)/nq:.0%}), either {len(qa|qb)} ({len(qa|qb)/nq:.0%})."]
out += ["", "By v2 type (pass a / pass b counts of narrows, describes, none):", ""]
for t in sorted({r["type"] for r in rows}, key=str):
    rs = [r for r in rows if r["type"] == t]
    out.append(f"- {t} ({len(rs)}): a " + "/".join(str(sum(r['a']==v for r in rs)) for v in V) +
               ", b " + "/".join(str(sum(r['b']==v for r in rs)) for v in V))
out += ["", "## All details, with pass a's reason", ""]
for r in rows:
    out.append(f"- {r['pmcid']} {r['id']} [{r['type']}] a={r['a']} b={r['b']}: \"{r['question']}\" | detail: {r['detail']} | why (a): {r['why_a']}")
out += ["", "## JSON repairs", ""] + ([f"- {x}" for x in repairs] or ["- none"])
open(f"{RUNS}/harm/harm_report.md", "w").write("\n".join(out) + "\n")
print("\n".join(out[: out.index("## All details, with pass a's reason")]))
