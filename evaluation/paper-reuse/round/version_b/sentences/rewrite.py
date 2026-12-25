"""Protocol version 6: writes the sentences again whose conditions changed (runs/conditions_v6.jsonl). Same writer, checker and rules as write_sentences.py.

    python3 sentences/rewrite.py --cap USD    start again to resume; the cap counts all spending in runs/ledger.jsonl

A sentence stays if splitting its conditions changed only how they are counted, not what is asked for. Results for all 188 questions, with their single
conditions and "rewritten": runs/sentences_v6.jsonl. The version 5 sentences stay in runs/sentences.jsonl.
"""
import collections, json
from concurrent.futures import ThreadPoolExecutor
import write_sentences as w
old = {r["question"]: r for r in map(json.loads, open(w.O / "sentences.jsonl"))}; Q = [json.loads(l) for l in open(w.H.parent / "conditions/runs/conditions_v6.jsonl")]
conds = lambda r: [{"n": p["n"], "level": p["result"], "text": p["text"]} for p in r["parts"] if p["used"]]
with ThreadPoolExecutor(4) as ex:
    jobs = {r["question"]: ex.submit(w.write, conds(r)) for r in Q if r["changed"]}
    out = [{"question": r["question"], "conditions": conds(r), "rewritten": r["changed"], **(jobs[r["question"]].result() if r["changed"] else {k: old[r["question"]][k] for k in ("sentence", "by", "tries")})} for r in Q]
t = w.O / "sentences_v6.tmp"; t.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out)); t.replace(w.O / "sentences_v6.jsonl")
new = [r for r in out if r["rewritten"]]; n = sorted(len(r["sentence"].split()) for r in out)
print(len(new), "written again, tries:", dict(collections.Counter(len(r["tries"]) if r["by"] == "model" else "by code" for r in new)), "| same text as before:", sum(r["sentence"] == old[r["question"]]["sentence"] for r in new), "| words over all 188: median", n[len(n) // 2], "longest", n[-1], f"| ${w.cs.spent:.2f} in all")
