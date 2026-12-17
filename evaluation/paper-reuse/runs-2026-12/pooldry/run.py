"""Pooling dry run: a first reader that sees each need's core conditions (first_reader_core.txt, judge2's
prompt plus one rule). Cards: judge2's and judge3's (74). Needs: the 5 v3 stage-2 questions and the 20 v4
questions, all in one prompt per card. Readers: Opus, Sonnet, Haiku (effort medium).
Compared with the old readers' flags (sentence only) and the judges' labels (judge2, judge4).

Resumable: finished calls are kept in out/ and reused, never overwritten. A failed call (3 tries), the usage
limit or MAXUSD (new spend per run) stops the run; rerun the same command to go on.
Local only: outputs name used datasets.
Usage: python3 run.py --read | --compare      (MAXUSD=... PAR=6 optional)
"""
import glob, json, os, re, subprocess, sys, threading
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
OUT = f"{H}/out"; os.makedirs(OUT, exist_ok=True)
PROMPT = open(f"{H}/first_reader_core.txt").read()
PAR = int(os.environ.get("PAR", "6"))
MAXUSD = float(os.environ.get("MAXUSD", "1e9"))
MODELS = ("opus", "sonnet", "haiku")

# needs: v3 stage-2 (judge2) then v4 (judge4), fixed order
QS = []  # (qid, question, set name)
DRAW = [l.rstrip("\n").split("\t") for l in open(f"{R}/judge2/draw.tsv") if l.strip() and not l.startswith("#")]
for p in sorted({p for p, _, _ in DRAW}):
    QS.append((f"v3 {p} q1", yaml.safe_load(open(f"{R}/rulestest3/{p}/final.yaml"))["questions"][0], "judge2"))
RERUN = set(open(f"{R}/rulestest5b/sample.txt").read().split())
for p in open(f"{R}/rulestest5/sample.txt").read().split():
    f = f"{R}/{'rulestest5b' if p in RERUN else 'rulestest5'}/{p}/final.yaml"
    if os.path.exists(f):
        for n, q in enumerate(yaml.safe_load(open(f)).get("questions") or [], 1):
            QS.append((f"v4 {p} q{n}", q, "judge4"))
QIDS = [k for k, _, _ in QS]
CARDS = {}
for d in ("judge2", "judge3"):
    for c in sorted(glob.glob(f"{R}/{d}/cards/*.md")):
        CARDS.setdefault(os.path.basename(c)[:-3], c)
DS = sorted(CARDS)
MODS = {l.split("\t")[0]: set(l.rstrip("\n").split("\t")[5].split(",")) - {""}
        for l in open(f"{R}/judge2/catalogue.tsv") if l.startswith("ds")}


class Halt(Exception):
    pass


STATE = {"stop": None, "spent": 0.0}
LOCK = threading.Lock()


def claude(model, prompt, path):
    if os.path.exists(path):
        return json.load(open(path)).get("result", "")
    with LOCK:
        if STATE["stop"]:
            raise Halt(STATE["stop"])
        if STATE["spent"] >= MAXUSD:
            STATE["stop"] = f"budget ${MAXUSD:.2f} reached"; raise Halt(STATE["stop"])
    cmd = ["claude", "-p", "--model", model, "--effort", "medium", "--tools", "", "--no-session-persistence",
           "--strict-mcp-config", "--output-format", "json"]
    env = dict(os.environ, DISABLE_PROMPT_CACHING="1"); env.pop("FORCE_PROMPT_CACHING_5M", None)
    for _ in range(3):
        r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=_empty_cwd(R), env=env, timeout=1800)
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
            r = json.loads(re.sub(r",\s*([}\]])", r"\1", m.group(0))); REPAIRS.append(f"{where}: trailing comma removed"); return r
        except Exception:
            REPAIRS.append(f"{where}: unparsable"); return None


def needs():
    out = []
    for n, (_, q, _) in enumerate(QS, 1):
        core = [c["text"] for c in q["conditions"] if c["level"] == "core"]
        out.append(f"Need {n}: {q['sentence']}\nCore conditions:\n" + "\n".join(f"- {c}" for c in core))
    return "\n\n".join(out)


def flagged(path, where):
    if not os.path.exists(path):
        return None
    r = parse(json.load(open(path)).get("result", ""), where)
    return {int(x) for x in (r or {}).get("might_meet", []) if str(x).isdigit()}


