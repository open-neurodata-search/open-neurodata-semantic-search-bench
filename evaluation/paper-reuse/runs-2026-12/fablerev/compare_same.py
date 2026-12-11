"""Two CLI Fable runs on identical input. Usage: compare_same.py ratings_a.json ratings_b.json. Writes fablerev/compare_same_input.md."""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
import sys
A, B = sys.argv[1], sys.argv[2]
a = json.load(open(f"{H}/{A}"))["ratings"]
b = json.load(open(f"{H}/{B}"))["ratings"]
ids = sorted(set(a) & set(b))
def clean(r): return all(r[k] == v for k, v in [("need_real", "yes"), ("sentence_ok", "yes"), ("invented", "no"), ("identifying", "no"), ("used_ok", "yes")])
def kappa(xs, ys):
    n = len(xs); cats = sorted(set(xs) | set(ys)); po = sum(x == y for x, y in zip(xs, ys)) / n
    pe = sum((xs.count(c) / n) * (ys.count(c) / n) for c in cats)
    return po, (po - pe) / (1 - pe) if pe < 1 else float("nan")
out = ["# Fable 5.2 CLI run a vs run b: identical input, same 30 questions", "", f"Compared: {len(ids)}", "",
       "| field | run a | run b | agreement | kappa |", "|---|---|---|---|---|"]
for f in ["need_real", "sentence_ok", "invented", "identifying", "used_ok", "keep", "clean"]:
    xs = [str(clean(a[i])) if f == "clean" else a[i][f] for i in ids]
    ys = [str(clean(b[i])) if f == "clean" else b[i][f] for i in ids]
    po, k = kappa(xs, ys)
    cnt = lambda v: ", ".join(f"{c} {v.count(c)}" for c in sorted(set(v)))
    out.append(f"| {f} | {cnt(xs)} | {cnt(ys)} | {po:.0%} | {k:.2f} |")
out += ["", "## Disagreements on invented or keep", ""]
for i in ids:
    if a[i]["invented"] != b[i]["invented"] or a[i]["keep"] != b[i]["keep"]:
        out += [f"### {i} {a[i]['pmcid']}: \"{a[i]['sentence']}\"",
                f"- run a: invented={a[i]['invented']} keep={a[i]['keep']}: {a[i].get('invented_which') or ''} | {a[i]['comment']}",
                f"- run b: invented={b[i]['invented']} keep={b[i]['keep']}: {b[i].get('invented_which') or ''} | {b[i]['comment']}", ""]
open(f"{H}/compare_same_input.md", "w").write("\n".join(out) + "\n")
print("\n".join(out[:16]))
