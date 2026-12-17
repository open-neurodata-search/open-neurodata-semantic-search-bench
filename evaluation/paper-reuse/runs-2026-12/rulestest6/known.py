"""Known-item check of an edited question (rulestest6/<p>/final.yaml) on its used datasets: Opus and Sonnet, all
conditions, no stopping, prompt caching on, as judge4/run.py --known but with judge3/judge_conditions_v2.txt.
Outputs in rulestest6/out_known/. Local only: outputs name used datasets.
Usage: python3 known.py PMC...     (MAXUSD=... optional)
"""
import json, os, sys

import yaml

H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
OUT = f"{H}/out_known"; os.makedirs(OUT, exist_ok=True)
papers = sys.argv[1:]
sys.argv = [sys.argv[0], "--known"]
ns = {"__file__": f"{R}/judge4/run.py", "__name__": "j4"}
exec(open(f"{R}/judge4/run.py").read().split('\nif "--first" in sys.argv')[0], ns)  # definitions and setup() only
JUDGE = open(f"{R}/judge3/judge_conditions_v2.txt").read()
res = {}
for p in papers:
    for n, q in enumerate(yaml.safe_load(open(f"{H}/{p}/final.yaml"))["questions"], 1):
        k = f"{p} q{n}"
        ns["Q"][k] = q
        ns["ORDER"][k] = [i + 1 for i, c in enumerate(q["conditions"]) if c["level"] == "core"] + \
                         [i + 1 for i, c in enumerate(q["conditions"]) if c["level"] != "core"]
        ns["LEVEL"][k] = {i + 1: c["level"] for i, c in enumerate(q["conditions"])}
        for ds in sorted(q.get("used_accessions") or []):
            for m in ("opus", "sonnet"):
                path = f"{OUT}/known_{m}_{ns['fname'](k)}_{ds}.json"
                try:
                    ns["claude"](m, ns["jprompt"](k, ds, JUDGE, False), path, ns["tool"](ds))
                except ns["Halt"] as e:
                    print(k, ds, m, "incomplete:", e); continue
                r = ns["parse"](json.load(open(path)).get("result", ""), f"known_{m}_{k}_{ds}")
                a = ns["answers"](r, k)
                res[f"{k} {ds} {m}"] = {"answers": a, "label": ns["label"](k, a),
                                        "cost": json.load(open(path)).get("total_cost_usd")}
                print(k, ds, m, ns["label"](k, a), {i: (q["conditions"][i - 1]["text"][:40], v) for i, v in sorted(a.items())}, flush=True)
json.dump(res, open(f"{H}/known_result.json", "w"), indent=1, ensure_ascii=False)
print("cost $%.2f" % sum(v["cost"] or 0 for v in res.values()))
