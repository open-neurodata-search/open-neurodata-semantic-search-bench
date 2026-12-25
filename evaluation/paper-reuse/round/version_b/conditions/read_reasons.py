"""Which part of a split condition failed? Read from the reason the judge wrote. The dataset is not judged again. Prints totals only.

    python3 conditions/read_reasons.py test --cap USD             made-up reasons (test_reasons.json) with expected answers
    python3 conditions/read_reasons.py run SCRATCH --cap USD      SCRATCH holds reuse.json (reuse_answers.py) and answers.jsonl (tools/open_answers.py);
                                                                  writes SCRATCH/reasons.json and SCRATCH/after.json; start again to resume

Sonnet and Opus each see the old condition, its single parts and what the judges wrote where they answered not_met, nothing else: no question,
dataset name, label, need or wish. A part counts as failed only if both models say that the text shows it. Everything else stays unknown and
the pair is judged again. Nothing is ever set to met here. Rules fixed before the first real answer.
"""
import collections, json, random, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_support as cs, reuse_answers as ra
O = cs.O; cs.C, cs.LEDGER, cs.WORKERS = O / "reasons_calls", O / "reasons_ledger.jsonl", 4
cs.spent = sum(json.loads(l)["usd"] for l in open(cs.LEDGER)) if cs.LEDGER.exists() else 0.0
M = {"sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-6"}; SIZE = 8
PROMPT = """Checkers looked at the files of datasets and noted why a dataset does not meet a condition. The condition has since been split into single parts. You say which parts the note shows to be missing.

For each item you get the old condition, its parts, and the note or notes. For each part answer:
- failed: the note says or directly implies that the dataset does not have this, or that its files are silent about it. If the note says that something is missing which the part cannot exist without, the part failed too: without any EEG there is no EEG recorded during sleep.
- not_shown: the note does not settle this part. That includes parts the note says are there, parts it does not mention, and notes that only repeat that the condition as a whole is not met.
Use only the note. Do not guess what such a dataset usually has. Notes can be short; if it is open which part is meant, answer not_shown for each of them.

ITEMS:
{items}

Output only this JSON, with every item and every part once and in order: {{"items": [{{"item": 1, "parts": [{{"part": 1, "answer": "failed|not_shown"}}, ...]}}, ...]}}"""


def ask(batch, model):
    text = "\n\n".join(f"Item {i}\nOld condition: {b['condition']}\nParts:\n" + "\n".join(f"{j}. {p}" for j, p in enumerate(b["parts"], 1)) + "\nNotes:\n" + "\n".join(f"- {n}" for n in b["notes"]) for i, b in enumerate(batch, 1))
    p = PROMPT.format(items=text)
    for extra in ("", "\n\nYour last answer could not be read. Output the JSON only, with every item and part."):
        a = cs.claude(p + extra, M[model])
        try:
            d = json.loads(a[a.index("{"):a.rindex("}") + 1])["items"]; out = [[x["answer"] for x in r["parts"]] for r in d]
            if [r["item"] for r in d] == list(range(1, len(batch) + 1)) and all([x["part"] for x in r["parts"]] == list(range(1, len(b["parts"]) + 1)) for r, b in zip(d, batch)) and all(x in ("failed", "not_shown") for o in out for x in o): return out
        except (ValueError, KeyError, TypeError): pass
    return [["not_shown"] * len(b["parts"]) for b in batch]  # unreadable twice: nothing is shown


def both(items):
    batches = [items[i:i + SIZE] for i in range(0, len(items), SIZE)]
    with ThreadPoolExecutor(cs.WORKERS) as ex: r = {m: [x for b in ex.map(lambda b: ask(b, m), batches) for x in b] for m in M}
    return r


def test():
    T = json.loads((Path(__file__).resolve().parent / "test_reasons.json").read_text()); r = both(T); ok = {m: 0 for m in M}
    for i, t in enumerate(T):
        for m in M:
            good = r[m][i] == t["expected"]; ok[m] += good
            if not good: print(m, "item", i + 1, r[m][i], "expected", t["expected"])
    print({m: f"{v} of {len(T)}" for m, v in ok.items()}, f"${cs.spent:.2f}")


def run(D):
    D = Path(D); op = json.loads((D / "reuse.json").read_text())["open"]; A = collections.defaultdict(list)
    for a in ra.rd(D / "answers.jsonl"):
        if a["run"] != "51359784508": A[a["question"], a["dataset"]].append(a["answers"])
    items = []
    for x in op:
        s = ra.SPLIT[x["question"]]
        for one in x["one_failed"]:
            for i in sorted({i for p in s["parts"] if p["n"] in one for i in p["from"]}):
                if not set(one) <= {p["n"] for p in s["parts"] if i in p["from"]}: continue
                notes = list(dict.fromkeys(" ".join(filter(None, a[str(i)][1:])) for a in A[x["question"], x["dataset"]] if a.get(str(i), [""])[0] == "not_met")); notes = [n.replace("\n", " ") for n in notes if n.strip()]
                if notes: items.append({"pair": [x["question"], x["dataset"]], "n": one, "condition": s["conditions"][i - 1], "parts": [p["text"] for n in one for p in s["parts"] if p["n"] == n], "notes": notes})
    random.Random(cs.SEED + "reasons").shuffle(items); r = both(items); c = collections.Counter(); bad = collections.defaultdict(set)
    for i, t in enumerate(items):
        for n, a, b in zip(t["n"], r["sonnet"][i], r["opus"][i]):
            c["parts"] += 1; c["same answer"] += a == b; c["failed by both"] += a == b == "failed"
            if a == b == "failed": bad[tuple(t["pair"])].add(n)
    left, new = [], []
    for x in op:
        st = {int(k): v for k, v in x["state"].items()}; k = (x["question"], x["dataset"])
        for n in bad[k]: st[n] = "not_met"
        a = ra.label(x["question"], st, x["one_failed"]); c["pairs with a label now" if a else "pairs still open"] += 1
        if a: new.append([*k, a]); c["now " + a + ", before " + x["old"]] += 1
        else:
            u = [p["n"] for p in ra.V6[x["question"]] if p["used"] and p["n"] not in st]; left.append({**x, "state": st, "unknown": u}); c["open conditions"] += len(u)
    (D / "reasons.json").write_text(json.dumps([{**t, "sonnet": r["sonnet"][i], "opus": r["opus"][i]} for i, t in enumerate(items)])); (D / "after.json").write_text(json.dumps({"open": left, "labels": new}))
    print(len(items), "notes read"); [print(v, k) for k, v in c.items()]; print("open pairs by old label", dict(collections.Counter(x["old"] for x in left)), "in", len({x["dataset"] for x in left}), f"datasets | ${cs.spent:.2f}")


if __name__ == "__main__": test() if sys.argv[1] == "test" else run(sys.argv[2])
