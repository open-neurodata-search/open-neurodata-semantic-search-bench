"""Stage 1 summary: report.md, and with --metrics the headline rows appended to ../METRICS.md (once). No model calls."""
import glob, json, os, re, sys
from collections import Counter

H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
res = json.load(open(f"{H}/result.json"))
P = res["pairs"]; CONDS = res["question"]["conditions"]; USED = res["question"]["used"] or []
roles = {l.split("\t")[0]: l.rstrip("\n").split("\t")[1] for l in open(f"{H}/datasets.tsv") if l.strip() and not l.startswith("#")}
n = len(CONDS)


def kappa(xs, ys):
    m = len(xs)
    if not m:
        return float("nan"), float("nan")
    po = sum(x == y for x, y in zip(xs, ys)) / m
    pe = sum((xs.count(c) / m) * (ys.count(c) / m) for c in set(xs) | set(ys))
    return po, ((po - pe) / (1 - pe) if pe < 1 else float("nan"))


def raw(kind, m, ds):
    f = f"{H}/out/{kind}_{m}_{ds}.json" if m else f"{H}/out/{kind}_{ds}.json"
    return json.load(open(f)) if os.path.exists(f) else {}


def parsed(kind, m, ds):
    s = raw(kind, m, ds).get("result", "")
    mm = re.search(r"\{.*\}", s, re.S)
    try:
        return json.loads(mm.group(0)) if mm else {}
    except Exception:
        return {}


cost = Counter(); calls = Counter(); turns = Counter()
for f in glob.glob(f"{H}/out/*.json"):
    k = os.path.basename(f).split("_")[0]; m = os.path.basename(f).split("_")[1] if k != "decide" else "opus"
    d = json.load(open(f)); cost[f"{k}_{m}"] += d.get("total_cost_usd", 0); calls[f"{k}_{m}"] += 1
    turns[f"{k}_{m}"] += d.get("num_turns", 0)
tot = sum(cost.values())

# per-condition can't-tell rate and agreement
ct = {i: Counter() for i in range(1, n + 1)}; xs, ys = [], []; per_cond_k = {}
for i in range(1, n + 1):
    a = [P[d]["opus"].get(str(i)) for d in P]; b = [P[d]["sonnet"].get(str(i)) for d in P]
    for x in a + b:
        ct[i][x] += 1
    xs += a; ys += b
    per_cond_k[i] = kappa(a, b)
po_all, k_all = kappa(xs, ys)
la = [P[d]["label_opus"] for d in P]; lb = [P[d]["label_sonnet"] for d in P]
po_l, k_l = kappa(la, lb)
final_ct = sum(1 for d in P for v in P[d]["final"].values() if v == "cant_tell")

out = ["# Labelling dry run, stage 1: one question, 16 datasets, per-condition judges", "",
       f"Question: \"{res['question']['sentence']}\". Used: {', '.join(USED)}.",
       f"Calls: {sum(calls.values())} ({dict(calls)}). Cost (API-equivalent): ${tot:.2f}. "
       f"Average turns per judge call: opus {turns['judge_opus'] / max(1, calls['judge_opus']):.1f}, sonnet {turns['judge_sonnet'] / max(1, calls['judge_sonnet']):.1f}.", "",
       "## Labels", "", "| dataset | my guess before labels | first readers (opus/sonnet) | judge opus | judge sonnet | disputed conditions | final |",
       "|---|---|---|---|---|---|---|"]
for d in P:
    p = P[d]; f = p["first_reader_flag"]
    out.append(f"| {d} | {roles.get(d, '')} | {'Y' if f.get('opus') else '-'}/{'Y' if f.get('sonnet') else '-'} | {p['label_opus']} | "
               f"{p['label_sonnet']} | {', '.join(map(str, p['disputed'])) or '-'} | **{p['label']}** |")
out += ["", "## Can't tell, per condition (main result)", "",
        "Answers of both judges over all 16 datasets (32 answers per condition).", "",
        "| # | level | condition | met | not met | can't tell | opus vs sonnet agreement, kappa |", "|---|---|---|---|---|---|---|"]
for i, (t, l) in enumerate(CONDS, 1):
    po, k = per_cond_k[i]
    out.append(f"| {i} | {l} | {t} | {ct[i]['met']} | {ct[i]['not_met']} | {ct[i]['cant_tell']} | {po:.0%}, {k:.2f} |")
