"""Does the paper support each condition? Stated as a requirement, inferred from the analysis, or not supported.
Local only: runs/ holds unpublished questions and paper texts.

    python3 conditions/check_support.py estimate         no model call: sizes and expected cost
    python3 conditions/check_support.py smoke [--cap N]  made-up paper (smoke.json), compared with the expected types
    python3 conditions/check_support.py freeze           hashes of prompt, settings and inputs; run refuses if they changed
    python3 conditions/check_support.py run [--cap N]    all 188 on MODEL, then SECOND questions on MODEL2; resumable

One call per question. It sees the whole blanked paper, the evidence passages and the conditions with their quotes. It does
not see the sentence, core/secondary, the datasets' names, labels, engines or results.
For each supported condition it also records what the authors need it for (needed_for).
Code checks: every condition answered once; a "stated" or "inferred" answer needs a passage found in the paper word for word.
An answer that fails goes back once with the reasons; what fails again is kept as "unreadable", never guessed.
Every answer is saved with its full prompt, model, time and CLI version. Answers are saved under a hash of model, effort and prompt (runs/calls), spending in runs/ledger.jsonl over all starts.
"""
import collections, glob, hashlib, json, os, random, re, statistics, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import yaml

H = Path(__file__).resolve().parent; R = H.parent; O = H / "runs"; C = O / "calls"; LEDGER = O / "ledger.jsonl"
sys.path.insert(0, str(R.parent / "open-neurodata-semantic-search-bench/evaluation/paper-reuse/blanking"))
from check_quotes import found, norm  # the round's own quote check

MODEL, MODEL2, SECOND, EFFORT, WORKERS = "claude-sonnet-5-5", "claude-opus-5-6", 40, "medium", 4
SEED = "306de7e91a37eda706b4181226635b732a45dd6b"  # the round's seed; draws the questions for MODEL2
CAP = float(sys.argv[sys.argv.index("--cap") + 1]) if "--cap" in sys.argv else 35.0
TYPES = ("stated", "inferred", "unsupported")

PROMPT = """You read a research paper that reused open neuroscience data. Another reader wrote down which properties a dataset must have for the need below, as numbered conditions, each with a quote from the paper. You check whether the paper supports each condition as something the authors NEEDED, or whether it only describes the data they ended up with.

Dataset names are replaced by placeholders such as [DATASET-1], authors by [AUTHORS], institutions by [INSTITUTION].

Give each condition one type:
- stated: the paper itself says that the property was required, was a criterion for choosing data, or was a reason for choosing it.
- inferred: the paper does not say so, but an analysis it reports for this need could not have been done on data without the property.
- unsupported: neither. In particular, the paper only reports that the data it used have the property, and the analysis could have been done without it.

Rules:
- Search the whole paper, not only the quote. The quote may be badly chosen although the condition is supported elsewhere.
- A sentence that only describes the dataset, such as "the dataset has two sessions per participant", is not a statement of a requirement. The property is then inferred if the analysis depends on it, and unsupported if it does not.
- For inferred, name the analysis and say what would fail without the property. That it would be better, more usual or more convenient is not enough.
- Many conditions combine a property with a detail, such as a number, a list, an instrument or "each participant". Judge them in two steps. First set the detail aside and give the type of the property that remains. Then look at the detail: if it only comes from the chosen data, put it in too_strict, otherwise too_strict is null. So a needed property with an unneeded detail is stated or inferred with too_strict filled in, never unsupported. A condition is unsupported only if nothing needed remains without the detail.
- Judge every condition on its own. Do not assume that most are supported or that most are not.

passage: an exact passage copied character for character from the paper. For stated, the passage that states the requirement. For inferred, the passage that shows the analysis. For unsupported, the passage that describes the data, or null if there is none.

needed_for: for stated and inferred, what the authors need the property for in this study, as a short phrase that starts with "to", for example "to compare patients with controls". Take it from the paper, name the analysis or question it serves, and add nothing the paper does not show. Do not just repeat the condition. For unsupported, null.
why: one sentence on why you chose this type.

Passages that show which analysis the need belongs to:
{evidence}

Conditions:
{conditions}

Output only this JSON, with nothing before or after it:
{{"conditions": [{{"item": 1, "type": "stated|inferred|unsupported", "passage": "..." or null, "needed_for": "to ..." or null, "why": "<one sentence>", "too_strict": "..." or null}}, ...]}}

The paper follows.

{paper}"""
RETRY = "\n\nYour previous answer was:\n{answer}\n\nIt failed these checks:\n{problems}\nGive the complete corrected JSON for all conditions."

