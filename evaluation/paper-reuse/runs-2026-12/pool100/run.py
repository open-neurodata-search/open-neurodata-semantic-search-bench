"""Depth-100 pooling, judged band by band, to measure what each depth costs and finds.

Pool: for each of the 20 v4 questions, every dataset in the top 100 of any run in runs/*.jsonl, except the
question's used datasets (known items). A pair's band is its best rank over the runs: band 1 = ranks 1-10,
band 2 = 11-20, ... band 10 = 91-100. Bands are judged in order; within a band, in a seeded shuffle.

Judging (judge3's prompts, lookup tools over the full-catalogue table and files, effort medium, prompt
caching on): Sonnet judges every pair; Opus judges the pairs Sonnet does not call not relevant; where their
labels differ, the decider (Opus) answers the disputed conditions. Label by code as in judge2/judge4.

Resumable: finished calls are kept in out/ and reused, never overwritten. A failed call (3 tries), the usage
limit or MAXUSD (new spend per run) stops the run; rerun the same command to go on. --upto N judges bands
1..N only. Local only: outputs name used datasets.
Usage: python3 run.py --pool | --judge [--upto N] | --report     (MAXUSD=... PAR=4)
"""
import glob, hashlib, json, os, random, re, shutil, subprocess, sys, tarfile, threading
from collections import Counter, defaultdict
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
# cards_run/: cards of GitHub run 49334689544 (a link to cards_all/cards), with the files and table rows of the
# pooled datasets fetched by fetch_files.py from the same pinned catalogue. cards_all/ holds the local build of 13 Dec.
CA = f"{R}/cards_run"
OUT = f"{H}/out"; os.makedirs(OUT, exist_ok=True)
MIR = f"{H}/mirror"; os.makedirs(MIR, exist_ok=True)
JUDGE = open(f"{R}/judge3/judge_conditions_v2.txt").read()  # v2: silence in the files is not_met (2026-12-14)
DECIDE = open(f"{R}/judge3/decider_conditions.txt").read()
PAR = int(os.environ.get("PAR", "4"))
MAXUSD = float(os.environ.get("MAXUSD", "1e9"))
SEED = 20261213

RERUN = set(open(f"{R}/rulestest5b/sample.txt").read().split())
QS = []
for p in open(f"{R}/rulestest5/sample.txt").read().split():
    f = f"{R}/{'rulestest5b' if p in RERUN else 'rulestest5'}/{p}/final.yaml"
    if os.path.exists(f"{R}/rulestest6/{p}/final.yaml"):  # v5 checker's edits applied (rulestest6/apply.py, 2026-12-14)
        f = f"{R}/rulestest6/{p}/final.yaml"
    if os.path.exists(f):
        for n, q in enumerate(yaml.safe_load(open(f)).get("questions") or [], 1):
            QS.append((f"{p} q{n}", q))
Q = dict(QS)
USED = {k: set(q.get("used_accessions") or []) for k, q in QS}
ORDER = {k: [i + 1 for i, c in enumerate(q["conditions"]) if c["level"] == "core"]
         + [i + 1 for i, c in enumerate(q["conditions"]) if c["level"] != "core"] for k, q in QS}
LEVEL = {k: {i + 1: c["level"] for i, c in enumerate(q["conditions"])} for k, q in QS}


def setup():
    if not os.path.exists(f"{H}/lookup.py"):
        src = open(f"{R}/judge2/lookup.py").read()
        open(f"{H}/lookup.py", "w").write(src)
    if not os.path.lexists(f"{H}/meta.sqlite"):
        os.symlink(f"{CA}/meta.sqlite", f"{H}/meta.sqlite")
    if not os.path.exists(f"{CA}/meta.sqlite"):
        sys.exit("run fetch_files.py --merge first")


LOOKUP = f"{H}/lookup.py"


UNPACK = threading.Lock()


def ensure_files(ds):
    """lookup.py reads mirror/<ds>/: unpack the dataset's packed files once (untrusted data, never executed)."""
    if os.path.isdir(f"{MIR}/{ds}"):
        return
    tmp = f"{MIR}/.{ds}.part"
    shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    with tarfile.open(f"{CA}/mirror/{ds}.tar.gz") as tf:
        tf.extractall(tmp, filter="data")
    src = f"{tmp}/{ds}"
    if os.path.isdir(src):
        os.replace(src, f"{MIR}/{ds}")
    else:
        os.makedirs(f"{MIR}/{ds}", exist_ok=True)
    shutil.rmtree(tmp, ignore_errors=True)


class Halt(Exception):
    pass


STATE = {"stop": None, "spent": 0.0}
LOCK = threading.Lock()


