"""v4 on the 29 development papers (rulestest5) against v3 (rulestest3 finals). Only papers status.json marks done.
Writes report.md (local: names papers and quotes reasons); --metrics appends numbers-only rows to METRICS.md.
"""
import glob, json, os, re, sys
from collections import Counter

import yaml

H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
status = json.load(open(f"{H}/status.json")) if os.path.exists(f"{H}/status.json") else {}
done = sorted(p for p, s in status.items() if s == "done")
BARE = re.compile(r"\b(large|larger|largest|large-scale|big|biggish|many|numerous|small|small-scale|smaller|few)\b", re.I)


def y(path):
    try:
        return yaml.safe_load(open(path)) or {}
    except Exception:
        return {}


def chk(p):
    f = f"{H}/{p}/check_c1.raw"
    if not os.path.exists(f):
        return None
    s = open(f).read()
    try:
        return json.loads(s[s.find("{"): s.rfind("}") + 1])
    except Exception:
        return None


C = Counter(); rows = []
for p in done:
    v3 = y(f"{R}/rulestest3/{p}/final.yaml"); v4 = y(f"{H}/{p}/final.yaml") if os.path.exists(f"{H}/{p}/final.yaml") else y(f"{H}/{p}/final_r1.yaml")  # no question: the writer's note is in final_r1
    q3, q4 = v3.get("questions") or [], v4.get("questions") or []
    C["q_v3"] += len(q3); C["q_v4"] += len(q4)
    C["papers_q_v3"] += bool(q3); C["papers_q_v4"] += bool(q4)
    for q in q4:
        cs = q.get("conditions") or []
        C["cond"] += len(cs); C["core"] += sum(c.get("level") == "core" for c in cs)
        C["demoted"] += sum(bool(c.get("demoted_by_code")) for c in cs)
        C["sec_in_sentence"] += sum(c.get("level") == "secondary" and c.get("in_sentence") in (True, "yes") for c in cs)
        C["bare_sentence"] += bool(BARE.search(q.get("sentence") or ""))
        C["single_core"] += sum(c.get("level") == "core" for c in cs) == 1
    for q in q3:
        C["cond_v3"] += len(q.get("conditions") or [])
    for dct in v4.get("dropped_by_code") or []:
        r = str(dct.get("reason", "")) if isinstance(dct, dict) else ""
        if r.startswith("checker c1 too_broad"): C["drop_too_broad"] += 1
        elif r.startswith("checker c1 own_data"): C["drop_own"] += 1
        elif r.startswith("sentence names"): C["drop_q_named"] += 1
        elif r.startswith("names"): C["drop_cond_named"] += 1
        elif "question_dropped" in (dct if isinstance(dct, dict) else {}): C["drop_q_other"] += 1
        else: C["drop_cond_fields"] += 1
    fa = f"{H}/{p}/fails_A.json"
    if os.path.exists(fa):
        a = json.load(open(fa)); C["retryA_papers"] += 1
        for h in a.get("pattern", []):
            pr = h.get("problem", "")
            k = ("comparative" if pr.startswith("relative") else "per_person" if pr.startswith("per-person") else
                 "evaluative" if pr.startswith("evaluative") else "name" if "may name a dataset" in pr else
                 "bare_sentence" if "in the sentence" in pr else "bare_core" if pr.startswith("a bare") else "other")
            C["A_" + k] += 1
        C["A_check"] += len(a.get("check", []))
    k = chk(p)
    for q in (k or {}).get("questions", []):
        for c in q.get("conditions", []):
            C["v_" + str(c.get("verdict"))] += 1; C["v_all"] += 1
            C["level_change"] += c.get("level_ok", "yes") != "yes"
        C["code_mark"] += 0
    lost = bool(q3) and not q4; gained = bool(q4) and not q3
    rows.append((p, len(q3), len(q4), "lost" if lost else "gained" if gained else "",
                 (v4.get("no_question") or "")[:160].replace("\n", " "),
                 "; ".join(str(d.get("reason", ""))[:140] for d in v4.get("dropped_by_code") or [] if isinstance(d, dict) and d.get("reason"))))
