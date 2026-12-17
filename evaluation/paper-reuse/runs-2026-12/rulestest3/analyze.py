"""Checker v3 pass summary: report.md (local, holds condition text) and, with --metrics, numbers only in ../METRICS.md."""
import glob, json, os, re, sys
from collections import Counter

import yaml

H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
rows = [l.rstrip("\n").split("\t") for l in open(f"{H}/sample.txt") if l.strip()]


def ly(f):
    try:
        return yaml.safe_load(open(f)) or {}
    except Exception:
        return {}


def chk(p):
    f = f"{H}/{p}/check_c1.raw"
    if not os.path.exists(f):
        return None
    raw = open(f).read(); s = raw[raw.find("{"): raw.rfind("}") + 1]
    try:
        return json.loads(s)
    except Exception:
        try:
            return json.loads(re.sub(r",\s*([}\]])", r"\1", s))
        except Exception:
            return None


cost = 0.0; calls = Counter()
for f in glob.glob(f"{H}/PMC*/*.json"):
    m = re.search(r"/(check_c1|questions_retryB)\.json$", f)
    if m:
        cost += json.load(open(f)).get("total_cost_usd", 0); calls[m.group(1)] += 1

C = Counter(); fired = []; qfired = 0; nq = 0; papers_fired = set()
for p, kind, role in rows:
    inp = ly(f"{H}/{p}/input.yaml"); a = chk(p)
    if not inp.get("questions") or not a:
        continue
    for qi, q in enumerate(a.get("questions", []), 1):
        nq += 1; anyf = False
        conds = (inp["questions"][qi - 1].get("conditions") or []) if qi <= len(inp["questions"]) else []
        for c in q.get("conditions", []):
            C["conditions"] += 1; C[f"verdict_{c.get('verdict')}"] += 1
            if c.get("uncheckable") == "yes":
                C["uncheckable"] += 1; anyf = True; papers_fired.add(p)
                C[f"uncheckable_{c.get('verdict')}"] += 1
                t = conds[c["condition"] - 1].get("text") if 0 < c["condition"] <= len(conds) else "?"
                fired.append((p, qi, c["condition"], t, c.get("verdict"), c.get("broader"), c.get("why")))
        qfired += anyf
        for k in ("too_broad", "own_data"):
            C[f"{k}_yes"] += (q.get(k) or {}).get("answer") == "yes"
    fin = ly(f"{H}/{p}/final.yaml")
    C["final_questions"] += len(fin.get("questions") or [])

out = ["# Checker v3 pass: checkable-property rule on the rulestest2 questions", "",
       f"Calls: {sum(calls.values())} ({dict(calls)}). Cost: ${cost:.2f}.", "",
       f"Questions checked: {nq}; final questions: {C['final_questions']}.",
       f"Conditions: {C['conditions']}; verdicts keep {C['verdict_keep']}, generalise {C['verdict_generalise']}, delete {C['verdict_delete']}.",
       f"Checkable rule fired (uncheckable=yes): {C['uncheckable']} conditions ({C['uncheckable'] / max(1, C['conditions']):.0%}), "
       f"in {qfired} of {nq} questions, {len(papers_fired)} papers; verdicts on those: generalise {C['uncheckable_generalise']}, "
       f"delete {C['uncheckable_delete']}, keep {C['uncheckable_keep']}.",
       f"too_broad=yes {C['too_broad_yes']}, own_data=yes {C['own_data_yes']}.", "", "## Where it fired", ""]
out += [f"- {p} q{qi} c{ci}: \"{t}\" -> {v}: \"{b}\" ({w})" for p, qi, ci, t, v, b, w in fired] or ["- nowhere"]
open(f"{H}/report.md", "w").write("\n".join(out) + "\n")
print("\n".join(out))

if "--metrics" in sys.argv:
    m = open(f"{R}/METRICS.md").read()
    if "rulestest3/" not in m:
        sec = ("\n## Checker v3 pass (rulestest3/, checkable-property rule, rulestest2's questions, Fable high, one pass)\n\n"
               "| date | what | value | report |\n|---|---|---|---|\n"
               f"| 2026-12-11 | conditions checked; keep / generalise / delete | {C['conditions']}; {C['verdict_keep']} / {C['verdict_generalise']} / {C['verdict_delete']} | rulestest3/report.md |\n"
               f"| 2026-12-11 | checkable rule fired: conditions / questions / papers | {C['uncheckable']} ({C['uncheckable'] / max(1, C['conditions']):.0%}) / {qfired} of {nq} / {len(papers_fired)} | rulestest3/report.md |\n"
               f"| 2026-12-11 | verdicts where it fired: generalise / delete / keep | {C['uncheckable_generalise']} / {C['uncheckable_delete']} / {C['uncheckable_keep']} | rulestest3/report.md |\n"
               f"| 2026-12-11 | final questions | {C['final_questions']} | rulestest3/report.md |\n")
        m = m.replace("\n## Cost", sec + "\n## Cost", 1).rstrip("\n") + f"\n| 2026-12-11 | rulestest3/ checker v3 pass | {sum(calls.values())} | ${cost:.2f} |\n"
        open(f"{R}/METRICS.md", "w").write(m)
        print("METRICS.md updated")
