"""Labels of the judged pool pairs per question, from the kept calls (no new call: MAXUSD=0). Writes result_band1.json.
Local only: names used datasets. Usage: MAXUSD=0 python3 analyze_band1.py"""
import json, os, sys
from collections import Counter
H = os.path.dirname(os.path.abspath(__file__))
sys.argv = [f"{H}/run.py"]
ns = {"__file__": f"{H}/run.py", "__name__": "p100"}
exec(open(f"{H}/run.py").read().split('\nif "--pool" in sys.argv')[0], ns)
ns["setup"]()
bm = {json.loads(l)["question"]: json.loads(l)["ranking"] for l in open(f"{H}/runs/bm25.jsonl")}
lab = {}
for k, ds, b in ns["load_pool"]():
    if b == 1:
        try:
            lab[(k, ds)] = ns["judge_pair"]((k, ds, b))[2]
        except ns["Halt"]:
            lab[(k, ds)] = "missing"
rows = {}
for k in ns["Q"]:
    top = bm[k][:10]; used = ns["USED"][k]
    c = Counter("used" if d in used else lab.get((k, d), "missing") for d in top)
    rows[k] = {"top10": [(d, "used" if d in used else lab.get((k, d))) for d in top], "counts": dict(c),
               "conditions": len(ns["Q"][k]["conditions"]), "core": sum(x["level"] == "core" for x in ns["Q"][k]["conditions"])}
    print(f"{k} | cond {rows[k]['conditions']} (core {rows[k]['core']}) | used {c['used']} relevant {c['relevant']} partial {c['partially_relevant']} "
          f"unsure {c['unsure']} not {c['not_relevant']}" + (f" missing {c['missing']}" if c["missing"] else ""))
tot = Counter(lab.values()); print("pool pairs:", dict(tot))
json.dump({"labels": {f"{k} {d}": v for (k, d), v in lab.items()}, "per_question": rows}, open(f"{H}/result_band1.json", "w"), indent=1)
