"""v4 question rules on chosen papers (qgen_prompts/task_a_rules_v4.txt, qgen_prompts/check_rules_v4.txt). Same blanked text as
before (big2/<p>/<p>.checked.txt). Flow as rulestest2, with these v4 changes:
  - retry A patterns from qgen_prompts/retry_patterns_v4.txt (comparative, per-person, evaluative); a hit only triggers retry A.
  - field checks add in_sentence (yes/no; a secondary condition may not be in the sentence).
  - code marks a question with a single core condition for the checker ("code_mark"); it never drops it.
  - the writer's no_question note goes to the checker ("writer_note"), which may answer too_broad from it.
  - one checker call (c1), acted on; too_broad=yes or own_data=yes drops the question; level_ok changes go to retry B.
  - bare magnitude ("large", "many", no number) in a core condition: retry A, then code moves it to secondary.
    A bare magnitude word anywhere in a sentence: retry A (flag only; counted if it remains).
  - a token that looks like a dataset name (capitals or letters with digits, not a listed technical term) in a
    sentence or condition: retry A, then code drops the condition (the question, if in the sentence). Logged.
OUTDIR selects the output folder (default rulestest4). Resumable: every call is a file, reused on the next run;
a failed call, the usage limit, or MAXUSD (new spend per run) stops a paper before anything final is written;
rerunning the same command continues. Papers run in a seeded random order; status.json says which are done.
Writer: Opus medium. Checker: CHECK_MODEL (fable), CHECK_EFFORT (high). Never overwrites.
Usage: python3 run.py [PMC...] | --plan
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
OUT = f"{RUNS}/" + os.environ.get("OUTDIR", "rulestest4")
BLANK = "/home/paul_johannssen/Desktop/open-neurodata-semantic-search-bench/evaluation/paper-reuse/blanking"
TASK = open(f"{RUNS}/qgen_prompts/task_a_rules_v4.txt").read()
CHECK = open(f"{RUNS}/qgen_prompts/check_rules_v4.txt").read()
LOGS = {"full": f"{RUNS}/full/out/blank_log.jsonl", "new": f"{RUNS}/new/out/blank_log.jsonl"}
CHECK_MODEL = os.environ.get("CHECK_MODEL", "fable")
CHECK_EFFORT = os.environ.get("CHECK_EFFORT", "high")

spec = importlib.util.spec_from_file_location("check_quotes", f"{BLANK}/check_quotes.py")
cq = importlib.util.module_from_spec(spec); spec.loader.exec_module(cq)


class Halt(Exception):
    """A call failed, hit the usage limit, or the budget is spent: the paper stops here and resumes next run."""


STATE = {"stop": None, "spent": 0.0}
LOCK = __import__("threading").Lock()
MAXUSD = float(os.environ.get("MAXUSD", "1e9"))


def claude(model, effort, prompt, path, cache):
    """One CLI call; output kept in path (JSON) and reused if it exists. Raises Halt instead of returning nothing."""
    if os.path.exists(path):
        return json.load(open(path))["result"]
    with LOCK:
        if STATE["stop"]:
            raise Halt(STATE["stop"])
        if STATE["spent"] >= MAXUSD:
            STATE["stop"] = f"budget ${MAXUSD:.2f} reached"; raise Halt(STATE["stop"])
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
    raise Halt(f"call failed 3 times: {os.path.basename(path)}")


def fence(s):
    m = re.search(r"```(?:json|yaml)?\s*\n(.*?)```", s, re.S)
    return m.group(1) if m else s


def load_yaml(path):
    try:
        return yaml.safe_load(open(path)) or {}
    except Exception as e:
        return {"_error": str(e)}


def yn(v):
    """YAML reads yes/no as booleans."""
    if isinstance(v, bool):
        return v
    return {"yes": True, "no": False}.get(str(v).strip().lower())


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
            if yn(c.get("in_sentence")) is None:
                bad.append("in_sentence is not yes or no")
            elif yn(c.get("in_sentence")) and c.get("level") == "secondary":
                bad.append("a secondary condition is marked in_sentence; the sentence names core conditions only")
            if bad:
                fails.append({"question": i, "condition": j, "text": c.get("text"), "problems": bad})
    return rep, fails


def render(d, run, checked, src=None, dest=None, drop_q=()):
    """Drop conditions that still fail, write relevant_if / partially_if from the list -> final_<run>.yaml."""
    text = cq.norm(open(checked).read())
    kept = load_yaml(src or f"{d}/kept_{run}.yaml")
    out, dropped = [], []
    for qi, q in enumerate(kept.get("questions") or [], 1):
        if qi in drop_q:
            dropped.append({"question_dropped": q.get("sentence"), "reason": drop_q[qi]}); continue
        if name_like(q.get("sentence")):
            dropped.append({"question_dropped": q.get("sentence"), "reason": "sentence names " + ", ".join(name_like(q.get("sentence")))})
            continue
        conds = []
        for c in q.get("conditions") or []:
            if not isinstance(c, dict):
                dropped.append(c); continue
            if name_like(c.get("text")):
                dropped.append(dict(c, reason="names " + ", ".join(name_like(c.get("text"))))); continue
            if bare(c):
                c = dict(c, level="secondary", demoted_by_code="bare magnitude")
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
    for k in ("no_question", "group_needs"):
        if kept.get(k):
            res[k] = kept[k]
    res["dropped_by_code"] = dropped
    yaml.safe_dump(res, open(dest or f"{d}/final_{run}.yaml", "w"), allow_unicode=True, sort_keys=False, width=100)
    return res


def for_checker(final):
    """Only what the checker needs: sentence, used and the numbered conditions (saves tokens)."""
    qs = []
    for i, q in enumerate(final["questions"], 1):
        e = {"question": i, "sentence": q["sentence"], "used": q.get("used"),
             "conditions": [{"condition": j, **{k: c.get(k) for k in ("text", "level", "test", "step", "quote")
                                                if c.get(k)}} for j, c in enumerate(q["conditions"], 1)]}
        if sum(c.get("level") == "core" for c in q["conditions"]) == 1:
            e["code_mark"] = "single core condition"
        qs.append(e)
    doc = {"questions": qs}
    if final.get("no_question"):
        doc["writer_note"] = final["no_question"]
    return yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=1000)



PATS = [l.strip() for l in open(f"{RUNS}/qgen_prompts/retry_patterns_v4.txt") if l.strip() and not l.startswith("#")]
PROBLEM = [
    "relative or comparative wording ('{m}'): state the property in its own right, as a kind, or leave it out; never name other data",
    "per-person wording ('{m}'): keep it only if a reported step needs that data complete for every person it uses, "
    "or the paper says the data was chosen for it; otherwise write the property of the dataset",
    "evaluative word ('{m}'): a condition does not judge the data; leave it out, or write the measurable property "
    "that passes a test",
]
assert len(PATS) == len(PROBLEM)
PAT = [re.compile(p, re.I) for p in PATS]


BARE = re.compile(r"\b(large|larger|largest|large-scale|big|biggish|many|numerous|small|small-scale|smaller|few)\b", re.I)
MAGN = re.compile(r"\d|\b(dozens?|hundreds?|thousands?|millions?)\b", re.I)
TECH = set("""fMRI MRI EEG MEG iEEG ECoG sEEG BOLD DWI DTI HARDI PET SPECT fNIRS NIRS EMG ECG EKG EOG LFP MUA
T1 T2 T1w T2w T2star PD FLAIR SWI ASL CBF EPI MPRAGE MP2RAGE TR TE TI 1.5T 3T 7T 9.4T ADHD ASD MDD PTSD OCD
BPD MCI AD PD MS ALS TBI HC IQ BIDS HED NIfTI DICOM EDF BDF GLM ICA ROI HRF MNI TMS tDCS tACS DBS CT ERP
SSVEP P300 N400 N170 MMN BCI CSF RSN DMN fALFF ReHo REM NREM SpO2 GSR EDA HR HRV DOI ID IDs
CS US UCS ISI ITI SOA RT DSM ICD ICD-10 L1 L2 I II III IV V N1 N2 N3 FCD""".split())


def name_like(t):
    """Tokens that look like a dataset, cohort or study name."""
    out = []
    for tok in re.findall(r"[A-Za-z][A-Za-z0-9]*", str(t or "")):
        caps = sum(ch.isupper() for ch in tok)
        if (caps >= 2 or (re.search(r"[A-Za-z]", tok) and re.search(r"\d", tok) and caps >= 1)) and tok not in TECH \
                and tok.rstrip("s") not in TECH:
            out.append(tok)
    return out


def bare(c):
    t = str(c.get("text") or "")
    return c.get("level") == "core" and BARE.search(t) and not MAGN.search(t)


def pattern_hits(doc):
    hits = []
    for i, q in enumerate(doc.get("questions") or []):
        for where, t in [("sentence", q.get("sentence"))] + [(f"condition {j + 1}", c.get("text"))
                                                            for j, c in enumerate(q.get("conditions") or [])
                                                            if isinstance(c, dict)]:
            for pat, prob in zip(PAT, PROBLEM):
                m = pat.search(str(t or ""))
                if m:
                    hits.append({"question": i + 1, "where": where, "text": t, "problem": prob.format(m=m.group(0))})
            for tok in name_like(t):
                hits.append({"question": i + 1, "where": where, "text": t, "problem":
                             f"'{tok}' may name a dataset, cohort or study: no sentence or condition names one; if it "
                             "is a technical term, write it out"})
        m = BARE.search(str(q.get("sentence") or ""))
        if m:
            hits.append({"question": i + 1, "where": "sentence", "text": q.get("sentence"), "problem":
                         f"'{m.group(0)}' in the sentence: a bare magnitude is never core, so the sentence does not "
                         "name it; keep only a magnitude a core condition gives in the paper's own words, and "
                         "write that without the adjective"})
        for j, c in enumerate(q.get("conditions") or []):
            if isinstance(c, dict) and bare(c):
                hits.append({"question": i + 1, "where": f"condition {j + 1}", "text": c.get("text"), "problem":
                             "a bare magnitude ('large', 'many') without the paper's own number is secondary, never "
                             "core; make it secondary, or give the magnitude in the paper's own words"})
    return hits


def parse_check(raw):
    s = raw[raw.find("{"): raw.rfind("}") + 1]
    try:
        return json.loads(s)
    except Exception:
        try:
            return json.loads(re.sub(r",\s*([}\]])", r"\1", s))
        except Exception:
            return None


def paper(p, kind):
    d = f"{OUT}/{p}"; os.makedirs(d, exist_ok=True)
    checked = f"{RUNS}/big2/{p}/{p}.checked.txt"
    ctext = open(checked).read()
    log = LOGS["new" if kind == "link_only" else "full"]
    base = TASK + "\n\nThe paper:\n\n" + ctext
    run = "r1"
    raw = claude("opus", "medium", base, f"{d}/questions_r1.json", True)
    if not os.path.exists(f"{d}/questions_r1_retryA.json"):
        open(f"{d}/questions_r1.yaml", "w").write(fence(raw))
        open(f"{d}/questions_r1_first.yaml", "w").write(fence(raw))
    rep, fails = quote_check(d, run, checked, log)
    hits = pattern_hits(load_yaml(f"{d}/questions_r1_first.yaml"))
    if (fails or hits) and not os.path.exists(f"{d}/questions_r1_retryA.json"):
        json.dump({"check": fails, "pattern": hits}, open(f"{d}/fails_A.json", "w"), indent=1, ensure_ascii=False)
        fb = ("Your answer below failed the check. It lists quotes not found in the paper, placeholders in `used` "
              "that no found quote names, conditions with a missing or wrong field, and sentences or conditions "
              "with relative, per-person or evaluative wording. Fix only these, keep everything else, and give the whole "
              "YAML again.\n\nCheck result:\n" + json.dumps(fails + hits, ensure_ascii=False)
              + "\n\nYour answer:\n" + fence(raw))
        raw = claude("opus", "medium", base + "\n\n" + fb, f"{d}/questions_r1_retryA.json", False)
        open(f"{d}/questions_r1.yaml", "w").write(fence(raw))
        quote_check(d, run, checked, log)
    fin = render(d, run, checked)  # final_r1.yaml: what the checker sees
    if not fin["questions"]:
        return p, 0, 0
    prompt = CHECK + "\n\nTHE QUESTIONS:\n" + for_checker(fin) + "\n\nTHE PAPER:\n\n" + ctext
    r = claude(CHECK_MODEL, CHECK_EFFORT, prompt, f"{d}/check_c1.json", True)
    if not os.path.exists(f"{d}/check_c1.raw"):
        open(f"{d}/check_c1.raw", "w").write(r)
    chk = parse_check(open(f"{d}/check_c1.raw").read())
    if chk is None:
        open(f"{d}/check_c1.unparsed", "w").write("c1 not parseable; final = final_r1"); 
        yaml.safe_dump(fin, open(f"{d}/final.yaml", "w"), allow_unicode=True, sort_keys=False, width=100)
        return p, len(fin["questions"]), len(fin["questions"])
    drop_q = {}
    for q in chk.get("questions", []):
        for k in ("too_broad", "own_data"):
            if (q.get(k) or {}).get("answer") == "yes":
                drop_q[q["question"]] = f"checker c1 {k}: {(q.get(k) or {}).get('why', '')}"
    acts = [(q["question"], c) for q in chk.get("questions", []) for c in q.get("conditions", [])
            if (c.get("verdict") in ("generalise", "delete") or c.get("level_ok", "yes") != "yes")
            and q["question"] not in drop_q]
    if not acts:
        render(d, run, checked, dest=f"{d}/final.yaml", drop_q=drop_q)
        return p, len(fin["questions"]), len(fin["questions"]) - len(drop_q)
    if not os.path.exists(f"{d}/questions_r1_retryB.json"):
        yaml.safe_dump({k: v for k, v in fin.items() if k != "dropped_by_code"} | {"questions": [
            {k: v for k, v in q.items() if k not in ("relevant_if", "partially_if")} for q in fin["questions"]]},
            open(f"{d}/before_B.yaml", "w"), allow_unicode=True, sort_keys=False, width=1000)
    verdicts = [{"question": qi, **{k: c.get(k) for k in ("condition", "verdict", "level_ok", "why", "broader", "test", "step", "quote")
                                     if c.get(k)}} for qi, c in acts]
    fb = ("A checker read the paper and your conditions. Apply its verdicts below: remove each condition marked "
          "delete; replace each condition marked generalise with the broader kind it gives, using its test, step "
          "and quote (you may word the kind better, but it stays a kind, not an instance); where level_ok says the "
          "level should change, change it. Leave every other "
          "condition unchanged. Questions and conditions are numbered from 1 in the order of your answer. Then "
          "make the sentence name only core conditions that are still there, and mark them in_sentence. Give the whole YAML again." +
          (" Leave out these questions, which the checker found too broad or the authors' own data: "
           + ", ".join(map(str, sorted(drop_q))) + "." if drop_q else "") +
          "\n\nVerdicts:\n" + json.dumps(verdicts, ensure_ascii=False) + "\n\nYour answer:\n" + open(f"{d}/before_B.yaml").read())
    raw = claude("opus", "medium", base + "\n\n" + fb, f"{d}/questions_r1_retryB.json", False)
    open(f"{d}/questions_B.yaml", "w").write(fence(raw))
    subprocess.run(["python3", "-I", f"{BLANK}/check_quotes.py", checked, f"{d}/questions_B.yaml", log,
                    f"{d}/kept_B.yaml"], stdout=open(f"{d}/quotes_B.json", "w"), stderr=open(f"{d}/quotes_B.err", "w"))
    src = f"{d}/kept_B.yaml" if os.path.exists(f"{d}/kept_B.yaml") else f"{d}/questions_B.yaml"
    res = render(d, "B", checked, src=src, dest=f"{d}/final.yaml")
    return p, len(fin["questions"]), len(res["questions"])


rows = [l.split("\t") for l in open(f"{OUT}/sample.txt") if l.strip()]
args = [a for a in sys.argv[1:] if a != "--plan"]
if args:
    rows = [r for r in rows if r[0] in args]
if "--plan" in sys.argv:
    print(f"{len(rows)} papers: writer {len(rows)} Opus medium (+ retry A, + retry B where the checker acts), "
          f"checker {len(rows)} {CHECK_MODEL} {CHECK_EFFORT} (fewer where no question)")
    sys.exit()
__import__("random").Random(20261211).shuffle(rows)  # a partial run is a random subset


def safe(r):
    try:
        return paper(r[0], r[1]) + ("done",)
    except Halt as e:
        return r[0], None, None, f"incomplete ({e})"


status = {}
with ThreadPoolExecutor(int(os.environ.get("PAR", "4"))) as ex:
    for p, n1, n2, st in ex.map(safe, rows):
        status[p] = st
        print(st.split(" (")[0], p, "questions before checker", n1, "final", n2, flush=True)
json.dump(status, open(f"{OUT}/status.json", "w"), indent=1)
inc = [p for p, st in status.items() if st != "done"]
print(f"{len(status) - len(inc)} done, {len(inc)} incomplete; new spend this run ${STATE['spent']:.2f}"
      + (f"; stopped: {STATE['stop']}" if STATE["stop"] else "") + (". Rerun the same command to resume." if inc else ""))
cost = sum(json.load(open(f)).get("total_cost_usd", 0) or 0 for r in rows for f in __import__("glob").glob(f"{OUT}/{r[0]}/*.json")
           if "total_cost_usd" in open(f).read())
print(f"cost ${cost:.2f}")
