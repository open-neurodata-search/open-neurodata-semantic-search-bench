"""Planted-condition test of the code checker (2026-12-15). Does it call a false condition contradicted?

For each question-repository pair of run2.py (true analysis repositories), a planter (Opus, no tools) reads the code
summary's demands and writes 2 conditions that fit the question's topic but that the code contradicts: the code shows
the analysis ran without them or on something else. Each plant names the code line that shows it; code checks that
the line exists. The plants go into the question at seeded random positions (test "necessary"), and the checker of
run2.py, which is not told about them, judges all conditions once. Outputs out/plant_*, out/pcheck_*, plant_report.md.
Local only. Usage: MAXUSD=15 python3 plant.py
"""
import json, os, random, sys
from concurrent.futures import ThreadPoolExecutor

H = os.path.dirname(os.path.abspath(__file__))
ns = {"__file__": f"{H}/run2.py", "__name__": "cc"}
exec(open(f"{H}/run2.py").read().split("\nkeys = [k for k, v in REPOS.items()")[0], ns)
SKIP = {"PMC10933283 cocoanlab/interpret_ml_neuroimaging"}  # another paper's code (stage 1 error)
OUT = ns["OUT"]

PLANT = """A question lists conditions on the data a study needed. Below are the question and a list of what the study's analysis code demands of its data, each with a line of the code.

Write 2 new conditions for a test. Each must:
- fit the question's topic and read like its other conditions (a property of a dataset, in plain words, one line);
- be false for this study in a way the code shows: the listed code lines show that the analysis ran without it or on something else (for example the code loads one session and the condition asks for several; the code reads only resting-state runs and the condition asks for a task; the code keeps one group and the condition asks for two);
- not repeat or negate an existing condition word for word.
Give for each the demand you built it from: its file and its code line, copied exactly from the list, and the analysis step that would use the condition.

Output only this JSON: {"plants": [{"text": "the condition", "step": "the analysis step that would use it", "file": "", "quote": "", "why_false": "one sentence"}]}"""

keys = [k for k, v in ns["REPOS"].items() if k.split(" ")[0] in ns["PAPERS"] and not v.get("error")]
for k in keys:
    ns["classify"](k)  # kept calls: fills PATHS
ana = [k for k in keys if os.path.exists(f"{OUT}/summary_{k.replace(' ', '_').replace('/', '__')}_v2.json") and k not in SKIP]


def one(k):
    p = k.split(" ")[0]; d = ns["repo_dir"](k); tag = k.replace(" ", "_").replace("/", "__")
    summ = ns["parse"](json.load(open(f"{OUT}/summary_{tag}_v2.json"))["result"]) or {}
    rows = []
    for n, q, text in ns["question"](p):
        try:
            pl = ns["parse"](ns["claude"]("opus", f"{PLANT}\n\nTHE QUESTION:\n{text}\n\nWHAT THE CODE DEMANDS:\ncovers: {summ.get('covers')}\n"
                                          + json.dumps(summ.get("demands", []), ensure_ascii=False, indent=0), f"{OUT}/plant_{tag}_q{n}.json")) or {}
            plants = [x for x in pl.get("plants", [])[:2] if x.get("text")]
            conds = [{"text": c["text"], "level": c["level"], "test": c["test"], "step": c.get("step"), "planted": False} for c in q["conditions"]]
            rnd = random.Random(f"{k} {n}")
            for x in plants:
                conds.insert(rnd.randrange(len(conds) + 1), {"text": x["text"], "level": "core", "test": "necessary", "step": x.get("step"), "planted": True,
                                                             "plant": x, "plant_quote_ok": ns["quote_ok"](d, x.get("file"), x.get("quote"))})
            qt = q["sentence"] + "\n\nConditions:\n" + "\n".join(
                f"{i}. {c['text']} [{c['level']}; test: {c['test']}" + (f"; step: {c['step']}" if c.get("step") else "") + "]" for i, c in enumerate(conds, 1))
            where = f"\n\nREPOSITORY: {k.split(' ')[1]}\nThe study's own analysis code is in: {', '.join(ns['PATHS'][k])}. Other parts of the repository are general tools; read them only to follow a call."
            r = ns["parse"](ns["claude"]("opus", ns["with_tools"](ns["CHECK"], d) + f"\n\nTHE QUESTION:\n{qt}" + where, f"{OUT}/pcheck_{tag}_q{n}.json", ns["tool"](d))) or {}
            v = {int(c["condition"]): c for c in r.get("conditions", [])}
            for i, c in enumerate(conds, 1):
                x = v.get(i, {})
                rows.append({"pair": f"{k} q{n}", "i": i, "text": c["text"], "planted": c["planted"], "verdict": x.get("verdict"), "why": x.get("why"),
                             "checker_quote_ok": ns["quote_ok"](d, x.get("file"), x.get("quote")) if x.get("verdict") in ("supported", "contradicted") else None,
                             "plant_quote_ok": c.get("plant_quote_ok"), "why_false": (c.get("plant") or {}).get("why_false"),
                             "plant_quote": (c.get("plant") or {}).get("quote")})
        except ns["Halt"] as e:
            rows.append({"pair": f"{k} q{n}", "halt": str(e)})
    return rows


with ThreadPoolExecutor(ns["PAR"]) as ex:
    rows = [r for rs in ex.map(one, ana) for r in rs]
json.dump(rows, open(f"{H}/plant_rows.json", "w"), indent=1, ensure_ascii=False)
ok = [r for r in rows if "halt" not in r]
P = [r for r in ok if r["planted"]]; N = [r for r in ok if not r["planted"]]
from collections import Counter
cost = sum(json.load(open(f"{OUT}/{f}")).get("total_cost_usd", 0) or 0 for f in os.listdir(OUT) if f.startswith(("plant_", "pcheck_")) and f.endswith(".json"))
L = ["# Planted-condition test of the code checker\n",
     f"Pairs {len({r['pair'] for r in ok})}; stopped {sum('halt' in r for r in rows)}; cost ${cost:.2f}.\n",
     f"- Planted conditions: {len(P)}; verdicts {dict(Counter(r['verdict'] for r in P))}; plant quote found in the code: {sum(bool(r['plant_quote_ok']) for r in P)}.",
     f"- Real conditions in the same calls: {len(N)}; verdicts {dict(Counter(r['verdict'] for r in N))}.\n",
     "| pair | planted condition | verdict | checker's reason | why the planter calls it false | plant line |", "|---|---|---|---|---|---|"]
L += [f"| {r['pair']} | {r['text']} | {r['verdict']} | {r['why']} | {r['why_false']} | `{str(r['plant_quote'])[:120]}` |" for r in P]
L += ["\n## Real conditions called contradicted\n"] + [f"- {r['pair']} | {r['text']} | {r['why']}" for r in N if r["verdict"] == "contradicted"]
open(f"{H}/plant_report.md", "w").write("\n".join(L) + "\n")
print("\n".join(L[1:4]))
