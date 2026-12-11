"""Summarise the section 8 test. Writes rulestest/report.md. No model calls.

Parts: output counts; checker agreement with itself (c1 vs c2); verdicts; and, for reading by hand,
the old narrowing details next to the new conditions, and the Fable-rated cases next to the new questions."""
import glob, json, os, re, sys
from collections import Counter

import yaml

H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
sys.path.insert(0, f"{R}/harm")
from run import parse as parse_lenient

rows = [l.rstrip("\n").split("\t") for l in open(f"{H}/sample.txt") if l.strip()]
repairs = []


def check(p, c):
    f = f"{H}/{p}/check_{c}.raw"
    if not os.path.exists(f):
        return None
    raw = open(f).read()
    s = raw[raw.find("{"): raw.rfind("}") + 1]
    try:
        return json.loads(s)
    except Exception:
        repairs.append(f"{p} check_{c}: trailing commas removed")
        return parse_lenient(raw)


def kappa(xs, ys):
    n = len(xs)
    if not n:
        return float("nan"), float("nan")
    po = sum(x == y for x, y in zip(xs, ys)) / n
    pe = sum((xs.count(c) / n) * (ys.count(c) / n) for c in set(xs) | set(ys))
    return po, ((po - pe) / (1 - pe) if pe < 1 else float("nan"))


cost = 0.0; calls = 0; retries = 0
for f in glob.glob(f"{H}/PMC*/*.json"):
    if re.search(r"/(questions_r\d(_retry)?|check_c\d)\.json$", f):
        d = json.load(open(f)); cost += d.get("total_cost_usd", 0); calls += 1
        retries += f.endswith("_retry.json")

out = ["# Section 8 test: writer with condition rules, checked by Fable 5.2 twice", "",
       f"Papers: {len(rows)}. Calls: {calls} ({retries} retries). Cost (API-equivalent): ${cost:.2f}.", ""]

# output counts
nq = Counter(); noq = []; conds = []; dropped = 0
for p, kind, role in rows:
    for run in ("r1", "r2"):
        f = f"{H}/{p}/final_{run}.yaml"
        if not os.path.exists(f):
            nq[(run, "missing")] += 1; continue
        d = yaml.safe_load(open(f)) or {}
        qs = d.get("questions") or []
        nq[(run, "questions")] += len(qs)
        dropped += len(d.get("dropped_by_code") or [])
        if not qs:
            noq.append((p, role, run, (d.get("no_question") or "").replace("\n", " ")))
        if run == "r1":
            for q in qs:
                conds += q.get("conditions") or []
out += [f"Questions: r1 {nq[('r1', 'questions')]}, r2 {nq[('r2', 'questions')]}. Papers with no question: "
        f"r1 {sum(1 for x in noq if x[2] == 'r1')}, r2 {sum(1 for x in noq if x[2] == 'r2')}. "
        f"Conditions or questions removed by code after the retry: {dropped}.",
        f"r1 conditions: {len(conds)}; level {dict(Counter(c.get('level') for c in conds))}; "
        f"test {dict(Counter(c.get('test') for c in conds))}.", ""]

# checker agreement
v1, v2, q1, q2 = [], [], {k: [] for k in ("main", "missing", "too_broad", "own_data")}, {k: [] for k in ("main", "missing", "too_broad", "own_data")}
per = []
for p, kind, role in rows:
    a, b = check(p, "c1"), check(p, "c2")
    if not a or not b:
        continue
    for qa, qb in zip(a.get("questions", []), b.get("questions", [])):
        ca = {c["condition"]: c for c in qa.get("conditions", [])}
        cb = {c["condition"]: c for c in qb.get("conditions", [])}
        for k in sorted(set(ca) & set(cb)):
            v1.append(ca[k]["verdict"]); v2.append(cb[k]["verdict"])
            per.append((p, role, qa["question"], k, ca[k], cb[k]))
        for k in q1:
            q1[k].append((qa.get(k) or {}).get("answer")); q2[k].append((qb.get(k) or {}).get("answer"))
