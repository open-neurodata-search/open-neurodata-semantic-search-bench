"""Phrasing dry run, comparison v2: same 55 extractions (out/extract_*), new reference and per-item answers.

Reference: the question's full condition list (core and secondary), numbered, without levels.
Equivalent (applied in code): every core condition present; nothing outside the condition list.
Secondary conditions may appear or not. Per-item answers let further rules be applied in code:
  list A items: present | missing | looser | stricter
  list B items: matches A item k | implied by A item k (a requirement any dataset meeting k has) | extra
Arms on identical input: opus medium, sonnet medium, sonnet low. Outputs out/cmp2_<arm>_<p>_<cell>.json.
The first comparison (core-only reference, sonnet low) is re-scored by code, approximately: an extra counts as
a secondary condition when it shares most of its words with one.
Usage: python3 compare2.py [--run] then analysis printed; --metrics appends rows.
"""
import glob, json, os, re, sys
from concurrent.futures import ThreadPoolExecutor

def _empty_cwd(base, _made={}):
    """A fresh empty folder inside the runs folder for the CLI to start in; removed when the script ends."""
    if base not in _made:
        import atexit, shutil, tempfile
        _made[base] = tempfile.mkdtemp(prefix=".cwd_", dir=base)
        atexit.register(shutil.rmtree, _made[base], True)
    return _made[base]
sys.argv += []
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
import yaml
import subprocess


def claude(prompt, path, model, effort):
    if os.path.exists(path):
        return json.load(open(path)).get("result", "")
    cmd = ["claude", "-p", "--model", model, "--effort", effort, "--tools", "", "--no-session-persistence",
           "--strict-mcp-config", "--output-format", "json"]
    env = dict(os.environ, DISABLE_PROMPT_CACHING="1"); env.pop("FORCE_PROMPT_CACHING_5M", None)
    for _ in range(3):
        r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=_empty_cwd(R), env=env, timeout=900)
        try:
            rec = json.loads(r.stdout)
        except Exception:
            continue
        if rec.get("result") and not rec.get("is_error"):
            json.dump(rec, open(path, "w"), ensure_ascii=False); return rec["result"]
    return ""


REPAIRS = []


