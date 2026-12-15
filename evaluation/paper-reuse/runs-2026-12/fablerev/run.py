"""CLI Fable 5.2 (effort high) rates the 30 questions of rating/rate.html, one call per paper,
with the page's text (big2/<p>/<p>.checked.txt), the page's question fields and the page's form wording.
Writes fablerev/out/<PMCID>.json and .raw; never overwrites. merge -> fablerev/ratings_fable52_cli.json"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import yaml

def _empty_cwd(base, _made={}):
    """A fresh empty folder inside the runs folder for the CLI to start in; removed when the script ends."""
    if base not in _made:
        import atexit, shutil, tempfile
        _made[base] = tempfile.mkdtemp(prefix=".cwd_", dir=base)
        atexit.register(shutil.rmtree, _made[base], True)
    return _made[base]
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = f"{R}/fablerev"
O = os.environ.get("RUN", "out")  # RUN=out_b for the same-input rerun
os.makedirs(f"{H}/{O}", exist_ok=True)
PROMPT = open(f"{H}/prompt.txt").read()
key = json.load(open(f"{R}/rating/key.json"))
by = {}
for qid, k in sorted(key.items()):
    fin = yaml.safe_load(open(f"{R}/{k['arm']}/{k['pmcid']}/final_r1.yaml"))
    q = next(x for x in fin["questions"] if x["sentence"] == k["sentence"])
    by.setdefault(k["pmcid"], []).append({"id": qid, "sentence": q["sentence"], "relevant_if": q.get("relevant_if", ""),
        "partially_if": q.get("partially_if", ""), "used": q.get("used") or [], "why_this_need": q.get("why_this_need", ""),
        "evidence": q.get("evidence") or []})

def rate(p):
    out = f"{H}/{O}/{p}.json"
    if os.path.exists(out):
        return p, "exists"
    prompt = PROMPT + "\n\nQUESTIONS:\n" + yaml.safe_dump(by[p], allow_unicode=True, sort_keys=False, width=1000) + \
        "\n\nTHE PAPER:\n\n" + open(f"{R}/big2/{p}/{p}.checked.txt").read()
    env = dict(os.environ, CLAUDE_EFFORT="high", DISABLE_PROMPT_CACHING="1")
    for _ in range(3):
        r = subprocess.run(["claude", "-p", "--model", "fable", "--effort", "high", "--tools", "", "--no-session-persistence",
                            "--strict-mcp-config", "--output-format", "json"], input=prompt, capture_output=True, text=True,
                           cwd=_empty_cwd(R), env=env, timeout=2400)
        try:
            res = json.loads(r.stdout)
            if not res.get("is_error") and res.get("result", "").strip():
                json.dump(res, open(out, "w")); open(f"{H}/{O}/{p}.raw", "w").write(res["result"])
                return p, f"ok {len(by[p])}q ${res['total_cost_usd']:.3f} model={list(res.get('modelUsage',{}))}"
        except Exception:
            pass
        open(out + ".err", "w").write((r.stderr or r.stdout)[-500:])
    return p, "failed"

if sys.argv[1:] == ["merge"]:
    allr = {}
    for p in by:
        raw = open(f"{H}/{O}/{p}.raw").read(); d = json.loads(raw[raw.find("{"): raw.rfind("}") + 1])
        for qid, v in d.items():
            allr[qid] = dict(v, pmcid=key[qid]["pmcid"], sentence=key[qid]["sentence"])
    json.dump({"rater": "claude-fable-5-2 via claude CLI, effort high", "ratings": allr}, open(f"{H}/ratings_fable52_cli{'' if O == 'out' else '_' + O}.json", "w"), indent=1)
    print(len(allr), "ratings merged")
else:
    papers = sys.argv[1:] or list(by)
    with ThreadPoolExecutor(4) as ex:
        for p, s in ex.map(rate, papers):
            print(p, s, flush=True)
