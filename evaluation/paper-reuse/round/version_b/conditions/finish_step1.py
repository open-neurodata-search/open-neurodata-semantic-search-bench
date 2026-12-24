"""PLAN.md, step 1: Opus rates the questions it hasn't seen, with the frozen prompt of check_support.py; then the rule is applied.

    python3 conditions/finish_step1.py run --cap TOTAL   TOTAL counts all spending in runs/ledger.jsonl; resumable
    python3 conditions/finish_step1.py decide            no model call: runs/decisions.jsonl, runs/decisions_summary.json
"""
import collections, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.dont_write_bytecode = True
import check_support as cs

qs = cs.questions(); O = cs.O
assert json.loads((O / "FREEZE.json").read_text()) == cs.frozen(qs), "changed since the freeze"
if sys.argv[1] == "run": cs.run(qs, [(q, cs.MODEL2) for q in qs], "support_opus")
else:
    S = {(r["question"], r["item"]): r for r in map(json.loads, open(O / "support.jsonl")) if r["model"] == cs.MODEL}
    P = {(r["question"], r["item"]): r for r in map(json.loads, open(O / "support_opus.jsonl"))}
    assert set(S) == set(P) and len(S) == 1049, f"incomplete: {len(S)} and {len(P)}"
    out = []
    for k, a in S.items():
        t = (a["type"], P[k]["type"]); n = t.count("unsupported")
        keep = "keep" if n == 0 and "unreadable" not in t else "disputed" if n < 2 else "drop question" if a["level"] == "core" else "remove"
        out.append({"question": k[0], "item": k[1], "level": a["level"], "sonnet": t[0], "opus": t[1], "decision": keep, "too_strict_both": bool(a["too_strict"] and P[k]["too_strict"]), "condition": a["condition"]})
    (O / "decisions.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out))
    dropped = {r["question"] for r in out if r["decision"] == "drop question"}; left = [r for r in out if r["question"] not in dropped and r["decision"] != "remove"]
    s = {"decisions": {l: dict(collections.Counter(r["decision"] for r in out if r["level"] == l)) for l in ("core", "secondary")}, "questions_dropped": len(dropped), "questions_left": 188 - len(dropped),
         "conditions_left": len(left), "questions_left_with_disputed": len({r["question"] for r in left if r["decision"] == "disputed"}), "questions_left_with_too_strict": len({r["question"] for r in left if r["too_strict_both"]}),
         "papers_left": len({r["question"].split("_")[0] for r in left}), "same_supported_or_not": sum((r["sonnet"] == "unsupported") == (r["opus"] == "unsupported") for r in out)}
    (O / "decisions_summary.json").write_text(json.dumps(s, indent=1)); print(json.dumps(s, indent=1))
