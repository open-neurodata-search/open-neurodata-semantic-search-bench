"""Summarise rulestest2 (v2 prompts). Writes rulestest2/report.md, counters.json, and the expert sample
(expert/sheet.md for the reviewer, verdicts hidden; expert/key.json). No model calls.
Usage: python3 analyze.py [--metrics]   --metrics appends the headline rows to ../METRICS.md (once)."""
import glob, json, os, random, re, sys
from collections import Counter

import yaml

H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
sys.path.insert(0, H)
PAT = re.compile(r"\b(other than|different from|differs? from|differing from|unlike|independent of|same as|"
                 r"an? different|another)\b|\[DATASET-\d+\]", re.I)
rows = [l.rstrip("\n").split("\t") for l in open(f"{H}/sample.txt") if l.strip()]


def ly(f):
    try:
        return yaml.safe_load(open(f)) or {}
    except Exception:
        return {}


def chk(p, c):
    f = f"{H}/{p}/check_{c}.raw"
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


def kappa(xs, ys):
    n = len(xs)
    if not n:
        return float("nan"), float("nan")
    po = sum(x == y for x, y in zip(xs, ys)) / n
    pe = sum((xs.count(c) / n) * (ys.count(c) / n) for c in set(xs) | set(ys))
    return po, ((po - pe) / (1 - pe) if pe < 1 else float("nan"))


def hits(doc):
    n = 0
    for q in doc.get("questions") or []:
        n += bool(PAT.search(str(q.get("sentence") or "")))
        n += sum(bool(PAT.search(str(c.get("text") or ""))) for c in q.get("conditions") or [] if isinstance(c, dict))
    return n


cost = 0.0; calls = Counter()
for f in glob.glob(f"{H}/PMC*/*.json"):
    m = re.search(r"/(questions_r1|questions_r1_retryA|questions_r1_retryB|check_c1|check_c2)\.json$", f)
    if m:
        cost += json.load(open(f)).get("total_cost_usd", 0); calls[m.group(1)] += 1

