"""Labels for the single conditions of version 6 from the answers the judges already gave. No model call. Prints totals only.

    python3 conditions/reuse_answers.py LABELS.jsonl OUT.json     both in a scratch folder (LABELS from the sealed runs)

What an earlier answer shows about the single conditions:
1. A condition that was met has all its parts met. One that failed and was not split fails as it is. One that failed and was split has at least one failed part.
2. The same condition, word for word, answered for the same dataset in another question counts here too, unless the answers differ.
A pair has a label if every way to fill in what is still unknown gives the same one. What is left is written to OUT: for each pair the unknown used
conditions, and the old failed conditions with their parts.
"""
import collections, json, re, sys
from itertools import product
from pathlib import Path
R = Path(__file__).resolve().parent.parent; O = R / "conditions/runs"; rd = lambda p: [json.loads(l) for l in open(p)]
norm = lambda s: re.sub(r"\W+", " ", s.lower()).strip()
V6 = {r["question"]: [p for p in r["parts"]] for r in rd(O / "conditions_v6.jsonl")}; SPLIT = {r["question"]: r for r in rd(O / "split.jsonl")}
gone = {l.split("\t")[0].strip() for l in open(R.parent / "bench-second-version/evaluation/paper-reuse/round/withdrawn.txt") if not l.startswith("#")}


def known(q, answers):
    """({part number: met or not_met}, [parts of which at least one failed])"""
    st, one = {}, []; allp = SPLIT[q]["parts"]
    for i in sorted(answers, key=int):
        if answers[i] == "met":
            for p in allp:
                if int(i) in p["from"]: st[p["n"]] = "met"
    for i in answers:
        if answers[i] == "not_met":
            mine = [p["n"] for p in allp if int(i) in p["from"] and st.get(p["n"]) != "met"]
            if len(mine) == 1: st[mine[0]] = "not_met"
            elif mine: one.append(mine)
    return st, one


def label(q, st, one):
    """The label, or None if it depends on what is unknown."""
    use = [p for p in V6[q] if p["used"]]; need = [p["n"] for p in use if p["result"] == "core"]; wish = [p["n"] for p in use if p["result"] != "core"]
    fail = lambda ns: any(st.get(n) == "not_met" for n in ns)
    left = [[n for n in o if st.get(n) != "met"] for o in one if not any(st.get(n) == "not_met" for n in o)]
    if fail(need) or any(o and set(o) <= set(need) for o in left): return "not_relevant"
    if any(st.get(n) != "met" for n in need): return None
    if fail(wish) or any(o and set(o) <= set(need + wish) for o in left): return "partially_relevant"
    return None if any(st.get(n) != "met" for n in wish) else "relevant"


def main(labels, out):
    rows = [r for r in rd(labels) if r["question"] in V6 and r["dataset"] not in gone]; c = collections.Counter(); S = {}; facts = collections.defaultdict(set)
    text = {q: {p["n"]: p["text"] for p in SPLIT[q]["parts"]} | {p["n"]: p["text"] for p in V6[q]} for q in V6}
    for r in rows:
        st, one = known(r["question"], {k: v for k, v in (r["answers"] or {}).items() if v}); S[r["question"], r["dataset"]] = (st, one)
        for n, a in st.items(): facts[r["dataset"], norm(text[r["question"]][n])].add(a)
    old = {(r["question"], r["dataset"]): r["label"] for r in rows}; c["pairs"] = len(rows); left = []; new = {}; move = collections.Counter()
    for (q, d), (st, one) in S.items():
        a = label(q, st, one)
        if a: c["1 from the pair's own answers"] += 1
        else:
            for p in V6[q]:
                f = facts.get((d, norm(p["text"])))
                if p["n"] not in st and f and len(f) == 1: st[p["n"]] = next(iter(f)); c["answers taken from another question"] += 1
            a = label(q, st, one)
            if a: c["2 with the same condition from another question"] += 1
        if a: new[q, d] = a; move[old[q, d], a] += 1
        else:
            unknown = [p["n"] for p in V6[q] if p["used"] and st.get(p["n"]) != "met" and st.get(p["n"]) != "not_met"]; c["open"] += 1; c["open conditions"] += len(unknown)
            c["open, old label " + old[q, d]] += 1; left.append({"question": q, "dataset": d, "unknown": unknown, "one_failed": one, "state": st, "old": old[q, d]})
    c["same condition, answers differ between questions"] = sum(len(v) > 1 for v in facts.values()); c["conditions with an answer"] = len(facts)
    for k, v in c.items(): print(v, k)
    print("label before -> now:", dict(move)); print("open pairs with", dict(sorted(collections.Counter(len(x["unknown"]) for x in left).items())), "unknown conditions;", "whose old answers hold a failed split condition:", sum(bool(x["one_failed"]) for x in left), "in", len({x["question"] for x in left}), "questions,", len({x["dataset"] for x in left}), "datasets")
    json.dump({"open": left, "labels": [[q, d, a] for (q, d), a in new.items()]}, open(out, "w"))


if __name__ == "__main__": main(*sys.argv[1:3])
