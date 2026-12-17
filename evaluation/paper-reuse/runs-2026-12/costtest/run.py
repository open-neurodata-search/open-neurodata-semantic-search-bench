"""Small cost measurement: arms A (opus medium), B (opus high), C (fable high), D (opus high, list + 2 attackers), review."""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

def _empty_cwd(base, _made={}):
    """A fresh empty folder inside the runs folder for the CLI to start in; removed when the script ends."""
    if base not in _made:
        import atexit, shutil, tempfile
        _made[base] = tempfile.mkdtemp(prefix=".cwd_", dir=base)
        atexit.register(shutil.rmtree, _made[base], True)
    return _made[base]
S = os.environ.get("PAPER_REUSE_WORK") or sys.exit("set PAPER_REUSE_WORK to the working folder (see runs-2026-12/README.md)")
OUT = f"{S}/costtest"
T = lambda f: open(f"{S}/{f}").read()
TASK_A, TASK_L, ATT, REV = T("qgen_prompts/task_a_cli.txt"), T("qgen_prompts/task_a_list.txt"), T("qgen_prompts/attack.txt"), T("bigrun/review_prompt.txt")

def call(model, effort, prompt, path, cache):
    if os.path.exists(path):
        return json.load(open(path))
    env = dict(os.environ, CLAUDE_EFFORT=effort)
    env["FORCE_PROMPT_CACHING_5M" if cache else "DISABLE_PROMPT_CACHING"] = "1"
    r = subprocess.run(["claude", "-p", "--model", model, "--effort", effort, "--tools", "", "--no-session-persistence",
                        "--strict-mcp-config", "--output-format", "json"], input=prompt, capture_output=True,
                       text=True, cwd=_empty_cwd(S), env=env, timeout=1800)
    d = json.loads(r.stdout)
    json.dump(d, open(path, "w"))
    return d

def fence(s):
    m = re.search(r"```(?:json|yaml)?\s*\n(.*?)```", s, re.S)
    return m.group(1) if m else s

def paper(p):
    d = f"{OUT}/{p}"; os.makedirs(d, exist_ok=True)
    text = open(f"{S}/big2/{p}/{p}.checked.txt").read()
    arms = {"A": ("opus", "medium", TASK_A), "B": ("opus", "high", TASK_A), "C": ("fable", "high", TASK_A),
            "D": ("opus", "high", TASK_L)}
    for arm, (m, e, task) in arms.items():
        for run in ("r1", "r2"):  # same prompt: r2 reads r1's cache
            res = call(m, e, task + "\n\nThe paper:\n\n" + text, f"{d}/{arm}_{run}.json", True)
            if arm == "D":
                q = fence(res["result"])
                for tag, am in (("ao", "opus"), ("as", "sonnet")):
                    call(am, "high", ATT + "\n\nQUESTIONS:\n" + q + "\n\nTHE PAPER:\n\n" + text,
                         f"{d}/D_{run}_{tag}.json", False)
    q1, q2 = fence(json.load(open(f"{d}/B_r1.json"))["result"]), fence(json.load(open(f"{d}/B_r2.json"))["result"])
    call("opus", "medium", REV + "\n\nRUN 1:\n" + q1 + "\n\nRUN 2:\n" + q2 + "\n\nTHE PAPER:\n\n" + text,
         f"{d}/review.json", False)
    return p

with ThreadPoolExecutor(3) as ex:
    for p in ex.map(paper, sys.argv[1:]):
        print("done", p, flush=True)