def claude(model, prompt, path, tools):
    if os.path.exists(path):
        return json.load(open(path)).get("result", "")
    with LOCK:
        if STATE["stop"]:
            raise Halt(STATE["stop"])
        if STATE["spent"] >= MAXUSD:
            STATE["stop"] = f"budget ${MAXUSD:.2f} reached"; raise Halt(STATE["stop"])
    m = re.search(r"(ds\d+):\*", tools or "")
    if m:
        with UNPACK:
            ensure_files(m.group(1))  # only when a call is made: kept outputs need no files (disk space, 15 Dec)
    cmd = ["claude", "-p", "--model", model, "--effort", "medium", "--no-session-persistence", "--strict-mcp-config",
           "--output-format", "json", "--tools", "Bash", "--allowedTools", tools]
    env = dict(os.environ, FORCE_PROMPT_CACHING_5M="1"); env.pop("DISABLE_PROMPT_CACHING", None)
    for _ in range(3):
        r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=_empty_cwd(R), env=env, timeout=2400)
        try:
            d = json.loads(r.stdout)
            if not d.get("is_error") and (d.get("result") or "").strip():
                json.dump(d, open(path, "w"), ensure_ascii=False)
                with LOCK:
                    STATE["spent"] += d.get("total_cost_usd", 0) or 0
                return d["result"]
        except Exception:
            pass
        msg = (r.stderr or r.stdout)[-500:]
        open(path + ".err", "w").write(msg)
        if re.search(r"usage limit|rate limit|limit reached|reset", msg, re.I):
            with LOCK:
                STATE["stop"] = "usage limit: " + msg.strip()[-200:]
            raise Halt(STATE["stop"])
    with LOCK:
        STATE["stop"] = f"call failed 3 times: {os.path.basename(path)}"
    raise Halt(STATE["stop"])


REPAIRS = []


def parse(s, where):
    m = re.search(r"\{.*\}", s or "", re.S)
    if not m:
        REPAIRS.append(f"{where}: no JSON"); return None
    try:
        return json.loads(m.group(0))
    except Exception:
        try:
            r = json.loads(re.sub(r",\s*([}\]])", r"\1", m.group(0))); REPAIRS.append(f"{where}: trailing comma"); return r
        except Exception:
            REPAIRS.append(f"{where}: unparsable"); return None


def need(k, stop):
    lines = [f"{n}. {Q[k]['conditions'][i - 1]['text']}" + (" (stop if not met)" if stop and LEVEL[k][i] == "core" else "")
             for n, i in enumerate(ORDER[k], 1)]
    return Q[k]["sentence"] + "\n\nConditions:\n" + "\n".join(lines)


def jprompt(k, ds, head, stop):
    return (head.replace("LOOKUP", f"{LOOKUP} {ds}") + "\n\nTHE NEED:\n" + need(k, stop) + f"\n\nTHE DATASET: {ds}"
            "\n\nCARD:\n\n" + open(f"{CA}/cards/{ds}.md").read())


def tool(ds):
    return f"Bash(python3 {LOOKUP} {ds}:*)"


def fn(k):
    return k.replace(" ", "_")


def answers(r, k):
    out = {}
    for c in (r or {}).get("conditions", []):
        try:
            n = int(c["condition"])
        except Exception:
            continue
        if 1 <= n <= len(ORDER[k]):
            out[ORDER[k][n - 1]] = c.get("answer")
    return out


def label(k, ans):
    core = [ans.get(i) for i, l in LEVEL[k].items() if l == "core"]
    sec = [ans.get(i) for i, l in LEVEL[k].items() if l != "core"]
    if "not_met" in core:
        return "not_relevant"
    if "cant_tell" in core or None in core or "skipped" in core:
        return "unsure"
    return "relevant" if all(a == "met" for a in sec) else "partially_relevant"


def load_pool():
    return [tuple(x) for x in json.load(open(f"{H}/pool.json"))["pairs"]]


def path(kind, m, k, ds):
    return f"{OUT}/{kind}_{m}_{fn(k)}_{ds}.json" if m else f"{OUT}/{kind}_{fn(k)}_{ds}.json"


