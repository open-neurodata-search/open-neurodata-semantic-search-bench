"""Third vote on need or wish, and the limit of 4 conditions per question.

    python3 conditions/levels_vote.py smoke --cap USD     Fable on the made-up papers
    python3 conditions/levels_vote.py run --cap USD       Fable on the questions with a disputed level; start again to resume (resume_levels_vote.sh)
    python3 conditions/levels_vote.py finish              decides and draws; no model call

Same prompt as check_levels.py. Fable is not told what is disputed; only its votes on disputed conditions count. Two of three decide.
Without a readable vote the level before stays, marked disputed. If a question's used datasets all fail because of wishes that became
needs, those stay wishes (kept_as_wish): the authors did the analysis with that dataset. Then: needs always stay; wishes are added in an order drawn by
the seed until the question has LIMIT conditions. Wishes left out are neither in the sentence nor judged.
Results: runs/levels_fable.jsonl, runs/selected.jsonl (every kept condition, its votes, level and whether it is used), runs/selected_summary.json.
"""
import collections, json, sys
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.dont_write_bytecode = True
import check_levels as cl, check_support as cs
O = cs.O; cl.MODEL, LIMIT = "claude-fable-5-2", 4
rd = lambda n: [json.loads(l) for l in open(O / n)]
def save(name, rows):
    t = O / f"{name}.tmp"; t.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in sorted(rows, key=lambda r: (r["question"], r["item"])))); t.replace(O / name)


def run():
    first = rd("levels.jsonl"); items = collections.defaultdict(list); [items[r["question"]].append(r["item"]) for r in first]
    disputed = {(r["question"], r["item"]): r for r in first if r["before"] != r["opus"]}; ids = {q for q, _ in disputed}
    qs = [q for q in cs.questions() if q["id"] in ids]; rows, done, stop = [], 0, None
    with ThreadPoolExecutor(cs.WORKERS) as ex:
        for f in as_completed([ex.submit(cl.one, q, items[q["id"]]) for q in qs]):
            try: new = f.result(); done += 1
            except cs.Stop as e: stop = str(e); continue
            except RuntimeError as e: cs.log("left out, start again to retry:", e); continue
            rows += [{"fable" if k == "opus" else k: v for k, v in r.items()} | {"disputed": (r["question"], r["item"]) in disputed} for r in new]; save("levels_fable.jsonl", rows)
            d = [r for r in rows if r["disputed"]]; a = sum(r["fable"] == r["before"] for r in d)
            (O / "levels_vote_progress.txt").write_text(f"{done} of {len(qs)} questions, ${cs.spent:.2f} spent with the Opus part\n{len(d)} of {len(disputed)} disputed conditions: {a} for the level before, {sum(r['fable'] == disputed[r['question'], r['item']]['opus'] for r in d)} for Opus's\n")
    print((O / "levels_vote_progress.txt").read_text(), "finished" if done == len(qs) else f"not finished, stopped: {stop}")


def finish():
    vote = {(r["question"], r["item"]): r for r in rd("levels_fable.jsonl")}; by = collections.defaultdict(list)
    for r in rd("levels.jsonl"):
        k = (r["question"], r["item"]); f = vote.get(k, {}).get("fable") if r["before"] != r["opus"] else None
        votes = [x for x in (r["before"], r["opus"], f) if x in ("core", "secondary")]; top = collections.Counter(votes).most_common(1)[0]
        by[r["question"]].append({"question": r["question"], "item": r["item"], "before": r["before"], "opus": r["opus"], "fable": f, "level": top[0] if top[1] > 1 else r["before"], "disputed": top[1] < 2})
    pool = {d["id"]: d["used"] for d in map(json.loads, open(cs.R / "questions_pool/pool_257.jsonl"))}; ans = {}
    for f in ("questions_pool/labels_257.jsonl", "judged_labels/labels.jsonl"): ans |= {(r["question"], r["dataset"]): r["answers"] for r in map(json.loads, open(cs.R / f))}
    fails = lambda q, d, rs, key: [r for r in rs if r[key] == "core" and ans.get((q, d), {}).get(str(r["item"])) == "not_met"]
    out = []
    for q, rs in by.items():
        passed = [d for d in pool[q] if (q, d) in ans and not fails(q, d, rs, "before")]
        if passed and all(fails(q, d, rs, "level") for d in passed):
            for r in {r["item"]: r for d in passed for r in fails(q, d, rs, "level") if r["before"] != "core"}.values(): r |= {"level": "secondary", "kept_as_wish": True}
        needs = sum(r["level"] == "core" for r in rs); room = max(0, LIMIT - needs)
        draw = [r["item"] for r in sorted((r for r in rs if r["level"] != "core"), key=lambda r: cs.sha(cs.SEED + "wish" + q + str(r["item"])))][:room]
        out += [r | {"used": r["level"] == "core" or r["item"] in draw} for r in rs]
    save("selected.jsonl", out); n = collections.Counter(); needs, size = collections.Counter(), collections.Counter()
    for q in by:
        rs = [r for r in out if r["question"] == q]; c = sum(r["level"] == "core" for r in rs); needs[c] += 1; size[sum(r["used"] for r in rs)] += 1
        n["lose a wish"] += any(not r["used"] for r in rs); n["still have a wish"] += any(r["used"] and r["level"] != "core" for r in rs); n["more than 4 needs"] += c > LIMIT; n["no need"] += c == 0
    s = {"questions": len(by), "needs": sum(r["level"] == "core" for r in out), "wishes": sum(r["level"] != "core" for r in out), "wishes used": sum(r["used"] and r["level"] != "core" for r in out),
         "need to wish": sum((r["before"], r["level"]) == ("core", "secondary") for r in out), "wish to need": sum((r["before"], r["level"]) == ("secondary", "core") for r in out), "kept as wish": sum(r.get("kept_as_wish", False) for r in out), "questions with one": len({r["question"] for r in out if r.get("kept_as_wish")}), "still disputed": sum(r["disputed"] for r in out),
         "questions that": dict(n), "needs per question": dict(sorted(needs.items())), "conditions per question": dict(sorted(size.items()))}
    (O / "selected_summary.json").write_text(json.dumps(s, indent=1)); print(json.dumps(s, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "smoke":
        ok = n = 0
        for q in json.load(open(cs.H / "smoke_levels.json")):
            for r in cl.one(q, range(1, len(q["conditions"]) + 1)): ok += r["before"] == r["opus"]; n += 1
        print(f"{ok} of {n} right, ${cs.spent:.2f}")
    else: {"run": run, "finish": finish}[sys.argv[1]]()