LOCK = threading.Lock()
ENV = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")} | {"DISABLE_PROMPT_CACHING": "1"}
spent = sum(json.loads(l)["usd"] for l in open(LEDGER)) if LEDGER.exists() else 0.0
sha = lambda s: hashlib.sha256(s if isinstance(s, bytes) else s.encode()).hexdigest()
CLI = subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.strip()
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)


class Stop(Exception): pass


def claude(prompt, model):
    global spent
    f = C / f"{sha(json.dumps([model, EFFORT, prompt]))[:32]}.json"
    if f.exists(): return json.loads(f.read_text())["result"]
    C.mkdir(parents=True, exist_ok=True); cwd = tempfile.gettempdir()
    cmd = ["claude", "-p", "--model", model, "--effort", EFFORT, "--tools", "", "--no-session-persistence", "--strict-mcp-config", "--output-format", "json"]
    tries = waits = 0
    while tries < 3 and waits < 24:
        with LOCK:
            if spent > CAP - 0.5 * WORKERS: raise Stop(f"cap: ${spent:.2f} of ${CAP}")
        try: r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=cwd, env=ENV, timeout=900); rec = json.loads(r.stdout)
        except subprocess.TimeoutExpired: tries += 1; log("timeout, its cost is not in the ledger"); continue
        except ValueError: rec = {"is_error": True, "result": (r.stdout + r.stderr)[:500]}
        usd = rec.get("total_cost_usd") or 0; models = list(rec.get("modelUsage", {}))
        with LOCK:
            spent += usd
            with open(LEDGER, "a") as l: l.write(json.dumps({"call": f.stem, "usd": usd, "error": bool(rec.get("is_error")), "models": models}) + "\n")
        if rec.get("result") and not rec.get("is_error"):
            if models != [model]: tries += 1; log("answered by another model, not used:", models); continue
            t = f.with_suffix(f".{threading.get_ident()}.tmp"); t.write_text(json.dumps({"model": model, "effort": EFFORT, "cli": CLI, "time": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "prompt": prompt, **rec}, ensure_ascii=False)); os.replace(t, f)
            return rec["result"]
        msg = str(rec.get("result"))[:200]
        if re.search(r"limit|overloaded", msg, re.I): waits += 1; log("waiting 30 min:", msg); time.sleep(1800)
        else: tries += 1; log("call failed:", msg); time.sleep(20)
    raise RuntimeError("no answer")


def read(answer, n, text):
    """The answers by item, and what is wrong with them."""
    try: rows = json.loads(answer[answer.index("{"):answer.rindex("}") + 1])["conditions"]; items = [r["item"] for r in rows]
    except (ValueError, KeyError, TypeError): return {}, ["not the JSON that was asked for"]
    bad = [] if items == list(range(1, n + 1)) else [f"items must be 1 to {n}, each once and in order"]
    good = {}
    for r in rows:
        p = r.get("passage"); ok = isinstance(p, str) and bool(norm(p).strip(" .")) and found(p, text)
        if r.get("type") not in TYPES: bad.append(f"item {r['item']}: unknown type")
        elif not ok and (p or r["type"] != "unsupported"): bad.append(f"item {r['item']}: passage not found in the paper word for word")
        elif bool(r.get("needed_for")) != (r["type"] != "unsupported"): bad.append(f"item {r['item']}: needed_for must be given for stated and inferred, and null for unsupported")
        elif items.count(r["item"]) == 1 and r["item"] in range(1, n + 1): good[r["item"]] = r
    return good, bad


def prompt_for(q):
    cs = "\n".join(f"{i}. {c['text']}\n   Quote: \"{c['quote']}\"" for i, c in enumerate(q["conditions"], 1))
    return PROMPT.format(evidence="\n".join(f"- \"{e}\"" for e in q["evidence"]), conditions=cs, paper=q["text"])


def one(q, model):
    p, text, n = prompt_for(q), norm(q["text"]), len(q["conditions"])
    a = claude(p, model); good, bad = read(a, n, text); first = bad
    if bad: good, bad = read(claude(p + RETRY.format(answer=a, problems="\n".join(bad)), model), n, text)
    return [{"question": q["id"], "item": i, "model": model, "level": c["level"], "condition": c["text"], "quote": c["quote"], "first_attempt_problems": first, "last_attempt_problems": bad,
             **{k: good.get(i, {}).get(k) for k in ("passage", "needed_for", "why", "too_strict")}, "type": good.get(i, {}).get("type", "unreadable")}
            for i, c in enumerate(q["conditions"], 1)]