C = Counter(); v1, v2 = [], []; qa = {k: ([], []) for k in ("main", "missing", "too_broad", "own_data")}
diffs, noq, gen_rows, pool = [], [], [], {"keep": [], "generalise": [], "delete": []}
names_in_cond = []
for p, kind, role in rows:
    first = ly(f"{H}/{p}/questions_r1_first.yaml"); pre = ly(f"{H}/{p}/final_r1.yaml")
    fin = ly(f"{H}/{p}/final.yaml") if os.path.exists(f"{H}/{p}/final.yaml") else pre
    C["pattern_hits_first"] += hits(first); C["pattern_hits_after_A"] += hits(pre); C["pattern_hits_final"] += hits(fin)
    C["retryA"] += os.path.exists(f"{H}/{p}/questions_r1_retryA.json")
    C["retryA_with_pattern"] += bool(hits(first)) and os.path.exists(f"{H}/{p}/questions_r1_retryA.json")
    C["retryB"] += os.path.exists(f"{H}/{p}/questions_r1_retryB.json")
    for q in pre.get("questions") or []:
        for c in q.get("conditions") or []:
            C["conditions_before_checker"] += 1
            C["from_relative_before_checker"] += bool(c.get("from_relative"))
            C["or_equivalent_before_checker"] += "or equivalent" in str(c.get("text", "")).lower()
    for q in fin.get("questions") or []:
        C["questions_final"] += 1
        for c in q.get("conditions") or []:
            C["conditions_final"] += 1; C[f"final_level_{c.get('level')}"] += 1
            C["from_relative_final"] += bool(c.get("from_relative"))
            C["or_equivalent_final"] += "or equivalent" in str(c.get("text", "")).lower()
            if re.search(r"SEED|MIIR|\bMMI\b|COCO|HCP|UK ?Biobank|ABIDE|ADNI", str(c.get("text", ""))):
                names_in_cond.append((p, c.get("text")))
    C["questions_before_checker"] += len(pre.get("questions") or [])
    if not fin.get("questions"):
        noq.append((p, role, (fin.get("no_question") or "; ".join(str(x.get("reason", "")) for x in
                    fin.get("dropped_by_code") or [] if isinstance(x, dict) and "reason" in x) or "")[:400]))
    for x in fin.get("dropped_by_code") or []:
        if isinstance(x, dict) and "question_dropped" in x:
            C["questions_dropped_by_code"] += 1
    a, b = chk(p, "c1"), chk(p, "c2")
    if pre.get("questions") and a is None:
        C["c1_unparsed"] += 1
    if not a:
        continue
    for qi, q in enumerate(a.get("questions", []), 1):
        for k in ("too_broad", "own_data"):
            C[f"c1_{k}_yes"] += (q.get(k) or {}).get("answer") == "yes"
        C["c1_missing_yes"] += (q.get("missing") or {}).get("answer") == "yes"
        C["c1_main_no"] += (q.get("main") or {}).get("answer") == "no"
        pq = (pre.get("questions") or [{}] * 99)[q["question"] - 1] if q["question"] - 1 < len(pre.get("questions") or []) else {}
        for c in q.get("conditions", []):
            v = c.get("verdict"); C[f"c1_{v}"] += 1
            C["c1_named_instance_yes"] += c.get("named_instance") == "yes"
            C[f"c1_named_instance_{v}"] += c.get("named_instance") == "yes"
            conds = pq.get("conditions") or []
            orig = conds[c["condition"] - 1] if 0 < c["condition"] <= len(conds) else {}
            if v == "generalise":
                gen_rows.append((p, q["question"], orig.get("text"), c.get("broader"), c.get("why")))
            if v in pool and orig:
                pool[v].append({"pmcid": p, "sentence": pq.get("sentence"), "text": orig.get("text"),
                                "level": orig.get("level"), "test": orig.get("test"), "step": orig.get("step"),
                                "quote": orig.get("quote"), "verdict": v, "broader": c.get("broader"),
                                "why": c.get("why")})
    if b:
        for qa_, qb in zip(a.get("questions", []), b.get("questions", [])):
            ca = {c["condition"]: c for c in qa_.get("conditions", [])}; cb = {c["condition"]: c for c in qb.get("conditions", [])}
            for k in sorted(set(ca) & set(cb)):
                v1.append(ca[k].get("verdict")); v2.append(cb[k].get("verdict"))
                if ca[k].get("verdict") != cb[k].get("verdict"):
                    diffs.append(f"- {p} q{qa_['question']} c{k}: c1 {ca[k].get('verdict')} ({ca[k].get('why', '')}) | "
                                 f"c2 {cb[k].get('verdict')} ({cb[k].get('why', '')})")
            for k in qa:
                qa[k][0].append((qa_.get(k) or {}).get("answer")); qa[k][1].append((qb.get(k) or {}).get("answer"))

