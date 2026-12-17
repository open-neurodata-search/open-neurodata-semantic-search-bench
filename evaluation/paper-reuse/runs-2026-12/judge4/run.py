"""Hard pairs on the frozen v4 questions (rulestest5, with rulestest5b for the papers it reran).

The catalogue datasets used by the v4 questions (cards, metadata and files from judge3/) are each read by the
first readers (Opus and Sonnet, effort medium, judge2's prompt) against all v4 sentences at once. Every cross
pair (a question with a dataset used by another question) flagged by either reader goes to both judges (Opus and
Sonnet, blind, judge3's prompts with the count field); the decider (Opus) answers only where their labels differ.
Code derives the labels as in judge2 and writes claude_result.json (result.json is Codex's mixed file).

Resumable: every finished call is kept in out/ and reused, never overwritten. A failed call (3 tries), the usage
limit or MAXUSD (new spend per run, env) stops the run cleanly; rerun the same command to go on.
Local only: outputs name used datasets.
--known: the known-item check. Opus and Sonnet judge every used dataset of its own question on all conditions,
no stopping, no decider (as judge2 --known), with prompt caching on. Writes known_result.json.
Usage: python3 run.py --first | --plan | --judge | --known     (MAXUSD=... PAR=4 optional)
"""
import glob, hashlib, json, os, re, subprocess, sys, threading
from collections import Counter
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
J3 = f"{R}/judge3"
OUT = f"{H}/out"; os.makedirs(OUT, exist_ok=True)
LOOKUP = f"{R}/judge2/lookup.py"  # copied to H with judge3's table and files, see setup()
FIRST = open(f"{R}/judge2/first_reader.txt").read()
JUDGE = open(f"{J3}/judge_conditions.txt").read()
DECIDE = open(f"{J3}/decider_conditions.txt").read()
EFFORT = "medium"
PAR = int(os.environ.get("PAR", "4"))
MAXUSD = float(os.environ.get("MAXUSD", "1e9"))
CACHE = "--known" in sys.argv  # --first and --judge ran with prompt caching off

# the v4 questions, fixed order
RERUN = set(open(f"{R}/rulestest5b/sample.txt").read().split())
QS = []  # (qid, question dict)
for p in open(f"{R}/rulestest5/sample.txt").read().split():
    f = f"{R}/{'rulestest5b' if p in RERUN else 'rulestest5'}/{p}/final.yaml"
    if os.path.exists(f):
        for n, q in enumerate(yaml.safe_load(open(f)).get("questions") or [], 1):
            QS.append((f"{p} q{n}", q))
Q = dict(QS)
QIDS = [k for k, _ in QS]
USED = {k: set(q.get("used_accessions") or []) for k, q in QS}
DS = sorted(set().union(*USED.values()))
ORDER = {k: [i + 1 for i, c in enumerate(q["conditions"]) if c["level"] == "core"]
         + [i + 1 for i, c in enumerate(q["conditions"]) if c["level"] != "core"] for k, q in QS}
LEVEL = {k: {i + 1: c["level"] for i, c in enumerate(q["conditions"])} for k, q in QS}


def setup():
    """lookup.py reads meta.sqlite and mirror/ next to itself: point it at judge3's copies."""
    global LOOKUP
    for n in ("meta.sqlite", "mirror", "cards"):
        if not os.path.lexists(f"{H}/{n}"):
            os.symlink(f"{J3}/{n}", f"{H}/{n}")
    if not os.path.exists(f"{H}/lookup.py"):
        open(f"{H}/lookup.py", "w").write(open(f"{R}/judge2/lookup.py").read())
    LOOKUP = f"{H}/lookup.py"
    missing = [d for d in DS if not os.path.exists(f"{H}/cards/{d}.md")]
    if missing:
        sys.exit(f"no card for {missing}")


class Halt(Exception):
    pass


STATE = {"stop": None, "spent": 0.0}
LOCK = threading.Lock()


