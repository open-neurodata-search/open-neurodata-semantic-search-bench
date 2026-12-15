"""Checker v5 pass on the 20 v4 questions: does the stricter checkable rule (qgen_prompts/check_rules_v5.txt) flag the
conditions that the known-item check could not decide or found not met (judge4/known_result.json, 2026-12-14)?

One checker call per paper with a v4 question (Fable, effort high, caching off, as rulestest3). Checker only:
no writer retry, no new questions; the v4 questions stay as they are. Outputs in out/, kept and never overwritten.
--report compares the checker's uncheckable flags and verdicts with the known-item answers and writes report.md.
Local only: outputs hold question text.
Usage: python3 run.py | --report     (MAXUSD=... PAR=3 optional)
"""
import json, os, re, subprocess, sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import yaml

def _empty_cwd(base, _made={}):
    """A fresh empty folder inside the runs folder for the CLI to start in; removed when the script ends."""
    if base not in _made:
        import atexit, shutil, tempfile
        _made[base] = tempfile.mkdtemp(prefix=".cwd_", dir=base)
        atexit.register(shutil.rmtree, _made[base], True)
    return _made[base]

H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
OUT = f"{H}/out"; os.makedirs(OUT, exist_ok=True)
CHECK = open(f"{R}/qgen_prompts/check_rules_v5.txt").read()
MODEL, EFFORT = os.environ.get("CHECK_MODEL", "fable"), os.environ.get("CHECK_EFFORT", "high")
PAR = int(os.environ.get("PAR", "3")); MAXUSD = float(os.environ.get("MAXUSD", "1e9"))

RERUN = set(open(f"{R}/rulestest5b/sample.txt").read().split())
FIN = {}
for p in open(f"{R}/rulestest5/sample.txt").read().split():
    f = f"{R}/{'rulestest5b' if p in RERUN else 'rulestest5'}/{p}/final.yaml"
    if os.path.exists(f):
        d = yaml.safe_load(open(f))
        if d.get("questions"):
            FIN[p] = d


def for_checker(final):
    qs = []
    for i, q in enumerate(final["questions"], 1):
        qs.append({"question": i, "sentence": q["sentence"], "used": q.get("used"),
                   "conditions": [{"condition": j, **{k: c.get(k) for k in ("text", "level", "test", "step", "quote") if c.get(k)}}
                                  for j, c in enumerate(q["conditions"], 1)]})
    return yaml.safe_dump({"questions": qs}, allow_unicode=True, sort_keys=False, width=1000)


def parse(s):
    m = re.search(r"\{.*\}", s or "", re.S)
    try:
        return json.loads(m.group(0))
    except Exception:
        try:
            return json.loads(re.sub(r",\s*([}\]])", r"\1", m.group(0)))
        except Exception:
            return None


def spent():
    return sum(json.load(open(f"{OUT}/{f}")).get("total_cost_usd", 0) or 0 for f in os.listdir(OUT) if f.endswith(".json"))


def check(p):
    path = f"{OUT}/check_{p}.json"
    if os.path.exists(path):
        return p, "kept"
    if spent() >= MAXUSD:
        return p, "budget"
    prompt = CHECK + "\n\nTHE QUESTIONS:\n" + for_checker(FIN[p]) + "\n\nTHE PAPER:\n\n" + open(f"{R}/big2/{p}/{p}.checked.txt").read()
    env = dict(os.environ, CLAUDE_EFFORT=EFFORT, DISABLE_PROMPT_CACHING="1"); env.pop("FORCE_PROMPT_CACHING_5M", None)
    for _ in range(3):
        r = subprocess.run(["claude", "-p", "--model", MODEL, "--effort", EFFORT, "--tools", "", "--no-session-persistence",
                            "--strict-mcp-config", "--output-format", "json"],
                           input=prompt, capture_output=True, text=True, cwd=_empty_cwd(R), env=env, timeout=2400)
        try:
            d = json.loads(r.stdout)
            if not d.get("is_error") and parse(d.get("result", "")):
                json.dump(d, open(path, "w"), ensure_ascii=False)
                return p, "ok"
        except Exception:
            pass
        msg = (r.stderr or r.stdout)[-500:]
        open(path + ".err", "w").write(msg)
        if re.search(r"usage limit|rate limit|limit reached", msg, re.I):
            return p, "usage limit"
    return p, "failed"


