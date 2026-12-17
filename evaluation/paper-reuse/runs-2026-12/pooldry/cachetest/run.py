"""Same judge prompt and tools as judge4, Sonnet, with prompt caching on; outputs kept, never overwritten.
Compares cost with judge4's cache-off calls on the same pairs."""
import json, os, subprocess, sys

def _empty_cwd(base, _made={}):
    """A fresh empty folder inside the runs folder for the CLI to start in; removed when the script ends."""
    if base not in _made:
        import atexit, shutil, tempfile
        _made[base] = tempfile.mkdtemp(prefix=".cwd_", dir=base)
        atexit.register(shutil.rmtree, _made[base], True)
    return _made[base]
sys.argv = ["x"]
J4 = os.path.expanduser("~/Desktop/paper-reuse-runs/judge4")
src = open(f"{J4}/run.py").read().split('if "--first" in sys.argv:')[0]
__file__ = f"{J4}/run.py"; exec(src)
PAIRS = json.load(open(f"{J4}/claude_result.json"))["pairs"]
keys = sorted(PAIRS)[:8]
H2 = os.path.dirname(os.path.abspath(sys.modules['__main__'].__dict__.get('__spec__') and '' or '.')) 
out = os.path.expanduser("~/Desktop/paper-reuse-runs/pooldry/cachetest/out"); os.makedirs(out, exist_ok=True)
for key in keys:
    a, b, ds = key.split(); k = f"{a} {b}"
    path = f"{out}/judge_sonnet_{fname(k)}_{ds}.json"
    if os.path.exists(path): continue
    cmd = ["claude", "-p", "--model", "sonnet", "--effort", "medium", "--no-session-persistence", "--strict-mcp-config",
           "--output-format", "json", "--tools", "Bash", "--allowedTools", tool(ds)]
    env = dict(os.environ); env.pop("DISABLE_PROMPT_CACHING", None); env["FORCE_PROMPT_CACHING_5M"] = "1"
    r = subprocess.run(cmd, input=jprompt(k, ds, JUDGE, True), capture_output=True, text=True, cwd=_empty_cwd(R), env=env, timeout=1800)
    d = json.loads(r.stdout)
    if d.get("is_error"): sys.exit(d.get("result"))
    json.dump(d, open(path, "w"))
for key in keys:
    a, b, ds = key.split(); k = f"{a} {b}"
    new = json.load(open(f"{out}/judge_sonnet_{fname(k)}_{ds}.json"))
    old = json.load(open(f"{J4}/out/judge_sonnet_{fname(k)}_{ds}.json"))
    lab = label(k, answers(parse(new["result"]), k))
    print(key, "old $%.3f new $%.3f" % (old["total_cost_usd"], new["total_cost_usd"]), "label", PAIRS[key]["label_sonnet"], "->", lab)
