"""Third vote on the splits that stayed open in split.py. Usage: python3 conditions/split_vote.py --cap USD

Fable answers the checker's prompt for each earlier version of an open question, the last one first. The first version it finds no problem
with is taken. If it objects to all, Fable splits the conditions itself with the splitter's prompt, and only the form is checked.
Changes runs/split.jsonl: state "fable: version N" or "fable: own". The version before is runs/split_before_vote.jsonl. Money counts in split_ledger.jsonl.
"""
import json, shutil, sys
sys.dont_write_bytecode = True
import check_support as cs, split as sp
sp.CHECKER = "claude-fable-5-2"; f = sp.O / "split.jsonl"; R = [json.loads(l) for l in open(f)]; assert len(R) == 188
b = sp.O / "split_before_vote.jsonl"
if not b.exists(): shutil.copy(f, b)
for r in R:
    if r["state"] != "open": continue
    conds, seen = r["conditions"], []; r["fable"] = []
    for n in range(len(r["tries"]), 0, -1):
        d = r["tries"][n - 1]["answer"]
        if not isinstance(d, dict) or d["parts"] in seen or sp.form(json.dumps(d), conds)[1]: continue
        seen.append(d["parts"]); bad = sp.check(d, conds); r["fable"].append({"version": n, "problems": bad})
        if bad == []: r |= {"parts": d["parts"], "data_type": d["data_type"], "state": f"fable: version {n}"}; break
    else:
        d, bad = sp.form(cs.claude(sp.SPLIT.format(conditions=sp.listed(conds)), sp.CHECKER), conds)
        if not bad: r |= {"parts": d["parts"], "data_type": d["data_type"], "state": "fable: own"}
    print(r["question"], r["state"], r["fable"], flush=True)
t = f.with_suffix(".tmp"); t.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in R)); t.replace(f)
print(f"still open: {sum(r['state'] == 'open' for r in R)}, ${cs.spent:.2f}")
