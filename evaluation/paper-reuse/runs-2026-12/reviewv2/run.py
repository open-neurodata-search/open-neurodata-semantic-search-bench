"""Step 2: reviewer v2 (the protocol's rule for 'invented') on big2's writer output, unchanged inputs.

Writes big2/<PMCID>/review_v2.json (CLI output) and review_v2.raw (the reviewer's text). Never overwrites.
Usage: python3 run.py [PMCID ...]   (default: all of big2/sample.txt)
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

def _empty_cwd(base, _made={}):
    """A fresh empty folder inside the runs folder for the CLI to start in; removed when the script ends."""
    if base not in _made:
        import atexit, shutil, tempfile
        _made[base] = tempfile.mkdtemp(prefix=".cwd_", dir=base)
        atexit.register(shutil.rmtree, _made[base], True)
    return _made[base]

RUNS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROMPT = open(f"{RUNS}/reviewv2/review_prompt_v2.txt").read()


def review(p):
    d = f"{RUNS}/big2/{p}"
    out = f"{d}/review_v2.json"
    if os.path.exists(out):
        return p, "exists"
    q1, q2 = open(f"{d}/questions_r1.yaml").read(), open(f"{d}/questions_r2.yaml").read()
    ctext = open(f"{d}/{p}.checked.txt").read()
    prompt = PROMPT + "\n\nRUN 1:\n" + q1 + "\n\nRUN 2:\n" + q2 + "\n\nTHE PAPER:\n\n" + ctext
    env = dict(os.environ, CLAUDE_EFFORT="medium", DISABLE_PROMPT_CACHING="1")
    for attempt in range(3):
        r = subprocess.run(["claude", "-p", "--model", "opus", "--effort", "medium", "--tools", "",
                            "--no-session-persistence", "--strict-mcp-config", "--output-format", "json"],
                           input=prompt, capture_output=True, text=True, cwd=_empty_cwd(RUNS), env=env, timeout=1800)
        try:
            res = json.loads(r.stdout)
            if not res.get("is_error") and res.get("result", "").strip():
                json.dump(res, open(out, "w"))
                open(f"{d}/review_v2.raw", "w").write(res["result"])
                return p, f"ok ${res['total_cost_usd']:.3f}"
        except Exception:
            pass
        open(out + ".err", "w").write((r.stderr or r.stdout)[-500:])
    return p, "failed"


papers = sys.argv[1:] or [l.split()[0] for l in open(f"{RUNS}/big2/sample.txt") if l.strip()]
with ThreadPoolExecutor(int(os.environ.get("PAR", "4"))) as ex:
    for p, s in ex.map(review, papers):
        print(p, s, flush=True)
