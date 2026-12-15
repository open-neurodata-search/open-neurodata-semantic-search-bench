"""Labelling dry run, stage 2: five v3 questions (rulestest3), 56 datasets drawn by code (draw.py).

Steps (claude CLI, effort medium, outputs in out/, never overwritten; a finished call is reused):
  1. known-item check: Opus and Sonnet judge every used dataset of its question, all conditions, no stopping.
  2. first readers, Opus and Sonnet: each card against all five sentences at once (no conditions).
  3. judges, Opus and Sonnet, blind, on every pair flagged by either reader (used pairs excluded: done in 1).
     Conditions core first; each core one is marked (stop if not met); later ones come back "skipped".
  4. audit: 2 unflagged pairs per question, drawn by seed from that question's own drawn datasets, judged as in 3.
  5. decider, Opus: only where the two judges' labels differ, on the conditions both answered differently
     and those both answered cant_tell. It sees both as A and B in an order fixed by a hash.
  6. code derives the labels (as in judge1) from Opus alone, Sonnet alone and the combined answers.
Usage: python3 run.py --plan | --known | --first | --judge
"""
import hashlib, json, os, random, re, subprocess, sys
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
EFFORT, SEED = "medium", 20261211
DRAW = [l.rstrip("\n").split("\t") for l in open(f"{H}/draw.tsv") if l.strip() and not l.startswith("#")]
PIDS = sorted({p for p, _, _ in DRAW})
Q = {p: yaml.safe_load(open(f"{R}/rulestest3/{p}/final.yaml"))["questions"][0] for p in PIDS}
# core first, order otherwise kept; ORDER[p][k] is the original 1-based number of shown condition k+1
ORDER = {p: [i + 1 for i, c in enumerate(Q[p]["conditions"]) if c["level"] == "core"]
         + [i + 1 for i, c in enumerate(Q[p]["conditions"]) if c["level"] != "core"] for p in PIDS}
LEVEL = {p: {i + 1: c["level"] for i, c in enumerate(Q[p]["conditions"])} for p in PIDS}
DS = sorted({d for _, d, _ in DRAW})
USED = {(p, d) for p, d, r in DRAW if r == "used"}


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


def need(p, stop):
    lines = []
    for k, i in enumerate(ORDER[p], 1):
        c = Q[p]["conditions"][i - 1]
        lines.append(f"{k}. {c['text']}" + (" (stop if not met)" if stop and c["level"] == "core" else ""))
    return Q[p]["sentence"] + "\n\nConditions:\n" + "\n".join(lines)


def jprompt(p, ds, head, stop):
    return head.replace("LOOKUP", f"{LOOKUP} {ds}") + "\n\nTHE NEED:\n" + need(p, stop) + f"\n\nTHE DATASET: {ds}\n\nCARD:\n\n" + card(ds)


def tool(ds):
    return f"Bash(python3 {LOOKUP} {ds}:*)"


def answers(r, p):
    """Parsed judge output -> {original condition number: answer}."""
    out = {}
    for c in (r or {}).get("conditions", []):
        try:
            k = int(c["condition"])
        except Exception:
            continue
        if 1 <= k <= len(ORDER[p]):
            out[ORDER[p][k - 1]] = c.get("answer")
    return out


def label(p, ans):
    core = [ans.get(i) for i, l in LEVEL[p].items() if l == "core"]
    sec = [ans.get(i) for i, l in LEVEL[p].items() if l != "core"]
    if "not_met" in core:
        return "not_relevant"
    if "cant_tell" in core or None in core or "skipped" in core:
        return "unsure"
    return "relevant" if all(a == "met" for a in sec) else "partially_relevant"


def judge_pair(a):
    p, ds, m, stop, tag = a
    res, _ = claude(m, jprompt(p, ds, JUDGE, stop), f"{OUT}/{tag}_{m}_{p}_{ds}.json", tool(ds))
    return p, ds, m, answers(parse(res), p)


def flags():
    """{(p, ds): {model: bool}} from the first readers' outputs."""
    f = {}
    for ds in DS:
        for m in ("opus", "sonnet"):
            path = f"{OUT}/first_{m}_{ds}.json"
            r = parse(json.load(open(path)).get("result", "")) if os.path.exists(path) else None
            got = {int(x) for x in (r or {}).get("might_meet", []) if str(x).isdigit()}
            for n, p in enumerate(PIDS, 1):
                f.setdefault((p, ds), {})[m] = n in got
    return f


def audit_pairs(f):
    out = []
    for p in PIDS:
        cand = sorted((p, d) for q, d, r in DRAW if q == p and r != "used" and not any(f[(p, d)].values()))
        out += random.Random(f"{SEED}-audit-{p}").sample(cand, min(2, len(cand)))
    return out


