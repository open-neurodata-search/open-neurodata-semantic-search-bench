"""Section 8 test of rules/condition_rules.md: writer with the condition list, quote check, condition check.

Per paper in rulestest/sample.txt (papers' blanked text: big2/<p>/<p>.checked.txt):
  1. writer (qgen_prompts/task_a_rules.txt), Opus medium as in big2, runs r1 and r2. Identical prompts, so r2
     reads r1's 5-minute prompt cache.
  2. quote check: check_quotes.py for `evidence` and `used`, plus the same matching for every condition's
     quote. Any failure: one retry with the reasons (no cache). After that, code drops failed conditions.
  3. code writes relevant_if / partially_if from the condition list -> final_rN.yaml
  4. checker (qgen_prompts/check_rules.txt) on run r1 only, twice (c1, c2), same input, to measure its agreement
     with itself. c2 reads c1's cache. Model: CHECK_MODEL (default fable), CHECK_EFFORT (default high).
The checker's verdicts are not sent back to the writer in this test: it measures the first pass.

Never overwrites: every call's output is a file, and an existing file is reused.
Usage: python3 run.py            run all papers (PAR=4 in parallel)
       python3 run.py PMC...     run these papers
       python3 run.py --plan     print the calls it would make, no calls
"""
import importlib.util, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

import yaml

def _empty_cwd(base, _made={}):
    """A fresh empty folder inside the runs folder for the CLI to start in; removed when the script ends."""
    if base not in _made:
        import atexit, shutil, tempfile
        _made[base] = tempfile.mkdtemp(prefix=".cwd_", dir=base)
        atexit.register(shutil.rmtree, _made[base], True)
    return _made[base]

RUNS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = f"{RUNS}/rulestest"
BLANK = "/home/paul_johannssen/Desktop/open-neurodata-semantic-search-bench/evaluation/paper-reuse/blanking"
TASK = open(f"{RUNS}/qgen_prompts/task_a_rules.txt").read()
CHECK = open(f"{RUNS}/qgen_prompts/check_rules.txt").read()
LOGS = {"full": f"{RUNS}/full/out/blank_log.jsonl", "new": f"{RUNS}/new/out/blank_log.jsonl"}
CHECK_MODEL = os.environ.get("CHECK_MODEL", "fable")
CHECK_EFFORT = os.environ.get("CHECK_EFFORT", "high")

spec = importlib.util.spec_from_file_location("check_quotes", f"{BLANK}/check_quotes.py")
cq = importlib.util.module_from_spec(spec); spec.loader.exec_module(cq)


def claude(model, effort, prompt, path, cache):
    """One CLI call; output kept in path (JSON) and reused if it exists."""
    if os.path.exists(path):
        return json.load(open(path))["result"]
    env = dict(os.environ, CLAUDE_EFFORT=effort)
    env.pop("FORCE_PROMPT_CACHING_5M", None); env.pop("DISABLE_PROMPT_CACHING", None)
    env["FORCE_PROMPT_CACHING_5M" if cache else "DISABLE_PROMPT_CACHING"] = "1"
    for _ in range(3):
        r = subprocess.run(["claude", "-p", "--model", model, "--effort", effort, "--tools", "",
                            "--no-session-persistence", "--strict-mcp-config", "--output-format", "json"],
                           input=prompt, capture_output=True, text=True, cwd=_empty_cwd(RUNS), env=env, timeout=2400)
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


def load_yaml(path):
    try:
        return yaml.safe_load(open(path)) or {}
    except Exception as e:
        return {"_error": str(e)}


def quote_check(d, run, checked, log):
    """check_quotes.py on evidence/used, then condition quotes. Returns (report, list of failures)."""
    subprocess.run(["python3", "-I", f"{BLANK}/check_quotes.py", checked, f"{d}/questions_{run}.yaml", log,
                    f"{d}/kept_{run}.yaml"], stdout=open(f"{d}/quotes_{run}.json", "w"),
                   stderr=open(f"{d}/quotes_{run}.err", "w"))
    try:
        rep = json.load(open(f"{d}/quotes_{run}.json"))
    except Exception:
        rep = {"details": [], "error": open(f"{d}/quotes_{run}.err").read()[-300:]}
    text = cq.norm(open(checked).read())
    doc = load_yaml(f"{d}/questions_{run}.yaml")
    fails = [x for x in rep.get("details", []) if not x["kept"]]
    if "_error" in doc or "error" in rep:
        fails.append({"output": "not valid YAML", "error": doc.get("_error") or rep.get("error")})
    for i, q in enumerate(doc.get("questions") or []):
        for j, c in enumerate(q.get("conditions") or []):
            bad = []
            if not c.get("quote") or not cq.found(c["quote"], text):
                bad.append("quote not found in the paper")
            if c.get("test") not in ("stated", "necessary"):
                bad.append("test is not stated or necessary")
            if c.get("level") not in ("core", "secondary"):
                bad.append("level is not core or secondary")
            if c.get("test") == "necessary" and not c.get("step"):
                bad.append("necessary without a step")
            if bad:
                fails.append({"question": i, "condition": j, "text": c.get("text"), "problems": bad})
    return rep, fails