def claude(model, prompt, path, tools=None):
    """One CLI call; output kept in path and reused. Raises Halt instead of returning nothing."""
    if os.path.exists(path):
        return json.load(open(path)).get("result", "")
    with LOCK:
        if STATE["stop"]:
            raise Halt(STATE["stop"])
        if STATE["spent"] >= MAXUSD:
            STATE["stop"] = f"budget ${MAXUSD:.2f} reached"; raise Halt(STATE["stop"])
    cmd = ["claude", "-p", "--model", model, "--effort", EFFORT, "--no-session-persistence", "--strict-mcp-config",
           "--output-format", "json"]
    cmd += ["--tools", "Bash", "--allowedTools", tools] if tools else ["--tools", ""]
    if CACHE:  # the same input, about half the cost (pooldry/cachetest)
        env = dict(os.environ, FORCE_PROMPT_CACHING_5M="1"); env.pop("DISABLE_PROMPT_CACHING", None)
    else:
        env = dict(os.environ, DISABLE_PROMPT_CACHING="1"); env.pop("FORCE_PROMPT_CACHING_5M", None)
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


def parse(s, where=""):
    """Lenient JSON parse; each repair is logged (repairs.log), the raw output stays untouched in out/."""
    m = re.search(r"\{.*\}", s or "", re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        try:
            r = json.loads(re.sub(r",\s*([}\]])", r"\1", m.group(0)))
            REPAIRS.append(f"{where}: trailing comma removed"); return r
        except Exception:
            REPAIRS.append(f"{where}: unparsable"); return None


def run_all(fn, jobs):
    """Run jobs in parallel; a Halt in one lets the others in flight finish, then stops the rest."""
    done, res = 0, []
    def safe(a):
        try:
            return fn(a)
        except Halt:
            return None
    with ThreadPoolExecutor(PAR) as ex:
        for r in ex.map(safe, jobs):
            if r is not None:
                done += 1; res.append(r)
    return done, res


def card(ds):
    return open(f"{H}/cards/{ds}.md").read()


def need(k, stop):
    lines = []
    for n, i in enumerate(ORDER[k], 1):
        c = Q[k]["conditions"][i - 1]
        lines.append(f"{n}. {c['text']}" + (" (stop if not met)" if stop and c["level"] == "core" else ""))
    return Q[k]["sentence"] + "\n\nConditions:\n" + "\n".join(lines)


def jprompt(k, ds, head, stop):
    return head.replace("LOOKUP", f"{LOOKUP} {ds}") + "\n\nTHE NEED:\n" + need(k, stop) + f"\n\nTHE DATASET: {ds}\n\nCARD:\n\n" + card(ds)


def tool(ds):
    return f"Bash(python3 {LOOKUP} {ds}:*)"


def fname(k):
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


def counts(r, k):
    return {ORDER[k][int(c["condition"]) - 1]: c["count"] for c in (r or {}).get("conditions", [])
            if str(c.get("condition", "")).isdigit() and 1 <= int(c["condition"]) <= len(ORDER[k]) and c.get("count") not in (None, "")}


def label(k, ans):
    core = [ans.get(i) for i, l in LEVEL[k].items() if l == "core"]
    sec = [ans.get(i) for i, l in LEVEL[k].items() if l != "core"]
    if "not_met" in core:
        return "not_relevant"
    if "cant_tell" in core or None in core or "skipped" in core:
        return "unsure"
    return "relevant" if all(a == "met" for a in sec) else "partially_relevant"


def flags():
    """{(qid, ds): {model: bool or None}}; None = that reader's output is missing."""
    f = {}
    for ds in DS:
        for m in ("opus", "sonnet"):
            path = f"{OUT}/first_{m}_{ds}.json"
            r = parse(json.load(open(path)).get("result", ""), f"first_{m}_{ds}") if os.path.exists(path) else None
            got = {int(x) for x in (r or {}).get("might_meet", []) if str(x).isdigit()}
            for n, k in enumerate(QIDS, 1):
                f.setdefault((k, ds), {})[m] = (n in got) if os.path.exists(path) else None
    return f


def cross_flagged(f):
    return sorted(key for key, v in f.items() if any(v.values()) and key[1] not in USED[key[0]])


def judge_one(a):
    k, ds, m = a
    res = claude(m, jprompt(k, ds, JUDGE, True), f"{OUT}/judge_{m}_{fname(k)}_{ds}.json", tool(ds))
    return k, ds, m, res


def report_halt(done, total, what):
    print(f"{what}: {done} of {total} done this run; new spend ${STATE['spent']:.2f}.")
    if STATE["stop"]:
        print(f"Stopped: {STATE['stop']}. Rerun the same command to resume.")


setup()

if "--first" in sys.argv:
    needs = "\n\n".join(f"Need {n}: {Q[k]['sentence']}" for n, k in enumerate(QIDS, 1))
    def first(a):
        ds, m = a
        claude(m, FIRST + "\n\nNEEDS:\n\n" + needs + "\n\nCARD:\n\n" + card(ds), f"{OUT}/first_{m}_{ds}.json")
        return a
    jobs = [(d, m) for d in DS for m in ("opus", "sonnet")]
    done, _ = run_all(first, jobs)
    have = sum(os.path.exists(f"{OUT}/first_{m}_{d}.json") for d, m in jobs)
    report_halt(done, len(jobs), "first readers")
    print(f"first-reader outputs present: {have} of {len(jobs)}")

if "--plan" in sys.argv or "--first" in sys.argv:
    f = flags()
    complete = all(v is not None for x in f.values() for v in x.values())
    own = [key for key in f if key[1] in USED[key[0]]]
    cross = [key for key in f if key[1] not in USED[key[0]]]
    who = lambda key: "+".join(m for m, v in f[key].items() if v) or "none"
    print(f"{len(QIDS)} questions x {len(DS)} datasets; first readers complete: {complete}")
    print("own pairs flagged (either):", sum(any(f[x].values()) for x in own), "of", len(own))
    print("cross pairs by readers:", dict(Counter(who(x) for x in cross)), "of", len(cross))
    cf = cross_flagged(f)
    print(f"cross pairs to judge: {len(cf)} over {len({k for k, _ in cf})} questions -> {2 * len(cf)} judge calls, "
          f"decider on label disagreements")
    cost = sum(json.load(open(x)).get("total_cost_usd", 0) or 0 for x in glob.glob(f"{OUT}/first_*.json"))
    print(f"first readers so far: {len(glob.glob(f'{OUT}/first_*.json'))} calls, ${cost:.2f}")

if "--judge" in sys.argv:
    f = flags()
    if any(v is None for x in f.values() for v in x.values()):
        sys.exit("first readers incomplete: run --first first")
    cf = cross_flagged(f)
    jobs = [(k, d, m) for k, d in cf for m in ("opus", "sonnet")]
    done, _ = run_all(judge_one, jobs)
    have = sum(os.path.exists(f"{OUT}/judge_{m}_{fname(k)}_{d}.json") for k, d, m in jobs)
    report_halt(done, len(jobs), "judges")
    print(f"judge outputs present: {have} of {len(jobs)}")
    if have < len(jobs):
        sys.exit()

    def raw(m, k, ds):
        return parse(json.load(open(f"{OUT}/judge_{m}_{fname(k)}_{ds}.json")).get("result", ""), f"judge_{m}_{k}_{ds}")

    def decide(key):
        k, ds = key
        ra, rb = raw("opus", k, ds), raw("sonnet", k, ds)
        a, b = answers(ra, k), answers(rb, k)
        if label(k, a) == label(k, b):
            return key, [], {}, None
        disp = [i for i in ORDER[k] if a.get(i) not in (None, "skipped") and b.get(i) not in (None, "skipped")
                and (a.get(i) != b.get(i) or a.get(i) == "cant_tell")]
        if not disp:
            return key, [], {}, None
        shown = {i: ORDER[k].index(i) + 1 for i in disp}
        rr = {m: {int(c["condition"]): c for c in (r or {}).get("conditions", []) if str(c.get("condition", "")).isdigit()}
              for m, r in (("opus", ra), ("sonnet", rb))}
        order = ["opus", "sonnet"] if hashlib.sha256(f"{k}{ds}".encode()).digest()[0] % 2 == 0 else ["sonnet", "opus"]
        ab = "\n".join(f"{n}: " + json.dumps([rr[m].get(shown[i]) for i in disp], ensure_ascii=False) for n, m in zip("AB", order))
        head = JUDGE + "\n\n" + DECIDE + f"\n\nDisputed conditions: {sorted(shown.values())}\n\n" + ab
        res = claude("opus", jprompt(k, ds, head, False), f"{OUT}/decide_{fname(k)}_{ds}.json", tool(ds))
        return key, disp, answers(parse(res, f"decide_{k}_{ds}"), k), order

    def need_decider(key):
        k, ds = key
        return label(k, answers(raw("opus", k, ds), k)) != label(k, answers(raw("sonnet", k, ds), k))

    dkeys = [key for key in cf if need_decider(key)]
    done, res = run_all(decide, cf)
    missing = [key for key in dkeys if not os.path.exists(f"{OUT}/decide_{fname(key[0])}_{key[1]}.json")]
    report_halt(done, len(cf), "pairs settled (decider where labels differ)")
    if missing:
        print(f"decider outputs missing: {len(missing)}"); sys.exit()

    pairs = {}
    for key, disp, d, order in res:
        k, ds = key
        ra, rb = raw("opus", k, ds), raw("sonnet", k, ds)
        a, b = answers(ra, k), answers(rb, k)
        final = {}
        for i in ORDER[k]:
            x, y = a.get(i), b.get(i)
            final[i] = d.get(i) if i in disp else (x if x == y or y in (None, "skipped") else y if x in (None, "skipped") else x)
        pairs[f"{k} {ds}"] = {"readers": "+".join(m for m, v in f[key].items() if v), "opus": a, "sonnet": b,
                              "count_opus": counts(ra, k), "count_sonnet": counts(rb, k),
                              "disputed": disp, "decider_order": order, "decider": d, "final": final,
                              "label_opus": label(k, a), "label_sonnet": label(k, b),
                              "label": label(k, final) if disp or label(k, a) != label(k, b) else label(k, a)}
    json.dump({"questions": QIDS, "order": ORDER, "levels": LEVEL, "pairs": pairs},
              open(f"{H}/claude_result.json", "w"), indent=1, ensure_ascii=False)
    open(f"{H}/repairs.log", "w").write("\n".join(sorted(set(REPAIRS))) + "\n")
    cost = sum(json.load(open(x)).get("total_cost_usd", 0) or 0 for x in glob.glob(f"{OUT}/*.json"))
    P = pairs.values()
    print(f"{len(pairs)} pairs; labels {dict(Counter(p['label'] for p in P))}")
    print(f"judges agree on label: {sum(p['label_opus'] == p['label_sonnet'] for p in P)} of {len(pairs)}; "
          f"decider calls {len(dkeys)}; all calls {len(glob.glob(f'{OUT}/*.json'))}, ${cost:.2f}")
    print(f"JSON repairs: {len(set(REPAIRS))} (repairs.log)")

if "--known" in sys.argv:
    def known_one(a):
        k, ds, m = a
        return k, ds, m, claude(m, jprompt(k, ds, JUDGE, False), f"{OUT}/known_{m}_{fname(k)}_{ds}.json", tool(ds))

    kp = [(k, d) for k in QIDS for d in sorted(USED[k])]
    jobs = [(k, d, m) for k, d in kp for m in ("opus", "sonnet")]
    done, _ = run_all(known_one, jobs)
    have = sum(os.path.exists(f"{OUT}/known_{m}_{fname(k)}_{d}.json") for k, d, m in jobs)
    report_halt(done, len(jobs), "known-item judges")
    print(f"known-item outputs present: {have} of {len(jobs)}")
    pairs = {}
    for k, ds in kp:
        e = {}
        for m in ("opus", "sonnet"):
            path = f"{OUT}/known_{m}_{fname(k)}_{ds}.json"
            if not os.path.exists(path):
                continue
            r = parse(json.load(open(path)).get("result", ""), f"known_{m}_{k}_{ds}")
            a = answers(r, k)
            why = {ORDER[k][int(c["condition"]) - 1]: c for c in (r or {}).get("conditions", [])
                   if str(c.get("condition", "")).isdigit() and 1 <= int(c["condition"]) <= len(ORDER[k]) and c.get("answer") != "met"}
            e[m] = {"answers": a, "label": label(k, a), "not_met_or_unclear": why}
        if e:
            pairs[f"{k} {ds}"] = e
    json.dump({"questions": QIDS, "levels": LEVEL, "pairs": pairs}, open(f"{H}/known_result.json", "w"), indent=1, ensure_ascii=False)
    both = [p for p in pairs.values() if len(p) == 2]
    print(f"{len(both)} of {len(kp)} used pairs judged by both; labels opus {dict(Counter(p['opus']['label'] for p in both))}, "
          f"sonnet {dict(Counter(p['sonnet']['label'] for p in both))}")
    print(f"used pairs with every condition met by both judges: {sum(not p['opus']['not_met_or_unclear'] and not p['sonnet']['not_met_or_unclear'] for p in both)}")
    cost = sum(json.load(open(x)).get("total_cost_usd", 0) or 0 for x in glob.glob(f"{OUT}/known_*.json"))
    print(f"known-item calls {len(glob.glob(f'{OUT}/known_*.json'))}, ${cost:.2f}; JSON repairs {len(set(REPAIRS))}")