if "--read" in sys.argv:
    text = needs()
    def one(a):
        ds, m = a
        claude(m, PROMPT + "\n\nNEEDS:\n\n" + text + "\n\nCARD:\n\n" + open(CARDS[ds]).read(), f"{OUT}/core_{m}_{ds}.json")
        return a
    jobs = [(d, m) for d in DS for m in MODELS]
    done = 0
    def safe(a):
        try:
            return one(a)
        except Halt:
            return None
    with ThreadPoolExecutor(PAR) as ex:
        done = sum(r is not None for r in ex.map(safe, jobs))
    have = sum(os.path.exists(f"{OUT}/core_{m}_{d}.json") for d, m in jobs)
    print(f"{done} of {len(jobs)} done this run; new spend ${STATE['spent']:.2f}; outputs present {have} of {len(jobs)}")
    if STATE["stop"]:
        print(f"Stopped: {STATE['stop']}. Rerun the same command to resume.")

if "--compare" in sys.argv:
    new = {m: {d: flagged(f"{OUT}/core_{m}_{d}.json", f"core_{m}_{d}") for d in DS} for m in MODELS}
    missing = [(m, d) for m in MODELS for d in DS if new[m][d] is None]
    if missing:
        sys.exit(f"outputs missing: {len(missing)}; run --read")
    idx = {k: n for n, k in enumerate(QIDS, 1)}
    # old flags (sentence only), per subset, with that subset's own numbering
    old = {}
    for sub, odir, qlist in (("judge2", "judge2", [k for k, _, s in QS if s == "judge2"]),
                             ("judge4", "judge4", [k for k, _, s in QS if s == "judge4"])):
        for m in ("opus", "sonnet"):
            for d in DS:
                got = flagged(f"{R}/{odir}/out/first_{m}_{d}.json", f"old_{odir}_{m}_{d}")
                if got is None:
                    continue
                for n, k in enumerate(qlist, 1):
                    old.setdefault((k, d), {})[m] = n in got
    used = {}
    for k, q, _ in QS:
        used[k] = set(q.get("used_accessions") or [])
    qmod = {k: set().union(*(MODS.get(d, set()) for d in used[k])) for k in QIDS}
    # judged labels
    lab = {}
    j2 = json.load(open(f"{R}/judge2/result.json"))["pairs"]
    for key, v in j2.items():
        p, d = key.split(); lab[(f"v3 {p} q1", d)] = v["label"]
    j4 = json.load(open(f"{R}/judge4/claude_result.json"))["pairs"]
    for key, v in j4.items():
        a, b, d = key.split(); lab[(f"v4 {a} {b}", d)] = v["label"]

    def nf(k, d, models):
        return any(idx[k] in new[m][d] for m in models)

    rows = []
    for k in QIDS:
        for d in DS:
            rows.append({"q": k, "ds": d, "used": d in used[k], "same": bool(MODS.get(d, set()) & qmod[k]) or not MODS.get(d),
                         "old": old.get((k, d)), "label": lab.get((k, d)),
                         **{m: idx[k] in new[m][d] for m in MODELS}})
    json.dump(rows, open(f"{H}/compare.json", "w"), indent=0)
    combos = {"opus+sonnet": ("opus", "sonnet"), "sonnet+haiku": ("sonnet", "haiku"), "opus+haiku": ("opus", "haiku"),
              "opus": ("opus",), "sonnet": ("sonnet",), "haiku": ("haiku",)}
    U = [r for r in rows if r["used"]]
    P = [r for r in rows if r["label"] in ("relevant", "partially_relevant", "unsure")]
    N = [r for r in rows if r["label"] == "not_relevant"]
    S = [r for r in rows if r["same"] and not r["used"]]
    SO = [r for r in S if r["old"] is not None]
    print(f"{len(QIDS)} needs x {len(DS)} cards. used pairs {len(U)}, judged non-negative {len(P)}, judged negative {len(N)}, "
          f"same-modality non-used {len(S)} (with old flags {len(SO)})")
    print("old readers (opus+sonnet), same-modality pairs with old flags:", sum(any(r["old"].values()) for r in SO), "of", len(SO))
    for name, ms in combos.items():
        f = lambda rs: sum(any(r[m] for m in ms) for r in rs)
        print(f"{name:13s} used {f(U)}/{len(U)}  non-negative {f(P)}/{len(P)}  judged-negative still flagged {f(N)}/{len(N)}  "
              f"same-modality {f(S)}/{len(S)}  same-modality (old subset) {f(SO)}/{len(SO)}")
    for name, ms in combos.items():
        lost = [f"{r['q']} {r['ds']} ({'used' if r['used'] else r['label']})" for r in U + P if not any(r[m] for m in ms)]
        if lost:
            print(f"  missed by {name}: {len(lost)}")
    cost = {m: sum(json.load(open(f)).get("total_cost_usd", 0) or 0 for f in glob.glob(f"{OUT}/core_{m}_*.json")) for m in MODELS}
    print("cost:", {m: round(c, 2) for m, c in cost.items()}, "total", round(sum(cost.values()), 2))
    print("JSON repairs:", len(REPAIRS)); open(f"{H}/repairs.log", "w").write("\n".join(REPAIRS) + "\n")