def render(d, run, checked):
    """Drop conditions that still fail, write relevant_if / partially_if from the list -> final_rN.yaml."""
    text = cq.norm(open(checked).read())
    kept = load_yaml(f"{d}/kept_{run}.yaml")
    out, dropped = [], []
    for q in kept.get("questions") or []:
        conds = []
        for c in q.get("conditions") or []:
            ok = (c.get("quote") and cq.found(c["quote"], text) and c.get("test") in ("stated", "necessary")
                  and c.get("level") in ("core", "secondary") and (c.get("test") != "necessary" or c.get("step")))
            (conds if ok else dropped).append(c)
        core = [c["text"] for c in conds if c["level"] == "core"]
        sec = [c["text"] for c in conds if c["level"] == "secondary"]
        if not core:
            dropped.append({"question_dropped": q.get("sentence"), "reason": "no core condition left"})
            continue
        q = dict(q, conditions=conds,
                 relevant_if="The dataset meets every one of these: " + "; ".join(core + sec) + ".",
                 partially_if=("The dataset meets every one of these: " + "; ".join(core) +
                               "; but not every one of these: " + "; ".join(sec) + ".") if sec else "")
        out.append(q)
    res = {"pmcid": kept.get("pmcid"), "questions": out}
    if kept.get("no_question"):
        res["no_question"] = kept["no_question"]
    res["dropped_by_code"] = dropped
    yaml.safe_dump(res, open(f"{d}/final_{run}.yaml", "w"), allow_unicode=True, sort_keys=False, width=100)
    return res


def for_checker(final):
    """Only what the checker needs: sentence, used and the numbered conditions (saves tokens)."""
    qs = []
    for i, q in enumerate(final["questions"], 1):
        qs.append({"question": i, "sentence": q["sentence"], "used": q.get("used"),
                   "conditions": [{"condition": j, **{k: c.get(k) for k in ("text", "level", "test", "step", "quote")
                                                      if c.get(k)}} for j, c in enumerate(q["conditions"], 1)]})
    return yaml.safe_dump({"questions": qs}, allow_unicode=True, sort_keys=False, width=1000)


def paper(p, kind):
    d = f"{OUT}/{p}"; os.makedirs(d, exist_ok=True)
    checked = f"{RUNS}/big2/{p}/{p}.checked.txt"
    ctext = open(checked).read()
    log = LOGS["new" if kind == "link_only" else "full"]
    base = TASK + "\n\nThe paper:\n\n" + ctext
    finals = {}
    for run in ("r1", "r2"):
        raw = claude("opus", "medium", base, f"{d}/questions_{run}.json", True)
        if not os.path.exists(f"{d}/questions_{run}_retry.json"):
            open(f"{d}/questions_{run}.yaml", "w").write(fence(raw))
        rep, fails = quote_check(d, run, checked, log)
        if fails and not os.path.exists(f"{d}/questions_{run}_retry.json"):
            json.dump(fails, open(f"{d}/fails_{run}.json", "w"), indent=1, ensure_ascii=False)
            fb = ("Your answer below failed the check. It lists quotes not found in the paper, placeholders in "
                  "`used` that no found quote names, and conditions with a missing or wrong field. Fix only "
                  "these, keep everything else, and give the whole YAML again.\n\nCheck result:\n"
                  + json.dumps(fails, ensure_ascii=False) + "\n\nYour answer:\n" + fence(raw))
            raw = claude("opus", "medium", base + "\n\n" + fb, f"{d}/questions_{run}_retry.json", False)
            open(f"{d}/questions_{run}.yaml", "w").write(fence(raw))
            quote_check(d, run, checked, log)
        finals[run] = render(d, run, checked)
    if finals["r1"]["questions"]:
        prompt = CHECK + "\n\nTHE QUESTIONS:\n" + for_checker(finals["r1"]) + "\n\nTHE PAPER:\n\n" + ctext
        for c in ("c1", "c2"):  # same input; c2 reads c1's cache
            raw = claude(CHECK_MODEL, CHECK_EFFORT, prompt, f"{d}/check_{c}.json", True)
            open(f"{d}/check_{c}.raw", "w").write(raw)
    return p, len(finals["r1"]["questions"]), len(finals["r2"]["questions"])


rows = [l.split("\t") for l in open(f"{OUT}/sample.txt") if l.strip()]
args = [a for a in sys.argv[1:] if a != "--plan"]
if args:
    rows = [r for r in rows if r[0] in args]
if "--plan" in sys.argv:
    print(f"{len(rows)} papers: writer {2 * len(rows)} Opus medium calls (+ retries), "
          f"checker {2 * len(rows)} {CHECK_MODEL} {CHECK_EFFORT} calls (fewer if r1 has no question)")
    sys.exit()
with ThreadPoolExecutor(int(os.environ.get("PAR", "4"))) as ex:
    for p, n1, n2 in ex.map(lambda r: paper(r[0], r[1]), rows):
        print("done", p, "questions r1", n1, "r2", n2, flush=True)