out += ["", f"All condition answers, opus vs sonnet: agreement {po_all:.0%}, kappa {k_all:.2f}. Labels opus vs sonnet: {po_l:.0%}, kappa {k_l:.2f}. "
        f"Pairs sent to the decider: {sum(1 for d in P if P[d]['disputed'])} of {len(P)}. Can't tell left after the decider: {final_ct}.", ""]

# first-reader misses
miss = [d for d in P if P[d]["label"] in ("relevant", "partially_relevant") and not any(P[d]["first_reader_flag"].values())]
flag_nr = [d for d in P if any(P[d]["first_reader_flag"].values()) and P[d]["label"] == "not_relevant"]
out += ["## First readers", "", f"Flagged by either: {sum(1 for d in P if any(P[d]['first_reader_flag'].values()))}. "
        f"Relevant or partial but flagged by neither (missed): {miss or 'none'}. Flagged but judged not relevant: {len(flag_nr)}.", ""]

# known item
out += ["## Known item", ""]
for u in USED:
    p = P.get(u)
    if not p:
        out.append(f"- {u}: not in the run"); continue
    out.append(f"- {u}: final **{p['label']}** (opus {p['label_opus']}, sonnet {p['label_sonnet']}).")
    for m in ("opus", "sonnet"):
        for c in parsed("judge", m, u).get("conditions", []):
            if c.get("answer") != "met":
                out.append(f"  - {m} condition {c['condition']} ({CONDS[int(c['condition']) - 1][0]}): {c['answer']}; evidence: {c.get('evidence')}; {c.get('why')}")
    for c in parsed("decide", None, u).get("conditions", []):
        out.append(f"  - decider condition {c['condition']}: {c.get('answer')}; evidence: {c.get('evidence')}; {c.get('why')}")

# every non-met answer with evidence, for reading
out += ["", "## Every answer other than met, with evidence", ""]
for d in P:
    for m in ("opus", "sonnet"):
        for c in parsed("judge", m, d).get("conditions", []):
            if c.get("answer") != "met":
                out.append(f"- {d} {m} c{c['condition']} {c['answer']}: {str(c.get('evidence'))[:200]} | {str(c.get('why'))[:200]}")
    for c in parsed("decide", None, d).get("conditions", []):
        out.append(f"- {d} DECIDER c{c['condition']} {c.get('answer')}: {str(c.get('evidence'))[:200]} | {str(c.get('why'))[:200]}")
open(f"{H}/report.md", "w").write("\n".join(out) + "\n")
print("\n".join(out[: out.index("## Every answer other than met, with evidence")]))

if "--metrics" in sys.argv:
    m = open(f"{R}/METRICS.md").read()
    if "judge1/" not in m:
        labels = Counter(P[d]["label"] for d in P)
        sec = ("\n## Labelling stage 1 (judge1/, 1 question, 16 datasets, per-condition judges Opus + Sonnet medium, decider Opus)\n\n"
               "| date | what | n | value | report |\n|---|---|---|---|---|\n"
               + "".join(f"| 2026-12-11 | can't tell, condition {i} ({l}) | 32 answers | {ct[i]['cant_tell']} ({ct[i]['cant_tell'] / 32:.0%}) | judge1/report.md |\n" for i, (t, l) in enumerate(CONDS, 1))
               + f"| 2026-12-11 | condition answers opus vs sonnet | {len(xs)} | {po_all:.0%}, kappa {k_all:.2f} | judge1/report.md |\n"
               f"| 2026-12-11 | labels opus vs sonnet | {len(la)} pairs | {po_l:.0%}, kappa {k_l:.2f} | judge1/report.md |\n"
               f"| 2026-12-11 | pairs sent to decider | {len(P)} | {sum(1 for d in P if P[d]['disputed'])} | judge1/report.md |\n"
               f"| 2026-12-11 | final labels | {len(P)} | {dict(labels)} | judge1/report.md |\n"
               f"| 2026-12-11 | known item (the used dataset) | 1 | {', '.join(P[u]['label'] for u in USED if u in P)} | judge1/report.md |\n"
               f"| 2026-12-11 | first-reader misses (relevant or partial, unflagged) | {len(P)} | {len(miss)} | judge1/report.md |\n")
        m = m.replace("\n## Cost", sec + "\n## Cost", 1).rstrip("\n") + f"\n| 2026-12-11 | judge1/ stage 1 | {sum(calls.values())} | ${tot:.2f} |\n"
        open(f"{R}/METRICS.md", "w").write(m)
        print("METRICS.md updated")
