"""Labelling dry run, stage 1: one question, 16 datasets, per-condition judges.

Question: one rulestest2 question (path below). Datasets and the role guessed for each before any label:
datasets.tsv (not published: it names the question's used dataset). Metadata: mirror/ (fetch_meta.py, pinned tag and hexsha per
dataset in mirror/fetch_log.json), meta.sqlite (build_table.py), cards/ (render_card.py); code copied from
branch cards-ci at code/FROM_COMMIT, pybids 0.18.1 in .venv.

Steps (models via the claude CLI, effort medium, outputs in out/, never overwritten):
  1. first readers, Opus and Sonnet: each card against the question's sentence only. Whole-question recall
     filter, as in PROTOCOL.md: no conditions, no per-condition answers.
  2. judges, Opus and Sonnet, blind: the sentence, the numbered condition texts and the card, plus the
     lookup tool for that one dataset. No paper, no quotes, no steps, no levels, nothing about which dataset
     the authors used. In stage 1 every pair is judged, flagged or not, so first-reader misses can be counted.
  3. decider, Opus: only for conditions where the judges' answers differ or both said cant_tell.
  4. code derives the label from the final answers and the levels:
       any core not_met                          -> not_relevant
       else any core cant_tell                   -> unsure
       else every secondary met                  -> relevant
       else (a secondary not_met or cant_tell)   -> partially_relevant
     A secondary that can't be checked counts as not shown, so the pair is partially relevant: a full hit
     needs every condition shown in the files.
Usage: python3 run.py [--plan]
"""
import hashlib, json, os, re, subprocess, sys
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
LOOKUP = f"{H}/lookup.py"
FIRST = open(f"{H}/first_reader.txt").read()
JUDGE = open(f"{H}/judge_conditions.txt").read()
DECIDE = open(f"{H}/decider_conditions.txt").read()
Q = yaml.safe_load(open(f"{R}/rulestest2/PMC12137808/final.yaml"))["questions"][0]
CONDS = [(c["text"], c["level"]) for c in Q["conditions"]]
DS = [l.split("\t")[0] for l in open(f"{H}/datasets.tsv") if l.strip() and not l.startswith("#")]
EFFORT = "medium"


def card(ds):
    return open(f"{H}/cards/{ds}.md").read()


def claude(model, prompt, path, tools=None):
    if os.path.exists(path):
        rec = json.load(open(path)); return rec.get("result", ""), rec
    cmd = ["claude", "-p", "--model", model, "--effort", EFFORT, "--no-session-persistence", "--strict-mcp-config",
           "--output-format", "json"]
    cmd += ["--tools", "Bash", "--allowedTools", tools] if tools else ["--tools", ""]
    env = dict(os.environ, DISABLE_PROMPT_CACHING="1"); env.pop("FORCE_PROMPT_CACHING_5M", None)
    rec = {}
    for _ in range(3):
        r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=_empty_cwd(R), env=env, timeout=1800)
        try:
            rec = json.loads(r.stdout)
        except Exception:
            rec = {"error": (r.stderr or r.stdout)[-500:]}
        if rec.get("result") and not rec.get("is_error"):
            json.dump(rec, open(path, "w"), ensure_ascii=False); break
    return rec.get("result", ""), rec


