"""PLAN.md, step 1, third vote (protocol 2026-12b, version 3): Fable rates the questions that have a disputed
condition, with the frozen prompt of check_support.py. Only its ratings of disputed conditions count; two of three decide.
Version 3: an unsupported core condition is removed and the question stays, unless no core condition is left.
The script of version 2 is runs/third_vote.frozen.py, its result runs/final_v2.jsonl.

    python3 conditions/third_vote.py smoke  --cap TOTAL   the two made-up papers, with cost per call
    python3 conditions/third_vote.py run    --cap TOTAL   TOTAL counts all spending in runs/ledger.jsonl; resumable
    python3 conditions/third_vote.py decide               no model call: runs/final.jsonl, runs/final_summary.json
"""
import collections, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.dont_write_bytecode = True
import check_support as cs

M3 = "claude-fable-5-2"; O = cs.O; rd = lambda p: [json.loads(l) for l in open(p)]
D = rd(O / "decisions.jsonl")
ask = {r["question"] for r in D if r["decision"] == "disputed"}
vote = lambda t: {"stated": "yes", "inferred": "yes", "unsupported": "no"}.get(t)


def decide(votes):
    v = [x for x in map(vote, votes) if x]
    if v.count("yes") >= 2: return "keep"
    if v.count("no") >= 2: return "remove"
    return "disputed"


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "smoke":
        for q in json.loads((cs.H / "smoke.json").read_text()):
            a = cs.spent; got = cs.one(q, M3)
            for c, r in zip(q["conditions"], got): print("ok " if c["expect"] == r["type"] and c["strict"] == bool(r["too_strict"]) else "BAD", c["expect"], "/", r["type"], "|", r["condition"], "|", r["too_strict"])
            print(f"${cs.spent - a:.3f} for this paper")
    elif what == "run":
        qs = cs.questions(); assert json.loads((O / "FREEZE.json").read_text()) == cs.frozen(qs), "changed since the freeze"
        jobs = [(q, M3) for q in qs if q["id"] in ask]; print(len(jobs), "questions"); cs.run(qs, jobs, "support_fable")
    else:
        F = {(r["question"], r["item"]): r["type"] for r in rd(O / "support_fable.jsonl")}
        for r in D:
            r["fable"] = F.get((r["question"], r["item"])); r["step"] = "vote" if r["decision"] == "disputed" else "both"
            r["decision"] = decide((r["sonnet"], r["opus"], r["fable"])) if r["step"] == "vote" else r["decision"].replace("drop question", "remove")
        cores = collections.Counter(r["question"] for r in D if r["level"] == "core" and r["decision"] != "remove")
        qs = {r["question"] for r in D}; gone = {q for q in qs if cores[q] < 1}
        for r in D: r["question_dropped"] = r["question"] in gone
        left = [r for r in D if r["question"] not in gone and r["decision"] != "remove"]; count = lambda x: dict(collections.Counter(x))
        (O / "final.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in D))
        s = {"questions_asked": len(ask), "answered": len({q for q, _ in F}), "votes": {l: count(r["decision"] for r in D if r["step"] == "vote" and r["level"] == l) for l in ("core", "secondary")},
             "removed": count(r["level"] for r in D if r["decision"] == "remove"), "questions_that_lost_a_core_condition": len({r["question"] for r in D if r["level"] == "core" and r["decision"] == "remove"}),
             "questions_dropped": sorted(gone), "questions_left": len(qs - gone), "papers_left": len({q.split("_")[0] for q in qs - gone}), "conditions_left": count(r["level"] for r in left),
             "still_disputed": sum(r["decision"] == "disputed" for r in left), "questions_with_one_core_condition": sum(cores[q] == 1 for q in qs - gone), "questions_left_with_too_strict": len({r["question"] for r in left if r["too_strict_both"]})}
        (O / "final_summary.json").write_text(json.dumps(s, indent=1)); print(json.dumps(s, indent=1))