if "--report" not in sys.argv:
    with ThreadPoolExecutor(PAR) as ex:
        for p, s in ex.map(check, sorted(FIN)):
            print(p, s, flush=True)
    print(f"outputs {sum(os.path.exists(f'{OUT}/check_{p}.json') for p in FIN)} of {len(FIN)}; cost ${spent():.2f}")

# report: every condition with the checker's flag and verdict, next to the known-item answers
K = json.load(open(f"{R}/judge4/known_result.json"))["pairs"]
known = {}  # (qid, condition) -> set of answers other than met, over used datasets and judges
for key, e in K.items():
    k = key.rsplit(" ", 1)[0]
    for m in ("opus", "sonnet"):
        for i, a in e[m]["answers"].items():
            if a != "met":
                known.setdefault((k, int(i)), set()).add(a)
rows, miss = [], []
for p in sorted(FIN):
    path = f"{OUT}/check_{p}.json"
    if not os.path.exists(path):
        miss.append(p); continue
    res = parse(json.load(open(path)).get("result", ""))
    for q in res.get("questions", []):
        qn = int(q["question"]); k = f"{p} q{qn}"
        for c in q.get("conditions", []):
            i = int(c["condition"]); cond = FIN[p]["questions"][qn - 1]["conditions"][i - 1]
            rows.append({"q": k, "c": i, "level": cond["level"], "text": cond["text"], "verdict": c.get("verdict"),
                         "uncheckable": c.get("uncheckable"), "broader": c.get("broader"), "why": c.get("why"),
                         "known": sorted(known.get((k, i), []))})
if rows:
    fl = lambda r: r["uncheckable"] == "yes"
    ch = lambda r: r["verdict"] != "keep"
    T = [r for r in rows if r["known"]]; N = [r for r in rows if not r["known"]]
    L = [f"# Checker v5 on the v4 questions, against the known-item check\n",
         f"Papers checked: {len(FIN) - len(miss)} of {len(FIN)}; conditions: {len(rows)}; cost ${spent():.2f}.\n",
         f"- Conditions a used dataset did not clearly meet (known-item check): {len(T)}. Flagged uncheckable: {sum(map(fl, T))}; "
         f"verdict generalise or delete: {sum(map(ch, T))}.",
         f"- Conditions every used dataset met: {len(N)}. Flagged uncheckable: {sum(map(fl, N))}; "
         f"verdict generalise or delete: {sum(map(ch, N))}.",
         f"- Verdicts: {dict(Counter(r['verdict'] for r in rows))}.\n",
         "## Conditions a used dataset did not clearly meet\n",
         "| question | condition | level | known-item answers | uncheckable | verdict | broader |", "|---|---|---|---|---|---|---|"]
    L += [f"| {r['q']} | {r['c']}. {r['text']} | {r['level']} | {', '.join(r['known'])} | {r['uncheckable']} | {r['verdict']} | {r['broader'] or ''} |" for r in T]
    L += ["\n## Other conditions the checker would change\n", "| question | condition | level | uncheckable | verdict | broader | why |", "|---|---|---|---|---|---|---|"]
    L += [f"| {r['q']} | {r['c']}. {r['text']} | {r['level']} | {r['uncheckable']} | {r['verdict']} | {r['broader'] or ''} | {r['why']} |" for r in N if ch(r) or fl(r)]
    open(f"{H}/report.md", "w").write("\n".join(L) + "\n")
    json.dump(rows, open(f"{H}/rows.json", "w"), indent=1, ensure_ascii=False)
    print("\n".join(L[1:5]))
