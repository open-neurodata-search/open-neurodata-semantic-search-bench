"""Score reviewers (v1, v2, harm pass) against the 30 ratings in ratings.json.
Usage: python3 score_rating.py path/to/ratings.json   -> prints and writes rating/score_report_<file name>.md"""
import json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{R}/harm")
from run import parse

rat = json.load(open(sys.argv[1]))["ratings"]
key = json.load(open(f"{R}/rating/key.json"))
norm = lambda s: re.sub(r"\W+", " ", (s or "").lower()).strip()

def find(rev, sentence, run="run1"):
    for i, q in enumerate(rev.get(run) or []):
        if norm(q.get("sentence")) == norm(sentence):
            return i, q
    return None, None

def harm(p, qi):
    f = f"{R}/big2/{p}/harm_a.raw"
    if not os.path.exists(f):
        return set()
    return {x["harm"] for x in parse(open(f).read())["labels"] if x["id"].startswith(f"run1-q{qi}-")}

def clean_rev(q):
    return (q.get("need_real") == "yes" and q.get("sentence_ok") == "yes" and not q.get("invented")
            and not q.get("identifying") and not q.get("rule_break") and q.get("used_ok", "yes") == "yes")

rows, unmatched = [], []
for qid, r in sorted(rat.items()):
    k = key[qid]; p = k["pmcid"]; base = f"{R}/{k['arm']}/{p}"
    v1 = parse(open(f"{base}/review.raw").read())
    i1, q1 = find(v1, k["sentence"])
    q2 = i2 = None
    if k["arm"] == "big2":
        i2, q2 = find(parse(open(f"{base}/review_v2.raw").read()), k["sentence"])
    if q1 is None:
        unmatched.append(f"{qid} {p} v1"); continue
    rclean = (r["need_real"] == "yes" and r["sentence_ok"] == "yes" and r["invented"] == "no"
              and r["identifying"] == "no" and r["used_ok"] == "yes")
    rows.append(dict(qid=qid, arm=k["arm"], pmcid=p, keep=r["keep"],
        r_inv=r["invented"] == "yes", r_id=r["identifying"] == "yes", r_need=r["need_real"] == "yes", r_clean=rclean,
        v1_inv=bool(q1.get("invented")), v1_id=bool(q1.get("identifying")), v1_need=q1.get("need_real") == "yes", v1_clean=clean_rev(q1),
        v2=q2 is not None,
        v2_inv=bool(q2 and q2.get("invented")), v2_id=bool(q2 and q2.get("identifying")), v2_need=bool(q2 and q2.get("need_real") == "yes"),
        v2_clean=bool(q2 and clean_rev(q2)),
        harm=bool(q2 and "narrows" in harm(p, i2)), harm_any=bool(q2 and harm(p, i2) & {"narrows", "describes_chosen_dataset"}),
        r_keep_ok=r["keep"] == "as is"))
    if k["arm"] == "big2" and q2 is None:
        unmatched.append(f"{qid} {p} v2")

def agree(rs, a, b):
    n = len(rs); t = [(x[a], x[b]) for x in rs]
    n11 = sum(x and y for x, y in t); n00 = sum(not x and not y for x, y in t)
    n10 = sum(x and not y for x, y in t); n01 = sum(not x and y for x, y in t)
    po = (n11 + n00) / n; pa = (n11 + n10) / n; pb = (n11 + n01) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    kap = (po - pe) / (1 - pe) if pe < 1 else float("nan")
    return f"| {a} vs {b} | {n} | {po:.0%} | {kap:.2f} | {n11} | {n10} | {n01} | {n00} |"

tag = os.path.splitext(os.path.basename(sys.argv[1]))[0]
out = [f"# Reviewers against the 30 ratings in {tag}", "", f"Matched: {len(rows)}. Unmatched: {unmatched or 'none'}", "",
       "Rater totals: " + ", ".join(f"{f} {sum(x[f] for x in rows)}" for f in ("r_inv", "r_id", "r_need", "r_clean", "r_keep_ok")), "",
       "| pair | n | agreement | kappa | both yes | rater yes only | reviewer yes only | both no |", "|---|---|---|---|---|---|---|---|"]
for f in ("inv", "id", "need", "clean"):
    out.append(agree(rows, f"r_{f}", f"v1_{f}"))
b2 = [x for x in rows if x["v2"]]
for f in ("inv", "id", "need", "clean"):
    out.append(agree(b2, f"r_{f}", f"v2_{f}"))
out.append(agree(b2, "r_inv", "harm"))
out.append(agree(b2, "r_inv", "harm_any"))
b2b = [dict(x, r_notkeep=not x["r_keep_ok"]) for x in b2]
out.append(agree(b2b, "r_notkeep", "harm_any"))
out.append(agree(b2b, "r_notkeep", "v2_inv"))
out += ["", "Rows (rater / v1 / v2 / harm):", ""]
for x in rows:
    out.append(f"- {x['qid']} {x['pmcid']} keep={x['keep']}: invented r={x['r_inv']:d} v1={x['v1_inv']:d}" +
               (f" v2={x['v2_inv']:d} narrows={x['harm']:d} anyharm={x['harm_any']:d}" if x["v2"] else " (v2 n/a)") +
               f"; clean r={x['r_clean']:d} v1={x['v1_clean']:d}" + (f" v2={x['v2_clean']:d}" if x["v2"] else ""))
open(f"{R}/rating/score_report_{tag}.md", "w").write("\n".join(out) + "\n")
print("\n".join(out))
