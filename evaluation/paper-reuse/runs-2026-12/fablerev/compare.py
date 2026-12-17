"""Browser Fable ratings vs CLI Fable ratings on the same 30 questions. Writes fablerev/compare_report.md."""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
a = json.load(open(f"{R}/rating/ratings_fable52.json"))["ratings"]
b = json.load(open(f"{H}/ratings_fable52_cli.json"))["ratings"]
ids = sorted(set(a) & set(b))
def clean(r): return all(r[k] == v for k, v in [("need_real", "yes"), ("sentence_ok", "yes"), ("invented", "no"), ("identifying", "no"), ("used_ok", "yes")])
def kappa(xs, ys):
    n = len(xs); cats = sorted(set(xs) | set(ys)); po = sum(x == y for x, y in zip(xs, ys)) / n
    pe = sum((xs.count(c) / n) * (ys.count(c) / n) for c in cats)
    return po, (po - pe) / (1 - pe) if pe < 1 else float("nan")
out = ["# Fable 5.2: browser session vs CLI (effort high), same 30 questions", "", f"Compared: {len(ids)}", "",
       "| field | browser | CLI | agreement | kappa |", "|---|---|---|---|---|"]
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
                f"- browser: invented={a[i]['invented']} keep={a[i]['keep']}: {a[i].get('invented_which') or ''} | {a[i]['comment']}",
                f"- CLI: invented={b[i]['invented']} keep={b[i]['keep']}: {b[i].get('invented_which') or ''} | {b[i]['comment']}", ""]
open(f"{H}/compare_report.md", "w").write("\n".join(out) + "\n")
print("\n".join(out[:16]))