def parse(s, where=""):
    """Strict first; else lenient (first complete JSON object, then trailing commas removed), each repair logged."""
    m = re.search(r"\{.*\}", s or "", re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        pass
    objs, i, dec = [], 0, json.JSONDecoder()
    while True:
        i = s.find("{", i)
        if i < 0:
            break
        try:
            o, e = dec.raw_decode(s[i:]); objs.append(o); i += e
        except Exception:
            i += 1
    objs = [o for o in objs if isinstance(o, dict) and "a" in o]
    if objs:
        REPAIRS.append(f"{where}: {len(objs)} complete JSON objects; kept the last (the model's own correction)"); return objs[-1]
    try:
        obj = json.loads(re.sub(r",\s*([}\]])", r"\1", m.group(0)))
        REPAIRS.append(f"{where}: removed trailing commas"); return obj
    except Exception:
        REPAIRS.append(f"{where}: unparseable, left as no verdict"); return None

D = json.load(open(f"{H}/result.json")); RES = D["results"]
Q = {p: yaml.safe_load(open(f"{R}/rulestest3/{p}/final.yaml"))["questions"][0] for p in RES}
CONDS = {p: [(c["text"], c["level"]) for c in Q[p]["conditions"]] for p in RES}
ARMS = {"opus_medium": ("opus", "medium"), "sonnet_medium": ("sonnet", "medium"), "sonnet_low": ("sonnet", "low")}
P = """Two lists describe what a dataset must have. List A is the reference. List B was written by someone who only saw a search text.

A:
{a}

B:
{b}

Answer for every item of both lists.
For each item of A: "present" (B has it with the same meaning), "missing" (B does not have it), "looser" (B asks for less) or "stricter" (B asks for more).
For each item of B: "matches" an item of A (give its number), "implied" by an item of A (any dataset that meets that A item has it; give its number), or "extra" (A has nothing that covers it).

Output: only this JSON, nothing before or after it:
{{"a": [{{"item": 1, "answer": "present" | "missing" | "looser" | "stricter", "why": "few words"}}], "b": [{{"item": 1, "answer": "matches" | "implied" | "extra", "a_item": <number, or 0 for extra>, "why": "few words"}}]}}"""
num = lambda xs: "\n".join(f"{i}. {x}" for i, x in enumerate(xs, 1))
ITEMS = [(p, k) for p in RES for k in RES[p]]


def run(a):
    arm, p, k = a
    m, e = ARMS[arm]
    prompt = P.format(a=num([t for t, _ in CONDS[p]]), b=num(RES[p][k]["extracted"]))
    return arm, p, k, parse(claude(prompt, f"{H}/out/cmp2_{arm}_{p}_{k}.json", model=m, effort=e)) or {}


def verdict(p, c, implied_ok=True):
    core = [i for i, (_, l) in enumerate(CONDS[p], 1) if l == "core"]
    a = {int(x.get("item", 0)): x.get("answer") for x in c.get("a", [])}
    b = [x.get("answer") for x in c.get("b", [])]
    if not a:
        return None
    core_ok = all(a.get(i) == "present" for i in core)
    extra = sum(x == "extra" or (x == "implied" and not implied_ok) for x in b)
    return core_ok and not extra


def old_rescored(p, k):
    """First comparison (core-only reference): extras that share >= 60% of their words with a secondary
    condition are not counted. Approximate: word overlap, not meaning."""
    r = RES[p][k]
    if not r["compare"]:
        return None
    if r["not_kept"]:
        return False
    sec = [t for t, l in CONDS[p] if l != "core"]
    w = lambda s: set(re.findall(r"[a-z]+", s.lower())) - {"a", "an", "the", "of", "for", "and", "with", "each", "per", "in"}
    for i in r["extra"]:
        e = w(r["extracted"][i - 1]) if 0 < i <= len(r["extracted"]) else set()
        if not any(e and len(e & w(s)) / len(e) >= 0.6 for s in sec):
            return False
    return True


if "--run" in sys.argv:
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(run, [(arm, p, k) for arm in ARMS for p, k in ITEMS]))

V = {"sonnet_low_v1_rescored": {(p, k): old_rescored(p, k) for p, k in ITEMS}}
for arm in ARMS:
    for implied_ok in (True, False):
        name = arm + ("" if implied_ok else "_implied_counts_as_extra")
        V[name] = {}
        for p, k in ITEMS:
            f = f"{H}/out/cmp2_{arm}_{p}_{k}.json"
            c = parse(json.load(open(f)).get("result", ""), os.path.basename(f)) if os.path.exists(f) else None
            V[name][(p, k)] = verdict(p, c or {}, implied_ok) if c else None
json.dump({n: {f"{p} {k}": v for (p, k), v in d.items()} for n, d in V.items()}, open(f"{H}/verdicts2.json", "w"), indent=1)

cells = sorted({k for _, k in ITEMS})
print("| comparer | all variants (no v3) | v3 | " + " | ".join(cells) + " |")
for n, d in V.items():
    allv = [v for (p, k), v in d.items() if k != "v3" and v is not None]
    row = [f"{sum(allv)}/{len(allv)}", f"{sum(v for (p, k), v in d.items() if k == 'v3' and v)}/5"]
    row += [f"{sum(1 for (p, kk), v in d.items() if kk == k and v)}" for k in cells]
    print(f"| {n} | " + " | ".join(row) + " |")
names = [n for n in V if "implied_counts" not in n]
for i, a in enumerate(names):
    for b in names[i + 1:]:
        xs = [(V[a][x], V[b][x]) for x in ITEMS if V[a][x] is not None and V[b][x] is not None]
        print(f"agreement {a} vs {b}: {sum(x == y for x, y in xs)}/{len(xs)}")
cost = sum(json.load(open(f)).get("total_cost_usd", 0) or 0 for f in glob.glob(f"{H}/out/cmp2_*.json"))
open(f"{H}/compare2_repairs.log", "w").write("\n".join(REPAIRS) + "\n")
print(f"repairs: {len(REPAIRS)}")
print(f"comparison v2 calls {len(glob.glob(f'{H}/out/cmp2_*.json'))}, ${cost:.2f}")
