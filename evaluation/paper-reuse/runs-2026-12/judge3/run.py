"""Hard pairs, part 1: cross pairs. The catalogue datasets used by the 23 v3 questions (rulestest3), each read
by the first readers (Opus and Sonnet, effort medium, judge2's prompt) against all 23 sentences at once.
A flagged pair whose dataset is used by a different question is a candidate near miss for the judges (part 2,
after the weekly reset). Outputs in out/, never overwritten; local only (they name used datasets).
Usage: python3 run.py --first | --flags
"""
import glob, json, os, re, sys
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
sys.path.insert(0, f"{R}/judge2")
OUT = f"{H}/out"; os.makedirs(OUT, exist_ok=True)
FIRST = open(f"{R}/judge2/first_reader.txt").read()
QS = []
for f in sorted(glob.glob(f"{R}/rulestest3/*/final.yaml")):
    y = yaml.safe_load(open(f))
    for n, q in enumerate(y.get("questions") or [], 1):
        QS.append((f"{y['pmcid']} q{n}", q["sentence"], set(q.get("used_accessions") or [])))
DS = open(f"{H}/used_datasets.txt").read().split()


def claude(model, prompt, path):
    import subprocess
    if os.path.exists(path):
        return json.load(open(path)).get("result", "")
    cmd = ["claude", "-p", "--model", model, "--effort", "medium", "--tools", "", "--no-session-persistence",
           "--strict-mcp-config", "--output-format", "json"]
    env = dict(os.environ, DISABLE_PROMPT_CACHING="1"); env.pop("FORCE_PROMPT_CACHING_5M", None)
    for _ in range(3):
        r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=_empty_cwd(R), env=env, timeout=1800)
        try:
            rec = json.loads(r.stdout)
        except Exception:
            continue
        if rec.get("result") and not rec.get("is_error"):
            json.dump(rec, open(path, "w"), ensure_ascii=False); return rec["result"]
    return ""


def parse(s):
    m = re.search(r"\{.*\}", s or "", re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except Exception:
        return None


if "--first" in sys.argv:
    needs = "\n\n".join(f"Need {i}: {s}" for i, (_, s, _) in enumerate(QS, 1))
    def first(a):
        ds, m = a
        claude(m, FIRST + "\n\nNEEDS:\n\n" + needs + "\n\nCARD:\n\n" + open(f"{H}/cards/{ds}.md").read(), f"{OUT}/first_{m}_{ds}.json")
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(first, [(d, m) for d in DS for m in ("opus", "sonnet")]))

if "--flags" in sys.argv or "--first" in sys.argv:
    rows = []
    for ds in DS:
        got = {}
        for m in ("opus", "sonnet"):
            p = f"{OUT}/first_{m}_{ds}.json"
            r = parse(json.load(open(p)).get("result", "")) if os.path.exists(p) else None
            got[m] = {int(x) for x in (r or {}).get("might_meet", []) if str(x).isdigit()}
        for i, (qid, _, used) in enumerate(QS, 1):
            f = {m: i in got[m] for m in got}
            who = [m for m in f if f[m]]
            rows.append({"question": qid, "dataset": ds, "own": ds in used, "flags": f,
                         "readers": "both" if len(who) == 2 else (who[0] if who else "none")})
    json.dump(rows, open(f"{H}/flags.json", "w"), indent=1)
    own = [r for r in rows if r["own"]]; cross = [r for r in rows if not r["own"]]
    fl = lambda rs, m=None: sum((r["flags"][m] if m else any(r["flags"].values())) for r in rs)
    cost = sum(json.load(open(f)).get("total_cost_usd", 0) or 0 for f in glob.glob(f"{OUT}/first_*.json"))
    print(f"{len(QS)} questions x {len(DS)} datasets. Own (used) pairs flagged: {fl(own)}/{len(own)}. "
          f"Cross pairs flagged: opus {fl(cross,'opus')}, sonnet {fl(cross,'sonnet')}, either {fl(cross)} of {len(cross)}. "
          f"Calls {len(glob.glob(f'{OUT}/first_*.json'))}, ${cost:.2f}")
    from collections import Counter
    print("cross pairs by readers:", dict(Counter(r["readers"] for r in cross)))
