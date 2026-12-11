"""Score every comparer against the human answers in sheet_v2.md. The sheet was drawn stratified by the first
comparer's verdict (15 fail / 15 pass); rates are reweighted to the real mix of that verdict over all 55 items."""
import json, os, re
H = os.path.dirname(os.path.abspath(__file__))
KEY = {k["n"]: k for k in json.load(open(f"{H}/key.json"))}
txt = open(f"{H}/sheet_v2.md").read()
human = {int(n): a.strip().lower().startswith("y") for n, a in re.findall(r"## (\d+).*?Same need \(yes/no\): *(\S+)", txt, re.S)}
if not human:
    raise SystemExit("no answers yet")
RES = json.load(open(f"{H}/result.json"))["results"]
pop = {True: sum(r["equivalent"] for v in RES.values() for r in v.values())}
pop[False] = sum(len(v) for v in RES.values()) - pop[True]
V = json.load(open(f"{H}/verdicts2.json")); V["sonnet_low_v1"] = {f"{k['paper']} {k['cell']}": k["round_trip_equivalent"] for k in KEY.values()}
for name, d in V.items():
    acc = {}
    for s in (True, False):
        ns = [n for n in human if KEY[n]["round_trip_equivalent"] == s and d.get(f"{KEY[n]['paper']} {KEY[n]['cell']}") is not None]
        acc[s] = (sum(d[f"{KEY[n]['paper']} {KEY[n]['cell']}"] == human[n] for n in ns), len(ns))
    w = sum(pop[s] * acc[s][0] / acc[s][1] for s in acc if acc[s][1]) / sum(pop[s] for s in acc if acc[s][1])
    print(f"{name}: agreement with human, reweighted {w:.0%} (stratum v1-pass {acc[True][0]}/{acc[True][1]}, v1-fail {acc[False][0]}/{acc[False][1]})")
hp = {s: [human[n] for n in human if KEY[n]["round_trip_equivalent"] == s] for s in (True, False)}
est = sum(pop[s] * sum(hp[s]) / len(hp[s]) for s in hp if hp[s]) / sum(pop.values())
print(f"human-estimated share of all 55 items that are equivalent: {est:.0%}")