po, k3 = kappa(v1, v2)
pod, kd = kappa(["keep" if x == "keep" else "not" for x in v1], ["keep" if x == "keep" else "not" for x in v2])
out += ["## Checker against itself (c1 vs c2, same input)", "",
        f"Conditions compared: {len(v1)}. Verdicts c1 {dict(Counter(v1))}, c2 {dict(Counter(v2))}.",
        f"Three verdicts: agreement {po:.0%}, kappa {k3:.2f}. Keep vs not keep: agreement {pod:.0%}, kappa {kd:.2f}.",
        "For comparison: the old reviewer's 'invented' flag agreed 77%, kappa 0.38, between two Fable runs.", ""]
for k in q1:
    pk, kk = kappa(q1[k], q2[k])
    out.append(f"- {k}: c1 {dict(Counter(q1[k]))}, c2 {dict(Counter(q2[k]))}, agreement {pk:.0%}, kappa {kk:.2f}")
out += ["", "Condition verdicts that differ between c1 and c2:", ""]
for p, role, qi, k, ca, cb in per:
    if ca["verdict"] != cb["verdict"]:
        out.append(f"- {p} q{qi} c{k}: c1 {ca['verdict']} ({ca.get('why', '')}) | c2 {cb['verdict']} ({cb.get('why', '')})")

# no-question reasons
out += ["", "## Papers with no question", ""]
for p, role, run, why in noq:
    out.append(f"- {p} [{role}] {run}: {why[:400]}")

# narrowing details vs new conditions
out += ["", "## Old narrowing details next to the new r1 conditions (read by hand)", ""]
for p, kind, role in rows:
    if "narrow" not in role:
        continue
    fa = f"{R}/big2/{p}/harm_a.raw"
    old = [x for x in parse_lenient(open(fa).read())["labels"] if x["harm"] == "narrows"]
    sys.path.insert(0, f"{R}/harm")
    from run import flags
    det = {f["id"]: f["detail"] for f in flags(p)}
    out.append(f"### {p}")
    for x in old:
        out.append(f"- old narrowing: {det.get(x['id'], x['id'])}")
    d = yaml.safe_load(open(f"{H}/{p}/final_r1.yaml")) if os.path.exists(f"{H}/{p}/final_r1.yaml") else {}
    a = check(p, "c1") or {"questions": []}
    verd = {(q["question"], c["condition"]): c["verdict"] for q in a.get("questions", []) for c in q.get("conditions", [])}
    for i, q in enumerate(d.get("questions") or [], 1):
        out.append(f"- new q{i}: \"{q['sentence']}\"")
        for j, c in enumerate(q.get("conditions") or [], 1):
            out.append(f"  - c{j} [{c.get('level')}, {c.get('test')}] {c.get('text')} -> checker c1: {verd.get((i, j), '-')}")
    if not d.get("questions"):
        out.append(f"- new: no question ({(d.get('no_question') or '')[:200]})")
    out.append("")

# Fable-rated cases
key = json.load(open(f"{R}/rating/key.json")); fr = json.load(open(f"{R}/rating/ratings_fable52.json"))["ratings"]
out += ["## Questions Fable rated on 2026-12-11, next to the new r1 questions", ""]
for p, kind, role in rows:
    if "fable_case" not in role:
        continue
    out.append(f"### {p}")
    for qid, k in sorted(key.items()):
        if k["pmcid"] == p:
            r = fr[qid]
            out.append(f"- {qid} old: \"{k['sentence']}\" | Fable: keep={r['keep']}, invented={r['invented']} {r.get('invented_which', '')[:160]} | {r['comment'][:200]}")
    d = yaml.safe_load(open(f"{H}/{p}/final_r1.yaml")) if os.path.exists(f"{H}/{p}/final_r1.yaml") else {}
    for i, q in enumerate(d.get("questions") or [], 1):
        out.append(f"- new q{i}: \"{q['sentence']}\" ({len(q.get('conditions') or [])} conditions: "
                   + "; ".join(c.get("text", "") for c in q.get("conditions") or []) + ")")
    if not d.get("questions"):
        out.append(f"- new: no question ({(d.get('no_question') or '')[:200]})")
    out.append("")
out += ["## JSON repairs", ""] + ([f"- {x}" for x in repairs] or ["- none"])
open(f"{H}/report.md", "w").write("\n".join(out) + "\n")
print("\n".join(out[: out.index("Condition verdicts that differ between c1 and c2:")]))
