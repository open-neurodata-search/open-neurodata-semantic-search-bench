"""Groups of questions that are not independent (protocol 2026-12b, version 8). Prints counts only.

    question_groups.py SENTENCES.jsonl QUESTIONS.jsonl OUT.json

linked:  questions of the same paper, or whose papers used a common dataset (`used`). Intervals are resampled by these groups.
similar: questions whose sentences share at least 70% of their words (common words / all words of both, without the filler words below).
Groups are connected parts: if A goes with B and B with C, all three are one group.
"""
import collections, itertools, json, re, sys
FILLER = set("i need the a an of and or for with from in at to each data ideally would also be there is are participants participant recorded recordings scans who that as on their".split())


def groups(ids, link):
    up = {q: q for q in ids}

    def top(x):
        while up[x] != x: x = up[x]
        return x
    for a, b in itertools.combinations(sorted(ids), 2):
        if link(a, b): up[top(b)] = top(a)
    return {q: top(q) for q in ids}


if __name__ == "__main__":
    rows = {r["question"]: r["sentence"] for r in map(json.loads, open(sys.argv[1]))}; Q = {q["id"]: q for q in map(json.loads, open(sys.argv[2])) if q["id"] in rows}
    w = {q: set(re.findall(r"[a-z0-9]+", s.lower())) - FILLER for q, s in rows.items()}
    out = {"linked": groups(rows, lambda a, b: Q[a]["paper"] == Q[b]["paper"] or bool(set(Q[a]["used"]) & set(Q[b]["used"]))),
           "similar": groups(rows, lambda a, b: len(w[a] & w[b]) >= .7 * len(w[a] | w[b]))}
    json.dump(out, open(sys.argv[3], "w"), indent=1)
    for k, g in out.items():
        n = collections.Counter(g.values()); print(f"{k}: {len(rows)} questions, {len(n)} groups, largest {max(n.values())}, {sum(v for v in n.values() if v > 1)} questions in a group with others")