def questions():
    pool = {d["id"]: d for d in map(json.loads, open(R / "questions_pool/pool_257.jsonl"))}
    ids = sorted(yaml.safe_load(open(f))["id"] for f in glob.glob(str(R / "external_engines/set/questions/*/question.yaml")))
    return [pool[i] | {"text": (O / "texts" / f"{pool[i]['paper']}.txt").read_text()} for i in ids]


def second(qs): return sorted(qs, key=lambda q: sha(SEED + "support" + q["id"]))[:SECOND]
def frozen(qs): return {"script": sha(Path(__file__).read_bytes()), "prompts": sha("\n".join(prompt_for(q) for q in qs)), "models": [MODEL, MODEL2], "effort": EFFORT, "questions": len(qs), "second": [q["id"] for q in second(qs)]}


def summary(rows):
    main = [r for r in rows if r["model"] == MODEL]; two = {(r["question"], r["item"]): r["type"] for r in rows if r["model"] == MODEL2}
    both = [(r["type"], two[k]) for r in main if (k := (r["question"], r["item"])) in two]
    count = lambda it: dict(collections.Counter(it).most_common())
    return {"conditions": len(main), "types": {l: count(r["type"] for r in main if r["level"] == l) for l in ("core", "secondary")},
            "too_strict": count(r["level"] for r in main if r["too_strict"]),
            "questions_with_unsupported_core": len({r["question"] for r in main if r["level"] == "core" and r["type"] == "unsupported"}),
            "questions_with_no_supported_core": len({r["question"] for r in main} - {r["question"] for r in main if r["level"] == "core" and r["type"] in TYPES[:2]}),
            "second_model": {"compared": len(both), "same": sum(a == b for a, b in both), "pairs": count(f"{a} / {b}" for a, b in both)}, "usd": round(spent, 2)}


def run(qs, jobs, name):
    rows, failed, stop = [], [], None
    with ThreadPoolExecutor(WORKERS) as ex:
        fs = [(q["id"], m, ex.submit(one, q, m)) for q, m in jobs]
        for i, (qid, m, f) in enumerate(fs, 1):
            try: rows += f.result()
            except Stop as e: stop = str(e)
            except Exception as e: failed.append([qid, m, repr(e)[:200]])
            if i % 20 == 0: log(f"{i}/{len(fs)}, failed {len(failed)}, ${spent:.2f}")
    (O / f"{name}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    s = summary(rows) | {"failed": failed, "stopped": stop}; (O / f"{name}_summary.json").write_text(json.dumps(s, indent=1)); print(json.dumps(s, indent=1)); return rows


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "smoke":
        for q, m in [(q, m) for m in (MODEL, MODEL2) for q in json.loads((H / "smoke.json").read_text())]:
            got = one(q, m)
            for c, r in zip(q["conditions"], got): print(m, "ok " if c["expect"] == r["type"] and c["strict"] == bool(r["too_strict"]) else "BAD", c["expect"], "/", r["type"], "|", r["condition"], "| needed", r["needed_for"], "|", r["why"], "|", r["too_strict"])
        print(f"${spent:.2f}")
    elif what in ("estimate", "freeze", "run"):
        qs = questions(); z = O / "FREEZE.json"
        if what == "estimate":
            # Sonnet's $2 and $10 per million were fitted to 1,500 saved keyword calls; 4,000 tokens is the fixed part of a call there.
            tok = lambda q: 4000 + len(prompt_for(q)) / 3.5; out = lambda q: 1500 + 250 * len(q["conditions"])
            a = sum(tok(q) * 2e-6 + out(q) * 1e-5 for q in qs); b = sum(tok(q) * 2e-6 + out(q) * 1e-5 for q in second(qs)) * 2.5
            print(f"{len(qs)} questions, {sum(len(q['conditions']) for q in qs)} conditions, {len({q['paper'] for q in qs})} papers, median prompt {statistics.median(map(tok, qs)):.0f} tokens (assumed 3.5 characters each)")
            print(f"{MODEL}: about ${a:.0f}; {MODEL2} on {SECOND}: about ${b:.0f}, if it costs 2.5 times as much; retries come on top")
        elif what == "freeze":
            if z.exists(): sys.exit("already frozen")
            z.write_text(json.dumps(frozen(qs), indent=1)); (O / "check_support.frozen.py").write_bytes(Path(__file__).read_bytes()); print(z.read_text())
        else:
            if not z.exists() or json.loads(z.read_text()) != frozen(qs): sys.exit("not frozen, or changed since")
            run(qs, [(q, MODEL) for q in qs] + [(q, MODEL2) for q in second(qs)], "support")
    else: sys.exit(__doc__)