# adopted generalisations: broader kind's words appear in a final condition of the paper
adopted = 0
for p, qi, old, broader, why in gen_rows:
    fin = ly(f"{H}/{p}/final.yaml")
    words = set(re.findall(r"[a-z]{4,}", str(broader).lower()))
    texts = [str(c.get("text", "")).lower() for q in fin.get("questions") or [] for c in q.get("conditions") or []]
    if words and any(len(words & set(re.findall(r"[a-z]{4,}", t))) >= max(1, len(words) // 2) for t in texts):
        adopted += 1
C["generalise_adopted_in_final"] = adopted

po, k3 = kappa(v1, v2)
pod, kd = kappa(["keep" if x == "keep" else "not" for x in v1], ["keep" if x == "keep" else "not" for x in v2])
C.update({"c1c2_conditions": len(v1)})
json.dump({"counters": dict(C), "cost": round(cost, 2), "calls": dict(calls),
           "c1c2": {"agreement": po, "kappa": k3, "keep_vs_not_agreement": pod, "keep_vs_not_kappa": kd,
                    **{k: dict(zip(("agreement", "kappa"), kappa(*qa[k]))) for k in qa}}},
          open(f"{H}/counters.json", "w"), indent=1)

old = {"questions": "24 (r1)", "noq": "8 of 29", "kappa": "0.92 (98%)", "verdicts": "keep 144, too_specific 10, delete 11 (165)"}
out = ["# Rules test v2: four changes, same 29 papers", "",
       f"Calls: {sum(calls.values())} ({dict(calls)}). Cost (API-equivalent): ${cost:.2f}.", "",
       "| | rulestest (v1 prompts) | rulestest2 (v2) |", "|---|---|---|",
       f"| questions before checker / final | {old['questions']} / - | {C['questions_before_checker']} / {C['questions_final']} |",
       f"| papers with no final question | {old['noq']} | {len(noq)} of {len(rows)} |",
       f"| checker c1 verdicts | {old['verdicts']} | keep {C['c1_keep']}, generalise {C['c1_generalise']}, delete {C['c1_delete']} ({len(v1) or C['c1_keep'] + C['c1_generalise'] + C['c1_delete']}) |",
       f"| c1 vs c2, three verdicts | {old['kappa']} | {k3:.2f} ({po:.0%}) |",
       f"| c1 vs c2, keep vs not | | {kd:.2f} ({pod:.0%}) |", "",
       "## Counters per change", "",
       f"1. generalise: c1 verdicts {C['c1_generalise']}; adopted in a final condition {adopted} (word match, approximate); retry B calls {C['retryB']}.",
       f"2. pattern check: hits in first writer output {C['pattern_hits_first']}; after retry A {C['pattern_hits_after_A']}; in final {C['pattern_hits_final']}. Retry A calls {C['retryA']} ({C['retryA_with_pattern']} with a pattern hit).",
       f"3. relative reasons rewritten (from_relative): before checker {C['from_relative_before_checker']}, final {C['from_relative_final']}.",
       f"4. named instances: c1 named_instance=yes {C['c1_named_instance_yes']} (kept {C['c1_named_instance_keep']}, generalised {C['c1_named_instance_generalise']}, deleted {C['c1_named_instance_delete']}); 'or equivalent' before checker {C['or_equivalent_before_checker']}, final {C['or_equivalent_final']}.",
       f"5. missing (logged only): c1 yes {C['c1_missing_yes']}. Other: main=no {C['c1_main_no']}, too_broad=yes {C['c1_too_broad_yes']}, own_data=yes {C['c1_own_data_yes']}; questions dropped by code {C['questions_dropped_by_code']}.",
       f"Dataset names in final conditions (SEED, MIIR, MMI, COCO, HCP, UK Biobank, ABIDE, ADNI): {names_in_cond or 'none'}.", ""]
for k in qa:
    pk, kk = kappa(*qa[k])
    out.append(f"- {k}: c1 {dict(Counter(qa[k][0]))}, c2 {dict(Counter(qa[k][1]))}, agreement {pk:.0%}, kappa {kk:.2f}")
out += ["", "## Generalise verdicts (c1)", ""] + [f"- {p} q{qi}: \"{o}\" -> \"{b}\" ({w})" for p, qi, o, b, w in gen_rows]
out += ["", "## Verdicts that differ between c1 and c2", ""] + (diffs or ["- none"])
out += ["", "## Papers with no final question", ""] + [f"- {p} [{r}]: {w}" for p, r, w in noq]
out += ["", "## Final questions", ""]
for p, kind, role in rows:
    fin = ly(f"{H}/{p}/final.yaml") if os.path.exists(f"{H}/{p}/final.yaml") else ly(f"{H}/{p}/final_r1.yaml")
    for i, q in enumerate(fin.get("questions") or [], 1):
        out.append(f"- {p} q{i} [{role}]: \"{q.get('sentence')}\"")
        for c in q.get("conditions") or []:
            out.append(f"  - [{c.get('level')}, {c.get('test')}] {c.get('text')}" + (" (from relative)" if c.get("from_relative") else ""))
open(f"{H}/report.md", "w").write("\n".join(out) + "\n")

# expert sample: evenly from deleted, generalised, kept (c1), verdict hidden
rnd = random.Random(20261211); os.makedirs(f"{H}/expert", exist_ok=True)
pick = []
for v in ("delete", "generalise", "keep"):
    pick += rnd.sample(pool[v], min(7, len(pool[v])))
rnd.shuffle(pick)
sheet = ["# Condition check for a neuroscientist", "",
         "Each item is one condition a model wrote for a search question, from a paper that reused open data. "
         "Read the quote (and the paper if needed: PMC id given). Answer for each: does the paper show that the "
         "authors needed a dataset with this property? yes / yes, but a broader kind would do (say which) / no. "
         "Add a sentence why.", ""]
key = {}
for i, x in enumerate(pick, 1):
    sid = f"E{i:02d}"; key[sid] = x
    sheet += [f"## {sid} ({x['pmcid']})", f"- question: {x['sentence']}", f"- condition: {x['text']}",
              f"- claimed: {x['test']}" + (f", needed for: {x['step']}" if x.get("step") else ""),
              f"- quote: \"{x['quote']}\"", "- answer: ", "- why: ", ""]
open(f"{H}/expert/sheet.md", "w").write("\n".join(sheet) + "\n")
json.dump(key, open(f"{H}/expert/key.json", "w"), indent=1, ensure_ascii=False)
print("\n".join(out[:out.index("## Generalise verdicts (c1)")]))
print("expert sample:", Counter(x["verdict"] for x in pick))

if "--metrics" in sys.argv:
    m = open(f"{R}/METRICS.md").read()
    if "rulestest2" not in m:
        agr = (f"| 2026-12-11 | rulestest2 checker v2 c1 vs c2 (Fable high) | identical | condition verdict (keep/generalise/delete) | {len(v1)} cond | {po:.0%} | {k3:.2f} | rulestest2/report.md |\n"
               f"| 2026-12-11 | rulestest2 checker v2 c1 vs c2 | identical | keep vs not | {len(v1)} cond | {pod:.0%} | {kd:.2f} | rulestest2/report.md |\n"
               + "".join(f"| 2026-12-11 | rulestest2 checker v2 c1 vs c2 | identical | {k} | {len(qa[k][0])} q | {kappa(*qa[k])[0]:.0%} | {kappa(*qa[k])[1]:.2f} | rulestest2/report.md |\n" for k in qa))
        sec = ("\n## Rules test v2 (rulestest2/, same 29 papers, v2 prompts, Opus medium writer r1 only, Fable high checker)\n\n"
               "| date | what | value | report |\n|---|---|---|---|\n"
               f"| 2026-12-11 | questions before checker / final | {C['questions_before_checker']} / {C['questions_final']} | rulestest2/report.md |\n"
               f"| 2026-12-11 | papers with no final question | {len(noq)} of {len(rows)} | rulestest2/report.md |\n"
               f"| 2026-12-11 | c1 verdicts keep / generalise / delete | {C['c1_keep']} / {C['c1_generalise']} / {C['c1_delete']} | rulestest2/report.md |\n"
               f"| 2026-12-11 | change 1: generalise verdicts / adopted in final | {C['c1_generalise']} / {adopted} | rulestest2/counters.json |\n"
               f"| 2026-12-11 | change 2: pattern hits first / after retry A / final | {C['pattern_hits_first']} / {C['pattern_hits_after_A']} / {C['pattern_hits_final']} | rulestest2/counters.json |\n"
               f"| 2026-12-11 | change 3: relative reasons rewritten, before checker / final | {C['from_relative_before_checker']} / {C['from_relative_final']} | rulestest2/counters.json |\n"
               f"| 2026-12-11 | change 4: named_instance=yes (kept/generalised/deleted); 'or equivalent' final | {C['c1_named_instance_yes']} ({C['c1_named_instance_keep']}/{C['c1_named_instance_generalise']}/{C['c1_named_instance_delete']}); {C['or_equivalent_final']} | rulestest2/counters.json |\n"
               f"| 2026-12-11 | change 5: missing=yes (logged only) | {C['c1_missing_yes']} | rulestest2/counters.json |\n"
               f"| 2026-12-11 | retries A / B | {C['retryA']} / {C['retryB']} | rulestest2/counters.json |\n")
        lines = m.split("\n## Rules test (rulestest/")
        m = lines[0].rstrip("\n") + "\n" + agr + "\n## Rules test (rulestest/" + lines[1]
        m = m.replace("\n## Cost", sec + "\n## Cost", 1)
        m = m.rstrip("\n") + f"\n| 2026-12-11 | rulestest2/ | {sum(calls.values())} | ${cost:.2f} |\n"
        open(f"{R}/METRICS.md", "w").write(m)
        print("METRICS.md updated")
