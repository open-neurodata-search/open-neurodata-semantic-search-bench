"""One file with every kept condition, its level and why: runs/reasons.jsonl. No model call.    python3 conditions/reasons.py
reason: what would happen without the condition, from a model that voted for the final level (Opus, else Fable).
other_reason: the same from a model that voted against it. needed_for: from the support check (check_support.py)."""
import collections, json
from pathlib import Path
O = Path(__file__).resolve().parent / "runs"; rd = lambda n: {(r["question"], r["item"]): r for r in map(json.loads, open(O / n))}
text = {d["id"]: d["conditions"] for d in map(json.loads, open(O.parents[1] / "questions_pool/pool_257.jsonl"))}
op, fa, sup = rd("levels.jsonl"), rd("levels_fable.jsonl"), [("opus", rd("support_opus.jsonl")), ("sonnet", rd("support.jsonl")), ("fable", rd("support_fable.jsonl"))]
out = []; n = collections.Counter()
for r in map(json.loads, open(O / "selected.jsonl")):
    k = (r["question"], r["item"]); v = [("opus", r["opus"], op[k])] + ([("fable", r["fable"], fa[k])] if r["fable"] else [])
    yes = [(m, x) for m, l, x in v if l == r["level"]]; no = [(m, x) for m, l, x in v if l != r["level"]]
    need = next(((m, s[k]["needed_for"]) for m, s in sup if k in s and s[k].get("needed_for")), (None, None)); c = text[k[0]][k[1] - 1]
    out.append({"question": k[0], "item": k[1], "condition": c["text"], "level": {"core": "need", "secondary": "wish"}[r["level"]], "used": r["used"], "votes": {"writer": r["before"], "opus": r["opus"], "fable": r["fable"]},
                "reason": yes[0][1]["without_it"] if yes else "kept as a wish because the dataset the authors used does not meet it" if r.get("kept_as_wish") else None, "reason_by": yes[0][0] if yes else "rule" if r.get("kept_as_wish") else None, "main_analysis": yes[0][1]["main_analysis"] if yes else None,
                "other_reason": no[0][1]["without_it"] if no else None, "needed_for": need[1], "needed_for_by": need[0], "quote": c["quote"]})
    n["conditions"] += 1; n["with a reason for the final level"] += bool(out[-1]["reason"]); n["with what it is needed for"] += bool(need[1]); n["with a quote"] += bool(c["quote"]); n["with a reason against"] += bool(no)
(O / "reasons.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out)); print(dict(n))
