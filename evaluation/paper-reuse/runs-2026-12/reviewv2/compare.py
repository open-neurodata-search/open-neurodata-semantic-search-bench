"""Step 2 report: reviewer v1 (review.raw) against v2 (review_v2.raw) on big2's 45 papers, same writer output.

Writes review_v2_report.md next to this file. Malformed reviewer JSON is parsed leniently and each repair is
listed in the report; no file is edited.
Usage: python3 compare.py
"""
import json, os, random, re
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.dirname(HERE)
BIG = f"{RUNS}/big2"
repairs = []


def load(path):
    s = open(path, encoding="utf-8").read()
    s = s[s.find("{"):s.rfind("}") + 1]
    try:
        return json.loads(s)
    except json.JSONDecodeError as e:
        t = re.sub(r'"\]\},(\s*"identifying")', r'"],\1', s)  # stray "}" closing an object early
        t = re.sub(r",(\s*[\]}])", r"\1", t)  # trailing commas
        d = json.loads(t)
        repairs.append(f"{os.path.relpath(path, RUNS)}: {e.msg} at char {e.pos}; repaired")
        return d


def clean(v):
    return (v.get("need_real") == "yes" and v.get("sentence_ok") == "yes" and v.get("used_ok") == "yes"
            and not v.get("invented") and not v.get("identifying") and not v.get("rule_break"))


def text_of(x):
    return x if isinstance(x, str) else f"[{x.get('type')}] {x.get('detail')} (quote: {x.get('quote') or '-'})"


rows = [l.split() for l in open(f"{BIG}/sample.txt") if l.strip()]
pairs, missing = [], []
for p, kind in rows:
    if not os.path.exists(f"{BIG}/{p}/review_v2.raw"):
        missing.append(p)
        continue
    v1, v2 = load(f"{BIG}/{p}/review.raw"), load(f"{BIG}/{p}/review_v2.raw")
    for run in ("run1", "run2"):
        a_list, b_list = v1.get(run) or [], v2.get(run) or []
        b_by = {q.get("sentence", "").strip(): q for q in b_list}
        for i, a in enumerate(a_list):
            b = b_by.get(a.get("sentence", "").strip()) or (b_list[i] if i < len(b_list) else None)
            if b is None:
                missing.append(f"{p} {run} q{i + 1}")
                continue
            pairs.append({"pmcid": p, "kind": kind, "run": run, "sentence": a.get("sentence", ""), "v1": a, "v2": b})

n = len(pairs)
pct = lambda k: f"{k} ({k / n:.0%})" if n else "0"
stat = lambda f, ver: sum(1 for x in pairs if f(x[ver]))
measures = [("clean", clean), ("invented detail", lambda v: bool(v.get("invented"))),
            ("identifying detail", lambda v: bool(v.get("identifying"))),
            ("rule break", lambda v: bool(v.get("rule_break"))), ("need real = yes", lambda v: v.get("need_real") == "yes"),
            ("used correct", lambda v: v.get("used_ok") == "yes")]
out = ["# Step 2: reviewer v2 against v1 (big2, same writer output)", "",
       "v1: `bigrun/review_prompt.txt` (Opus 5.5, effort medium from CLI settings). v2: `reviewv2/review_prompt_v2.txt` "
       "(Opus 5.5, effort medium set explicitly). v2 changes only the definition of `invented` to the protocol's rule "
       "(stated reason, or the reported analysis could not have been done without it) and asks for a type per flag.", "",
       f"Questions reviewed by both: {n}. Not matched: {len(missing)} {missing if missing else ''}", "",
       "| | v1 | v2 | v1 yes, v2 no | v1 no, v2 yes |", "|---|---|---|---|---|"]
for name, f in measures:
    a_only = sum(1 for x in pairs if f(x["v1"]) and not f(x["v2"]))
    b_only = sum(1 for x in pairs if f(x["v2"]) and not f(x["v1"]))
    out.append(f"| {name} | {pct(stat(f, 'v1'))} | {pct(stat(f, 'v2'))} | {a_only} | {b_only} |")
out += ["", "`identifying`, `rule_break`, `need_real` and `used` have the same definition in both prompts, so their changes "
        "are run-to-run noise of the reviewer, not an effect of v2. They give a rough floor for how much any v1/v2 "
        "difference can be trusted.", ""]
for kind in ("seen", "link_only"):
    sub = [x for x in pairs if x["kind"] == kind]
    if sub:
        k = len(sub)
        out.append(f"- {kind} ({k} questions): invented v1 {sum(bool(x['v1'].get('invented')) for x in sub) / k:.0%}, "
                   f"v2 {sum(bool(x['v2'].get('invented')) for x in sub) / k:.0%}; clean v1 {sum(clean(x['v1']) for x in sub) / k:.0%}, "
                   f"v2 {sum(clean(x['v2']) for x in sub) / k:.0%}")
types = Counter(x.get("type") if isinstance(x, dict) else "untyped" for p in pairs for x in p["v2"].get("invented") or [])
nflag1 = sum(len(p["v1"].get("invented") or []) for p in pairs)
nflag2 = sum(len(p["v2"].get("invented") or []) for p in pairs)
out += ["", f"Invented flags: v1 {nflag1}, v2 {nflag2}. v2 flags by type: " + ", ".join(f"{k} {v}" for k, v in types.most_common()), ""]
gone = [x for x in pairs if x["v1"].get("invented") and not x["v2"].get("invented")]
new = [x for x in pairs if x["v2"].get("invented") and not x["v1"].get("invented")]
out += [f"## Questions whose invented flag disappeared in v2 ({len(gone)})", ""]
for x in gone:
    out.append(f"- {x['pmcid']} {x['run']}: \"{x['sentence']}\"")
    for f in x["v1"]["invented"]:
        out.append(f"  - v1: {text_of(f)}")
out += ["", f"## Questions newly flagged in v2 ({len(new)})", ""]
for x in new:
    out.append(f"- {x['pmcid']} {x['run']}: \"{x['sentence']}\"")
    for f in x["v2"]["invented"]:
        out.append(f"  - v2: {text_of(f)}")
flips = gone + new
pick = random.Random(0).sample(flips, min(10, len(flips)))
out += ["", "## 10 flipped questions in full (drawn by seed 0)", ""]
for x in pick:
    out += [f"### {x['pmcid']} {x['run']}: \"{x['sentence']}\"", "",
            "v1 invented:", *([f"- {text_of(f)}" for f in x["v1"].get("invented") or []] or ["- (none)"]), "",
            "v2 invented:", *([f"- {text_of(f)}" for f in x["v2"].get("invented") or []] or ["- (none)"]), ""]
out += ["## JSON repairs", ""] + ([f"- {r}" for r in repairs] or ["- none"])
open(f"{HERE}/review_v2_report.md", "w", encoding="utf-8").write("\n".join(out) + "\n")
print("\n".join(out[:20 + 2 * len(measures)]))
