"""Judge dry run: first readers on every card, two blind judges on flagged + used pairs, deciding call.

Usage: python3 run_judge.py   (paths below; resumable: existing outputs are reused)
"""
import hashlib, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

def _empty_cwd(base, _made={}):
    """A fresh empty folder inside the runs folder for the CLI to start in; removed when the script ends."""
    if base not in _made:
        import atexit, shutil, tempfile
        _made[base] = tempfile.mkdtemp(prefix=".cwd_", dir=base)
        atexit.register(shutil.rmtree, _made[base], True)
    return _made[base]

S = os.environ.get("PAPER_REUSE_WORK") or sys.exit("set PAPER_REUSE_WORK to the working folder (see runs-2026-12/README.md)")
J, R = f"{S}/jdg", f"{S}/labelling_prompts"
OUT = f"{R}/out"
LOOKUP = f"{R}/lookup.py"
EMPTY = _empty_cwd(S)
PAR = int(os.environ.get("PAR", "8"))
os.makedirs(OUT, exist_ok=True)

FIRST = open(f"{R}/first_reader.txt").read()
JUDGE = open(f"{R}/judge.txt").read()
DECIDE = open(f"{R}/decider.txt").read()
QS = json.load(open(f"{S}/judge_questions.json"))
DS = json.load(open(f"{J}/datasets.json"))


def card(ds):
    p = f"{J}/cards/{ds}.md"
    return open(p).read() if os.path.exists(p) else None


def claude(model, prompt, path, tools=None):
    """Run one call; store the CLI's JSON (result, usage, cost). Returns (result text, record)."""
    if os.path.exists(path):
        rec = json.load(open(path))
        return rec.get("result", ""), rec
    cmd = ["claude", "-p", "--model", model, "--no-session-persistence", "--strict-mcp-config",
           "--output-format", "json"]
    if tools:
        cmd += ["--tools", "Bash", "--allowedTools", tools]
    else:
        cmd += ["--tools", ""]
    rec = {}
    for _ in range(3):
        r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=EMPTY, timeout=1800)
        try:
            rec = json.loads(r.stdout)
        except Exception:
            rec = {"error": (r.stderr or r.stdout)[-500:]}
        if rec.get("result"):
            break
    json.dump(rec, open(path, "w"), ensure_ascii=False)
    return rec.get("result", ""), rec


def parse(s):
    m = re.search(r"\{.*\}", s or "", re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except Exception:
        return None


def need_text(i, q, full):
    t = f"Need {i + 1}: {q['sentence']}"
    if full:
        t += f"\nRelevant if: {q['relevant_if']}\nPartially relevant if: {q['partially_if']}"
    return t


# 1. first readers: every card, all needs (sentence only; the conditions are for the judges)
needs = "\n\n".join(need_text(i, q, False) for i, q in enumerate(QS))
def first(args):
    ds, model = args
    c = card(ds)
    if c is None:
        return ds, model, None
    res, _ = claude(model, FIRST + "\n\nNEEDS:\n\n" + needs + "\n\nCARD:\n\n" + c, f"{OUT}/first_{model}_{ds}.json")
    return ds, model, parse(res)

flags = {}
with ThreadPoolExecutor(PAR) as ex:
    for ds, model, r in ex.map(first, [(d, m) for d in DS for m in ("opus", "sonnet")]):
        for n in (r or {}).get("might_meet", []):
            try:
                flags.setdefault((ds, int(n) - 1), set()).add(model)
            except Exception:
                pass
print("first pass done:", len(flags), "flagged pairs", flush=True)

# 2. judges on flagged pairs and every used pair
pairs = set(flags)
for i, q in enumerate(QS):
    for u in q["used"]:
        if u in DS:
            pairs.add((u, i))
pairs = sorted(pairs)

def judge_prompt(ds, i, head):
    q = QS[i]
    tool = f"{LOOKUP} {ds}"
    return (head.replace("LOOKUP", tool) + "\n\nTHE NEED:\n" + need_text(0, q, True).replace("Need 1: ", "")
            + f"\n\nTHE DATASET: {ds}\n\nCARD:\n\n" + card(ds))

def judge(args):
    ds, i, model = args
    res, _ = claude(model, judge_prompt(ds, i, JUDGE), f"{OUT}/judge_{model}_{ds}_q{i}.json",
                    tools=f"Bash(python3 {LOOKUP} {ds}:*)")
    return ds, i, model, parse(res)

labels = {}
with ThreadPoolExecutor(PAR) as ex:
    for ds, i, model, r in ex.map(judge, [(d, i, m) for d, i in pairs for m in ("opus", "sonnet")]):
        labels.setdefault((ds, i), {})[model] = r
print("judges done:", len(pairs), "pairs", flush=True)

# 3. deciding call where judges disagree or both unsure
def decide(args):
    ds, i = args
    a, b = labels[(ds, i)].get("opus") or {}, labels[(ds, i)].get("sonnet") or {}
    order = [("opus", a), ("sonnet", b)]
    if hashlib.sha256(f"{ds}{i}".encode()).digest()[0] % 2:
        order.reverse()
    ab = "\n".join(f"{n}: {json.dumps(x, ensure_ascii=False)}" for n, (_, x) in zip("AB", order))
    head = JUDGE + "\n\n" + DECIDE + "\n\n" + ab
    res, _ = claude("opus", judge_prompt(ds, i, head), f"{OUT}/decide_{ds}_q{i}.json",
                    tools=f"Bash(python3 {LOOKUP} {ds}:*)")
    return ds, i, parse(res)

todo = [k for k, v in labels.items()
        if (v.get("opus") or {}).get("label") != (v.get("sonnet") or {}).get("label")
        or (v.get("opus") or {}).get("label") == "unsure"]
final = {k: (v.get("opus") or {}).get("label") for k, v in labels.items()}
with ThreadPoolExecutor(PAR) as ex:
    for ds, i, r in ex.map(decide, todo):
        final[(ds, i)] = (r or {}).get("label")
print("deciding done:", len(todo), "pairs", flush=True)

json.dump({"flags": {f"{d}|{i}": sorted(m) for (d, i), m in flags.items()},
           "labels": {f"{d}|{i}": v for (d, i), v in labels.items()},
           "decided": [f"{d}|{i}" for d, i in todo],
           "final": {f"{d}|{i}": v for (d, i), v in final.items()}},
          open(f"{R}/result.json", "w"), indent=1, ensure_ascii=False)
