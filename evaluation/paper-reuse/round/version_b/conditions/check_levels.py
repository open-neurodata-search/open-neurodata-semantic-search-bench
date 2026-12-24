"""Is each kept condition a need (core) or a wish (secondary)? Opus rates all of them again without seeing the current level.

    python3 conditions/check_levels.py smoke --cap USD    made-up papers (smoke_levels.json) with expected levels
    python3 conditions/check_levels.py run --cap USD      all 188 questions; start again to resume (or resume_levels.sh)

One call per question: whole blanked paper, evidence passages, conditions in an order drawn by the seed. The model does not see the
current level, the sentence, dataset names, labels, engines or results. The conditions were written, with their levels, by Opus too.
Every answer is saved with its prompt (runs/levels_calls), the cap counts all starts (runs/levels_ledger.jsonl).
Results: runs/levels.jsonl. Counts so far, after every question: runs/levels_progress.txt. Decides nothing: disagreements go to a third vote.
"""
import collections, json, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.dont_write_bytecode = True
import check_support as cs
O = cs.O; cs.C, cs.LEDGER = O / "levels_calls", O / "levels_ledger.jsonl"
cs.spent = sum(json.loads(l)["usd"] for l in open(cs.LEDGER)) if cs.LEDGER.exists() else 0.0
MODEL = "claude-opus-5-6"

PROMPT = """You read a research paper that reused open neuroscience data. Another reader wrote down conditions a dataset must meet for one need of the authors. All of them have support in the paper. You decide how much each one matters.

Dataset names are replaced by placeholders such as [DATASET-1], authors by [AUTHORS], institutions by [INSTITUTION].

The passages and the conditions together show which need it is; a paper can have several, and only this one counts. First write in one sentence what the main analysis of this need is.

Then imagine, for each condition on its own, a dataset that meets all the others but not this one:
- need: the main analysis could not be done with that dataset, or it would no longer answer the question the authors ask. That includes the group, disease, species, task or recording the question is about.
- wish: the main analysis could still be done and would answer the same question. Only a side analysis, a control, a description of the sample, extra precision or a preference would be lost.
Judge by what the authors' question requires, not by what the paper happens to report. If the main analysis uses a property but would stand without it, it is a wish.

PASSAGES WHERE THE PAPER USES THE DATA:
{evidence}

CONDITIONS:
{conditions}

Output only this JSON, with every condition once and in order: {{"main_analysis": "...", "conditions": [{{"item": 1, "without_it": "what would happen, in a few words", "level": "need|wish"}}, ...]}}

The paper follows.

{paper}"""


def one(q, items):
    """items: numbers of the conditions to rate, in the order shown."""
    items = sorted(items, key=lambda i: cs.sha(cs.SEED + "levels" + q["id"] + str(i)))
    p = PROMPT.format(evidence="\n".join(f'- "{e}"' for e in q["evidence"]), paper=q["text"], conditions="\n".join(f"{n}. {q['conditions'][i - 1]['text']}" for n, i in enumerate(items, 1)))
    for extra in ("", "\n\nAnswer with the JSON only, every condition once and in order."):
        a = cs.claude(p + extra, MODEL)
        try:
            d = json.loads(a[a.index("{"):a.rindex("}") + 1])
            if [r["item"] for r in d["conditions"]] == list(range(1, len(items) + 1)) and all(r["level"] in ("need", "wish") for r in d["conditions"]): break
        except (ValueError, KeyError, TypeError): pass
    else: d = {"main_analysis": None, "conditions": [{"level": "unreadable", "without_it": None}] * len(items)}
    return [{"question": q["id"], "item": i, "before": q["conditions"][i - 1]["level"], "opus": {"need": "core", "wish": "secondary"}.get(r["level"], r["level"]), "without_it": r["without_it"], "main_analysis": d["main_analysis"]} for i, r in zip(items, d["conditions"])]


def counts(rows, done, n):
    c = collections.Counter((r["before"], r["opus"]) for r in rows); same = sum(v for (a, b), v in c.items() if a == b)
    return (f"{time.strftime('%d %b %H:%M')}  {done} of {n} questions, ${cs.spent:.2f} spent\n{len(rows)} conditions, same level {same}" + (f" ({same / len(rows):.0%})" if rows else "")
            + "\n" + "\n".join(f"  before {a}, Opus {b}: {v}" for (a, b), v in sorted(c.items())) + f"\n  questions with a disagreement: {len({r['question'] for r in rows if r['before'] != r['opus']})}\n")


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "smoke":
        S = json.load(open(cs.H / "smoke_levels.json")); ok = n = 0
        with ThreadPoolExecutor(4) as ex:
            for q, rows in zip(S, ex.map(lambda q: one(q, range(1, len(q["conditions"]) + 1)), S)):
                for r in sorted(rows, key=lambda r: r["item"]):
                    good = r["before"] == r["opus"]; ok += good; n += 1; print("right" if good else "WRONG", q["id"], "|", q["conditions"][r["item"] - 1]["text"], "| expected", r["before"], "|", r["opus"], "|", r["without_it"])
        print(f"{ok} of {n} right, ${cs.spent:.2f}"); sys.exit()
    if what != "run": sys.exit(__doc__)
    keep = collections.defaultdict(list)
    for r in map(json.loads, open(O / "final.jsonl")):
        if r["decision"] == "keep": keep[r["question"]].append(r["item"])
    qs = cs.questions(); assert len(qs) == len(keep) == 188 and sum(map(len, keep.values())) == 930
    rows, done, stop = [], 0, None
    with ThreadPoolExecutor(cs.WORKERS) as ex:
        for f in as_completed([ex.submit(one, q, keep[q["id"]]) for q in sorted(qs, key=lambda q: cs.sha(cs.SEED + "levels" + q["id"]))]):
            try: rows += f.result(); done += 1
            except cs.Stop as e: stop = str(e); continue
            except RuntimeError as e: cs.log("left out, start again to retry:", e); continue
            t = O / "levels.tmp"; t.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in sorted(rows, key=lambda r: (r["question"], r["item"])))); t.replace(O / "levels.jsonl")
            (O / "levels_progress.txt").write_text(counts(rows, done, len(qs)))
    print(counts(rows, done, len(qs)), "finished" if done == len(qs) else f"not finished, stopped: {stop}")
