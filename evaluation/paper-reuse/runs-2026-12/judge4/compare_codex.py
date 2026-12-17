"""Claude two-judge labels (claude_result.json) against Codex's single reviews (codex_remaining.json), pair by pair.
No model calls. Codex pairs whose evidence cites a source outside the dataset files are marked. Prints counts only.
"""
import json, os, re
from collections import Counter

H = os.path.dirname(os.path.abspath(__file__))
cl = json.load(open(f"{H}/claude_result.json"))["pairs"]
cx = {f"{p['question']} {p['dataset']}": p for p in json.load(open(f"{H}/codex_remaining.json"))["pairs"]}
ext = {k for k, p in cx.items() if any(re.search(r"https?://|PMC\d|doi", str(c.get("evidence", ""))) for c in p["conditions"])}
pos = lambda l: l in ("relevant", "partially_relevant")
rows = [(k, cl[k]["label"], cx[k]["label"]) for k in cx if k in cl]
print(f"pairs in both: {len(rows)}; Codex pairs citing outside sources: {len(ext)}")
print("exact label agreement:", sum(a == b for _, a, b in rows), "of", len(rows))
print("relevant-or-partial agreement:", sum(pos(a) == pos(b) for _, a, b in rows), "of", len(rows))
print("crosstab (claude, codex):", dict(Counter((a, b) for _, a, b in rows)))
for k, a, b in rows:
    if a != b:
        print("  differ:", k, "| claude", a, "| codex", b, "| outside source" if k in ext else "")