if "--plan" in sys.argv:
    print(f"{len(PIDS)} questions, {len(DS)} datasets, {len(USED)} used pairs")
    print(f"known-item: {2 * len(USED)} calls; first readers: {2 * len(DS)} calls")
    if all(os.path.exists(f"{OUT}/first_{m}_{d}.json") for d in DS for m in ("opus", "sonnet")):
        f = flags()
        fl = [k for k, v in f.items() if any(v.values()) and k not in USED]
        print(f"flagged pairs (non-used): {len(fl)} -> {2 * len(fl)} judge calls; audit {len(audit_pairs(f))} pairs "
              f"-> {2 * len(audit_pairs(f))} calls; decider on label disagreements")
    sys.exit()

if "--known" in sys.argv:
    with ThreadPoolExecutor(4) as ex:
        for p, ds, m, a in ex.map(judge_pair, [(p, d, m, False, "known") for p, d in sorted(USED) for m in ("opus", "sonnet")]):
            print("known", p, ds, m, label(p, a), {i: x for i, x in a.items() if x != "met"}, flush=True)

if "--first" in sys.argv:
    needs = "\n\n".join(f"Need {n}: {Q[p]['sentence']}" for n, p in enumerate(PIDS, 1))
    def first(a):
        ds, m = a
        claude(m, FIRST + "\n\nNEEDS:\n\n" + needs + "\n\nCARD:\n\n" + card(ds), f"{OUT}/first_{m}_{ds}.json")
        return ds, m
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(first, [(d, m) for d in DS for m in ("opus", "sonnet")]))
    f = flags()
    print("first readers done;", sum(any(v.values()) for v in f.values()), "pairs flagged", flush=True)

if "--judge" in sys.argv:
    f = flags()
    flagged = sorted(k for k, v in f.items() if any(v.values()) and k not in USED)
    audit = audit_pairs(f)
    jobs = [(p, d, m, True, "judge") for p, d in flagged + audit for m in ("opus", "sonnet")]
    ans = {}
    with ThreadPoolExecutor(4) as ex:
        for p, ds, m, a in ex.map(judge_pair, jobs):
            ans.setdefault((p, ds), {})[m] = a
    print("judges done", flush=True)
    known = {}
    for p, ds in USED:
        for m in ("opus", "sonnet"):
            known.setdefault((p, ds), {})[m] = judge_pair((p, ds, m, False, "known"))[3]

    def decide(k):
        p, ds = k
        a, b = ans[k]["opus"], ans[k]["sonnet"]
        if label(p, a) == label(p, b):
            return k, [], {}
        disp = [i for i in ORDER[p] if a.get(i) not in (None, "skipped") and b.get(i) not in (None, "skipped")
                and (a.get(i) != b.get(i) or a.get(i) == "cant_tell")]
        if not disp:
            return k, [], {}
        shown = {i: ORDER[p].index(i) + 1 for i in disp}
        raw = {}
        for m in ("opus", "sonnet"):
            r = parse(json.load(open(f"{OUT}/judge_{m}_{p}_{ds}.json")).get("result", "")) or {}
            raw[m] = {int(c["condition"]): c for c in r.get("conditions", []) if str(c.get("condition", "")).isdigit()}
        order = ["opus", "sonnet"] if hashlib.sha256(f"{p}{ds}".encode()).digest()[0] % 2 == 0 else ["sonnet", "opus"]
        ab = "\n".join(f"{n}: " + json.dumps([raw[m].get(shown[i]) for i in disp], ensure_ascii=False) for n, m in zip("AB", order))
        head = JUDGE + "\n\n" + DECIDE + f"\n\nDisputed conditions: {sorted(shown.values())}\n\n" + ab
        res, _ = claude("opus", jprompt(p, ds, head, False), f"{OUT}/decide_{p}_{ds}.json", tool(ds))
        return k, disp, answers(parse(res), p)

    pairs = {}
    with ThreadPoolExecutor(4) as ex:
        for k, disp, d in ex.map(decide, sorted(ans)):
            p, ds = k
            a, b = ans[k]["opus"], ans[k]["sonnet"]
            final = {}
            for i in ORDER[p]:
                x, y = a.get(i), b.get(i)
                final[i] = d.get(i) if i in disp else (x if x == y or y in (None, "skipped") else y if x in (None, "skipped") else x)
            pairs[f"{p} {ds}"] = {"audit": k in audit, "flags": f[k], "opus": a, "sonnet": b, "disputed": disp,
                                  "decider": d, "final": final, "label_opus": label(p, a), "label_sonnet": label(p, b),
                                  "label": label(p, final) if disp or label(p, a) != label(p, b) else label(p, a)}
    json.dump({"order": ORDER, "levels": LEVEL, "draw": DRAW,
               "known": {f"{p} {d}": {m: {"answers": v, "label": label(p, v)} for m, v in x.items()} for (p, d), x in known.items()},
               "flags": {f"{p} {d}": v for (p, d), v in f.items()}, "pairs": pairs},
              open(f"{H}/result.json", "w"), indent=1, ensure_ascii=False)
    print("done", flush=True)
