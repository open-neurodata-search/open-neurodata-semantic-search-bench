"""The conditions of protocol version 6. No model call.    python3 conditions/finalize_parts.py

From runs/parts_final.jsonl: (1) if every dataset the paper used fails its own question, the parts that became needs and come from the condition
those datasets fail stay wishes (kept_as_wish, the rule of levels_vote.py); (2) adds the missing data types (runs/added_types.json) as needs.
Result: runs/conditions_v6.jsonl, one line per question: every part with from, result (core, secondary, unsupported), used, and "changed" if its sentence has to be written again.
"""
import contextlib, io, json, sys
sys.dont_write_bytecode = True
import count_rejudge as c
add = json.load(open(c.O / "added_types.json")); assert set(add) == {json.loads(l)["question"] for l in open(c.O / "parts_missing_types.jsonl")}
out, kept = [], 0
for q, ps in c.P0.items():
    ds = [d for d in c.used[q] if (q, d) in c.seen]; c.ALL[id(ps)] = c.full[q]; ps0 = [dict(p) for p in ps]
    fails = lambda: ds and all(c.label(ps, c.seen[q, d] or {}, q in add) == "not relevant" for d in ds)
    if fails():
        bad = {int(i) for d in ds for i, a in (c.seen[q, d] or {}).items() if a == "not_met"}
        for p in ps:
            if p["result"] == "core" and p["before"] != "core" and set(p["from"]) & bad: p |= {"result": "secondary", "used": True, "kept_as_wish": True}; kept += 1
        assert not fails(), q
    new = [{"n": 100 + i, "text": t, "from": [], "new": True, "before": "missing", "used_before": False, "result": "core", "used": True, "added_type": True} for i, t in enumerate(add.get(q, []))]
    changed = bool(new) or any(p["used"] != p["used_before"] or p["used"] and p["result"] != p["before"] for p in ps if p["new"])
    out.append({"question": q, "changed": changed, "parts": ps + new})
(c.O / "conditions_v6.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out))
U = [p for r in out for p in r["parts"] if p["used"]]; size = sorted(sum(p["used"] for p in r["parts"]) for r in out)
print(len(out), "questions;", sum(p["result"] == "core" for p in U), "needs and", sum(p["result"] != "core" for p in U), "wishes used;", kept, "kept as wish;", sum(r["changed"] for r in out), "sentences to write again; conditions per question: median", size[len(size) // 2], "most", size[-1])
