"""Step 12: the page on which a person labels 100 pooled pairs, without the models' labels.

Usage: human.py QUESTIONS.jsonl POOL_LABELS.jsonl CARDS_DIR PAGE.html --seed S
The seed draws the pairs: from each of the four labels in turn, and within a label from the question with the fewest
pairs so far. digest.py two draws again and stops if other pairs were labelled.
PAGE.html holds the questions, their conditions and the cards, so it stays off the public repository. It holds no label,
doesn't say which engine returned a dataset, and shows no question id, because an id names the paper. It opens from disk, sends nothing anywhere,
and gives human_labels.tsv (question, dataset, label). Printed: counts only, without the labels' shares.
"""
import argparse
import hashlib
import json
import os
import sys
from collections import Counter

import label

HERE = os.path.dirname(os.path.abspath(__file__))
N, CUT = 100, 400_000
LABELS = ("relevant", "partially_relevant", "not_relevant", "unsure")


def pairs(pooled, seed, n=N):
    """n pairs {(question, dataset)} of `pooled` {(question, dataset): row}, or all if there are fewer."""
    left = {l: label.draw([p for p, r in pooled.items() if r["label"] == l], None, seed, key=" ".join) for l in LABELS}
    out, per_question = [], Counter()
    while len(out) < n and any(left.values()):
        for l in LABELS:
            if left[l] and len(out) < n:
                p = min(left[l], key=lambda x: per_question[x[0]])      # the first of these in the seed's order
                left[l].remove(p)
                per_question[p[0]] += 1
                out.append(p)
    return label.draw(out, None, seed + "page", key=" ".join)           # the order must not give the labels away


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for x in ("questions", "labels", "cards", "page"):
        ap.add_argument(x)
    ap.add_argument("--seed", required=True)
    a = ap.parse_args()
    qs = {q["id"]: q for q in label.load(a.questions)}
    drawn = pairs(label.pooled([a.labels]), a.seed)       # as digest.py two draws them
    if not drawn or any(q not in qs or not os.path.exists(f"{a.cards}/{d}.md") for q, d in drawn):
        sys.exit("no pairs, or a pair without its question or card")
    items, cards = [], {}
    for n, (q, d) in enumerate(drawn, 1):
        conds = sorted(qs[q]["conditions"], key=lambda c: c["level"] != "core")     # core first, as the models saw them
        items.append({"id": f"P{n:03d}", "question_id": q, "dataset": d, "question": qs[q]["sentence"],
                      "conditions": [{"text": c["text"], "core": c["level"] == "core"} for c in conds]})
        text = open(f"{a.cards}/{d}.md", encoding="utf-8", errors="replace").read()
        cards[d] = {"text": text[:CUT], "cut": len(text) > CUT}
    draw = hashlib.sha256(json.dumps(drawn).encode()).hexdigest()[:12]
    data = json.dumps({"draw": draw, "pairs": items, "cards": cards}, ensure_ascii=False).replace("<", "\\u003c")
    page = open(f"{HERE}/human_page.html", encoding="utf-8").read().replace("/*DATA*/null", data)
    with open(a.page, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"{len(items)} pairs, {len({q for q, _ in drawn})} questions, {len(cards)} datasets, "
          f"{sum(c['cut'] for c in cards.values())} cards cut, {len(page) // 1024} KB")


if __name__ == "__main__":
    main()