def judge_pair(a):
    """Sonnet, then Opus if Sonnet is not 'not relevant', then the decider if their labels differ."""
    k, ds, band = a
    rs = parse(claude("sonnet", jprompt(k, ds, JUDGE, True), path("judge", "sonnet", k, ds), tool(ds)), f"sonnet {k} {ds}")
    ls = label(k, answers(rs, k))
    if ls == "not_relevant":
        return k, ds, ls
    ro = parse(claude("opus", jprompt(k, ds, JUDGE, True), path("judge", "opus", k, ds), tool(ds)), f"opus {k} {ds}")
    a_, b_ = answers(ro, k), answers(rs, k)
    if label(k, a_) == ls:
        return k, ds, ls
    disp = [i for i in ORDER[k] if a_.get(i) not in (None, "skipped") and b_.get(i) not in (None, "skipped")
            and (a_.get(i) != b_.get(i) or a_.get(i) == "cant_tell")]
    if not disp:
        return k, ds, "unsure"
    shown = {i: ORDER[k].index(i) + 1 for i in disp}
    raw = {m: {int(c["condition"]): c for c in (r or {}).get("conditions", []) if str(c.get("condition", "")).isdigit()}
           for m, r in (("opus", ro), ("sonnet", rs))}
    order = ["opus", "sonnet"] if hashlib.sha256(f"{k}{ds}".encode()).digest()[0] % 2 == 0 else ["sonnet", "opus"]
    ab = "\n".join(f"{n}: " + json.dumps([raw[m].get(shown[i]) for i in disp], ensure_ascii=False) for n, m in zip("AB", order))
    head = JUDGE + "\n\n" + DECIDE + f"\n\nDisputed conditions: {sorted(shown.values())}\n\n" + ab
    d = answers(parse(claude("opus", jprompt(k, ds, head, False), path("decide", None, k, ds), tool(ds)), f"decide {k} {ds}"), k)
    final = {i: (d.get(i) if i in disp else a_.get(i) if a_.get(i) == b_.get(i) else b_.get(i)) for i in ORDER[k]}
    return k, ds, label(k, final)


if "--pool" in sys.argv:
    runs = {os.path.basename(f)[:-6]: {json.loads(l)["question"]: json.loads(l)["ranking"] for l in open(f)}
            for f in sorted(glob.glob(f"{H}/runs/*.jsonl"))}
    best = {}
    for name, rr in runs.items():
        for k in Q:
            for r, ds in enumerate(rr.get(k, [])[:100], 1):
                if ds not in USED[k]:
                    best[(k, ds)] = min(best.get((k, ds), 999), r)
    pairs = [(k, ds, (r - 1) // 10 + 1) for (k, ds), r in best.items()]
    rnd = random.Random(SEED)
    pairs = sorted(pairs, key=lambda x: (x[2], rnd.random()))
    if os.path.exists(f"{H}/pool.json"):
        sys.exit("pool.json exists, kept")
    json.dump({"runs": sorted(runs), "pairs": pairs}, open(f"{H}/pool.json", "w"))
    c = Counter(b for _, _, b in pairs)
    print(f"runs {sorted(runs)}; {len(pairs)} pairs; per band {dict(sorted(c.items()))}; "
          f"datasets {len({d for _, d, _ in pairs})}")

if "--judge" in sys.argv:
    setup()
    upto = int(sys.argv[sys.argv.index("--upto") + 1]) if "--upto" in sys.argv else 10
    jobs = [p for p in load_pool() if p[2] <= upto]
    def safe(a):
        try:
            return judge_pair(a)
        except Halt:
            return None
    with ThreadPoolExecutor(PAR) as ex:
        res = list(ex.map(safe, jobs))
    done = [r for r in res if r]
    print(f"bands 1..{upto}: {len(done)} of {len(jobs)} pairs labelled; new spend ${STATE['spent']:.2f}")
    if STATE["stop"]:
        print(f"Stopped: {STATE['stop']}. Rerun the same command to resume.")
    open(f"{H}/repairs.log", "a").write("".join(x + "\n" for x in REPAIRS))

if "--report" in sys.argv:
    setup()
    pool = load_pool()
    rows = defaultdict(lambda: {"pairs": 0, "done": 0, "cost": 0.0, "labels": Counter()})
    found = defaultdict(set)
    for k, ds, b in pool:
        r = rows[b]; r["pairs"] += 1
        files = [path("judge", "sonnet", k, ds), path("judge", "opus", k, ds), path("decide", None, k, ds)]
        r["cost"] += sum(json.load(open(f)).get("total_cost_usd", 0) or 0 for f in files if os.path.exists(f))
        if not os.path.exists(files[0]):
            continue
        rs = answers(parse(json.load(open(files[0]))["result"], ""), k)
        if label(k, rs) != "not_relevant" and not os.path.exists(files[1]):
            continue
        try:
            lab = judge_pair((k, ds, b))[2]  # all calls exist: no new call is made
        except Halt:
            continue
        r["done"] += 1; r["labels"][lab] += 1
    cum = 0.0; cumpos = 0
    print("band | ranks | pairs | labelled | cost | $/pair | relevant / partial / unsure | cum. cost | cum. relevant+partial")
    for b in sorted(rows):
        r = rows[b]; cum += r["cost"]; pos = r["labels"]["relevant"] + r["labels"]["partially_relevant"]; cumpos += pos
        print(f"{b} | {10*b-9}-{10*b} | {r['pairs']} | {r['done']} | ${r['cost']:.2f} | "
              f"${r['cost']/max(r['done'],1):.3f} | {r['labels']['relevant']} / {r['labels']['partially_relevant']} / "
              f"{r['labels']['unsure']} | ${cum:.2f} | {cumpos}")