def parse(s):
    m = re.search(r"\{.*\}", s or "", re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        try:
            return json.loads(re.sub(r",\s*([}\]])", r"\1", m.group(0)))
        except Exception:
            return None


def need(full):
    t = Q["sentence"]
    if full:
        t += "\n\nConditions:\n" + "\n".join(f"{i}. {c}" for i, (c, _) in enumerate(CONDS, 1))
    return t


def label(ans):
    core = [ans.get(i) for i, (_, l) in enumerate(CONDS, 1) if l == "core"]
    sec = [ans.get(i) for i, (_, l) in enumerate(CONDS, 1) if l == "secondary"]
    if "not_met" in core:
        return "not_relevant"
    if "cant_tell" in core or None in core:
        return "unsure"
    return "relevant" if all(a == "met" for a in sec) else "partially_relevant"


def tool(ds):
    return f"Bash(python3 {LOOKUP} {ds}:*)"


def jprompt(ds, head):
    return (head.replace("LOOKUP", f"{LOOKUP} {ds}") + "\n\nTHE NEED:\n" + need(True) + f"\n\nTHE DATASET: {ds}\n\nCARD:\n\n" + card(ds))


if "--plan" in sys.argv:
    print(f"{len(DS)} datasets: first readers {2 * len(DS)}, judges {2 * len(DS)}, decider for disputed pairs")
    sys.exit()

# 1. first readers
def first(a):
    ds, m = a
    res, _ = claude(m, FIRST + "\n\nNEEDS:\n\nNeed 1: " + need(False) + "\n\nCARD:\n\n" + card(ds), f"{OUT}/first_{m}_{ds}.json")
    return ds, m, parse(res)

flags = {}
with ThreadPoolExecutor(4) as ex:
    for ds, m, r in ex.map(first, [(d, m) for d in DS for m in ("opus", "sonnet")]):
        flags.setdefault(ds, {})[m] = 1 in [int(x) for x in (r or {}).get("might_meet", []) if str(x).isdigit()]
print("first readers done", flush=True)

# 2. judges on every pair
def judge(a):
    ds, m = a
    res, rec = claude(m, jprompt(ds, JUDGE), f"{OUT}/judge_{m}_{ds}.json", tool(ds))
    return ds, m, parse(res)

ans = {}
with ThreadPoolExecutor(4) as ex:
    for ds, m, r in ex.map(judge, [(d, m) for d in DS for m in ("opus", "sonnet")]):
        ans.setdefault(ds, {})[m] = {int(c["condition"]): c for c in (r or {}).get("conditions", [])}
print("judges done", flush=True)

# 3. decider on disputed conditions
def decide(ds):
    a, b = ans[ds].get("opus", {}), ans[ds].get("sonnet", {})
    disputed = [i for i in range(1, len(CONDS) + 1)
                if (a.get(i) or {}).get("answer") != (b.get(i) or {}).get("answer")
                or (a.get(i) or {}).get("answer") == "cant_tell"]
    if not disputed:
        return ds, disputed, {}
    order = [a, b] if hashlib.sha256(ds.encode()).digest()[0] % 2 == 0 else [b, a]
    ab = "\n".join(f"{n}: " + json.dumps([x.get(i) for i in disputed], ensure_ascii=False) for n, x in zip("AB", order))
    head = JUDGE + "\n\n" + DECIDE + f"\n\nDisputed conditions: {disputed}\n\n" + ab
    res, _ = claude("opus", jprompt(ds, head), f"{OUT}/decide_{ds}.json", tool(ds))
    return ds, disputed, {int(c["condition"]): c for c in (parse(res) or {}).get("conditions", [])}

result = {}
with ThreadPoolExecutor(4) as ex:
    for ds, disputed, d in ex.map(decide, DS):
        final = {i: (ans[ds]["opus"].get(i) or {}).get("answer") for i in range(1, len(CONDS) + 1)}
        for i in disputed:
            final[i] = (d.get(i) or {}).get("answer")
        result[ds] = {"first_reader_flag": flags[ds], "opus": {i: (c or {}).get("answer") for i, c in ans[ds]["opus"].items()},
                      "sonnet": {i: (c or {}).get("answer") for i, c in ans[ds]["sonnet"].items()},
                      "disputed": disputed, "decider": {i: (c or {}).get("answer") for i, c in d.items()},
                      "final": final, "label_opus": label({i: (c or {}).get("answer") for i, c in ans[ds]["opus"].items()}),
                      "label_sonnet": label({i: (c or {}).get("answer") for i, c in ans[ds]["sonnet"].items()}),
                      "label": label(final)}
json.dump({"question": {"sentence": Q["sentence"], "conditions": CONDS, "used": Q.get("used_accessions")},
           "pairs": result}, open(f"{H}/result.json", "w"), indent=1, ensure_ascii=False)
print("done", flush=True)
