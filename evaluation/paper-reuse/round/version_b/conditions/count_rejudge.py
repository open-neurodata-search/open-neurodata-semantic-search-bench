"""How many judged pairs need a new judgement after the conditions were split? Prints totals only, no single label. No model call.

    python3 conditions/count_rejudge.py

A condition that was met has all its parts met. One that was not met has at least one part not met, and it is unknown which if there are several.
A pair keeps a derived label if every way to fill in the unknown parts gives the same label.
"""
import collections, json
from pathlib import Path
R = Path(__file__).resolve().parent.parent; O = R / "conditions/runs"; rd = lambda p: [json.loads(l) for l in open(p)]
P0 = {r["question"]: r["parts"] for r in rd(O / "parts_final.jsonl")}; V6 = O / "conditions_v6.jsonl"
P = {r["question"]: r["parts"] for r in rd(V6)} if V6.exists() else P0  # added data types have no answer yet, so their pairs are judged again
Miss = {q for q, ps in P.items() if any(p.get("added_type") for p in ps)}


def label(ps, ans, extra):
    met, bad, failed, unsure = set(), set(), [], set()
    parts_of = collections.defaultdict(list); [parts_of[i].append(p) for p in ps for i in p["from"]]
    for i, mine in parts_of.items():
        a = ans.get(str(i))
        if a == "met": met |= {p["n"] for p in mine}
        elif a == "not_met": failed.append(i)
        elif a == "cant_tell": unsure |= {p["n"] for p in mine}
    whole = {i: sum(1 for x in ALL[id(ps)] if i in x["from"]) for i in parts_of}
    for i in failed:
        if whole[i] == 1: bad.add(parts_of[i][0]["n"])
    need = {p["n"] for p in ps if p["used"] and p["result"] == "core"}; wish = {p["n"] for p in ps if p["used"] and p["result"] == "secondary"}
    open_ = {i: [x["n"] for x in ALL[id(ps)] if i in x["from"] and x["n"] not in met] for i in failed if whole[i] > 1}
    if need & bad or any(set(v) <= need for v in open_.values()): return "not relevant"
    if extra or need - met: return "judge again"
    if wish & bad or any(set(v) <= need | wish for v in open_.values()): return "partially relevant"
    return "judge again" if wish - met else "relevant"


ALL = {}; full = {r["question"]: r["parts"] for r in rd(O / "split.jsonl")}
for q, ps in P.items(): ALL[id(ps)] = full[q]
used = {d["id"]: set(d["used"]) for d in rd(R / "questions_pool/pool_257.jsonl")}
seen = {}
for f in ("questions_pool/labels_257.jsonl", "judged_labels/labels.jsonl"):
    for r in rd(R / f): seen[r["question"], r["dataset"]] = r["answers"]


if __name__ == "__main__":
    c = collections.Counter(); per = collections.Counter(); own = set()
    for (q, d), a in seen.items():
        if q not in P: continue
        x = label(P[q], a or {}, q in Miss); c[x] += 1; per[q] += x == "judge again"
        if d in used[q] and x == "not relevant": own.add(q)
    n = sum(c.values()); print(f"{n} judged pairs with a local answer: {n - c['judge again']} keep a derived label, {c['judge again']} need a new judgement, about ${c['judge again'] * .08:.0f} at $0.08")
    print("questions with a pair to judge again:", sum(v > 0 for v in per.values()), "| most in one question:", max(per.values()))
    print("questions where a dataset the paper used would now be not relevant:", len(own))
