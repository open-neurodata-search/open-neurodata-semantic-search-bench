"""Arm B: the writer of the second 45-paper check, on Opus at high effort, same checked papers; same reviewer.

Usage: python3 run.py ARM_DIR   (reads big2/<PMCID>/<PMCID>.checked.txt). Resumable.
"""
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
BENCH = "/home/paul_johannssen/Desktop/open-neurodata-semantic-search-bench/evaluation/paper-reuse/blanking"
ARM = sys.argv[1]
TASK_A = open(f"{S}/qgen_prompts/task_a_cli.txt").read()
REVIEW = open(f"{S}/bigrun/review_prompt.txt").read()
LOGS = {"full": f"{S}/full/out/blank_log.jsonl", "new": f"{S}/new/out/blank_log.jsonl"}


def claude(model, effort, prompt, path, cache):
    if os.path.exists(path):
        return json.load(open(path))["result"]
    env = dict(os.environ, CLAUDE_EFFORT=effort)
    env["FORCE_PROMPT_CACHING_5M" if cache else "DISABLE_PROMPT_CACHING"] = "1"
    for attempt in range(3):
        r = subprocess.run(["claude", "-p", "--model", model, "--effort", effort, "--tools", "",
                            "--no-session-persistence", "--strict-mcp-config", "--output-format", "json"],
                           input=prompt, capture_output=True, text=True, cwd=_empty_cwd(S), env=env, timeout=1800)
        try:
            d = json.loads(r.stdout)
            if not d.get("is_error") and d.get("result", "").strip():
                json.dump(d, open(path, "w"))
                return d["result"]
        except Exception:
            pass
        open(path + ".err", "w").write((r.stderr or r.stdout)[-500:])
    return ""


def fence(s):
    m = re.search(r"```(?:json|yaml)?\s*\n(.*?)```", s, re.S)
    return m.group(1) if m else s


def quotes(d, checked, run, log):
    subprocess.run(["python3", "-I", f"{BENCH}/check_quotes.py", checked, f"{d}/questions_{run}.yaml", log,
                    f"{d}/final_{run}.yaml"], stdout=open(f"{d}/quotes_{run}.json", "w"),
                   stderr=open(f"{d}/quotes_{run}.err", "w"))
    return json.load(open(f"{d}/quotes_{run}.json"))


def paper(p, kind):
    d = f"{ARM}/{p}"; os.makedirs(d, exist_ok=True)
    checked = f"{S}/big2/{p}/{p}.checked.txt"
    ctext = open(checked).read()
    log = LOGS["new" if kind == "link_only" else "full"]
    for run in ("r1", "r2"):  # identical prompts: r2 reads r1's 5-minute cache
        raw = claude("opus", "high", TASK_A + "\n\nThe paper:\n\n" + ctext, f"{d}/questions_{run}.json", True)
        open(f"{d}/questions_{run}.yaml", "w").write(fence(raw))
        rep = quotes(d, checked, run, log)
        bad = [x for x in rep["details"] if not x["kept"]]
        if bad:
            fb = ("Your answer below failed the quote check. For each failed question: quotes not found in the "
                  "paper, and placeholders in `used` that no found quote names. Fix only these, keep everything "
                  "else, and give the whole YAML again.\n\nCheck result:\n" + json.dumps(bad, ensure_ascii=False)
                  + "\n\nYour answer:\n" + open(f"{d}/questions_{run}.yaml").read())
            raw = claude("opus", "high", TASK_A + "\n\nThe paper:\n\n" + ctext + "\n\n" + fb,
                         f"{d}/questions_{run}_retry.json", False)
            open(f"{d}/questions_{run}.yaml", "w").write(fence(raw))
            quotes(d, checked, run, log)
    q1, q2 = open(f"{d}/questions_r1.yaml").read(), open(f"{d}/questions_r2.yaml").read()
    raw = claude("opus", "medium", REVIEW + "\n\nRUN 1:\n" + q1 + "\n\nRUN 2:\n" + q2 + "\n\nTHE PAPER:\n\n" + ctext,
                 f"{d}/review.json", False)
    open(f"{d}/review.raw", "w").write(raw)
    return p


rows = [l.split() for l in open(f"{ARM}/sample.txt") if l.strip()]
with ThreadPoolExecutor(int(os.environ.get("PAR", "4"))) as ex:
    for p in ex.map(lambda r: paper(*r), rows):
        print("done", p, flush=True)