cost = 0.0; calls = 0
for f in glob.glob(f"{H}/*/*.json"):
    try:
        d = json.load(open(f))
    except Exception:
        continue
    if isinstance(d, dict) and "total_cost_usd" in d:
        cost += d["total_cost_usd"] or 0; calls += 1

out = [f"# v4 on the development papers: {len(done)} of {len(status) or 29} done", "",
       f"Questions: v3 {C['q_v3']} on {C['papers_q_v3']} papers; v4 {C['q_v4']} on {C['papers_q_v4']} papers.",
       f"Conditions per question: v3 {C['cond_v3'] / max(C['q_v3'], 1):.1f}, v4 {C['cond'] / max(C['q_v4'], 1):.1f}; v4 core {C['core']} of {C['cond']}.",
       f"Dropped by checker: too_broad {C['drop_too_broad']}, own_data {C['drop_own']}. By code: question for a name in the sentence {C['drop_q_named']}, condition for a name {C['drop_cond_named']}, conditions failing quote/fields {C['drop_cond_fields']}.",
       f"Retry A on {C['retryA_papers']} papers: comparative {C['A_comparative']}, per-person {C['A_per_person']}, evaluative {C['A_evaluative']}, name {C['A_name']}, bare in core {C['A_bare_core']}, bare in sentence {C['A_bare_sentence']}, quote/field failures {C['A_check']}.",
       f"Checker verdicts: keep {C['v_keep']}, generalise {C['v_generalise']}, delete {C['v_delete']} of {C['v_all']}; level changed {C['level_change']}.",
       f"Final: bare magnitude demoted by code {C['demoted']}; secondary in sentence {C['sec_in_sentence']}; bare word in sentence {C['bare_sentence']}; single core condition {C['single_core']}.",
       f"Calls {calls}, ${cost:.2f}.", "", "| paper | v3 q | v4 q | change | writer's no_question | dropped |", "|---|---|---|---|---|---|"]
out += [f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]} |" for r in rows]
open(f"{H}/report.md", "w").write("\n".join(out) + "\n")
print("\n".join(out[:9]))

if "--metrics" in sys.argv:
    M = f"{R}/METRICS.md"; s = open(M).read(); d = "2026-12-11"; n = f"{len(done)} papers"
    sec = ["## v4 on the development papers (rulestest5/, against v3 finals)", "",
           "| date | what | n | value | report |", "|---|---|---|---|---|",
           f"| {d} | questions v3 / v4 | {n} | {C['q_v3']} / {C['q_v4']} | rulestest5/report.md |",
           f"| {d} | papers with a question v3 / v4 | {n} | {C['papers_q_v3']} / {C['papers_q_v4']} | rulestest5/report.md |",
           f"| {d} | conditions per question v3 / v4 | {n} | {C['cond_v3'] / max(C['q_v3'], 1):.1f} / {C['cond'] / max(C['q_v4'], 1):.1f} | rulestest5/report.md |",
           f"| {d} | questions dropped by checker: too_broad / own_data | {n} | {C['drop_too_broad']} / {C['drop_own']} | rulestest5/report.md |",
           f"| {d} | dropped by code: question (name in sentence) / condition (name) | {n} | {C['drop_q_named']} / {C['drop_cond_named']} | rulestest5/report.md |",
           f"| {d} | retry A hits: comparative / per-person / evaluative / name / bare in core / bare in sentence | {n} | {C['A_comparative']} / {C['A_per_person']} / {C['A_evaluative']} / {C['A_name']} / {C['A_bare_core']} / {C['A_bare_sentence']} | rulestest5/report.md |",
           f"| {d} | checker verdicts keep / generalise / delete; level changed | {C['v_all']} conditions | {C['v_keep']} / {C['v_generalise']} / {C['v_delete']}; {C['level_change']} | rulestest5/report.md |",
           f"| {d} | final: demoted by code / secondary in sentence / bare word in sentence / single core | {C['q_v4']} questions | {C['demoted']} / {C['sec_in_sentence']} / {C['bare_sentence']} / {C['single_core']} | rulestest5/report.md |",
           f"| {d} | cost | {calls} calls | ${cost:.2f} | rulestest5/report.md |", "", ""]
    mark = "## Hard pairs, part 1"
    assert s.count(mark) == 1
    open(M, "w").write(s.replace(mark, "\n".join(sec) + mark))
