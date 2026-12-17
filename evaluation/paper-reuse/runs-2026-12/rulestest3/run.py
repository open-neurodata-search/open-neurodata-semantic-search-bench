"""Checker v3 pass: the checkable-property rule (qgen_prompts/check_rules_v3.txt, task_a_rules_v3.txt) on rulestest2's
final questions. One checker call per paper with questions (no cache, no second pass); retry B with the writer
where the checker generalises or deletes; quote check; final.yaml = the v3 questions for labelling stage 2.
Counts: analyze.py (uncheckable=yes per condition). Never overwrites.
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
OUT = f"{RUNS}/rulestest3"
SRC = f"{RUNS}/rulestest2"
BLANK = "/home/paul_johannssen/Desktop/open-neurodata-semantic-search-bench/evaluation/paper-reuse/blanking"
TASK = open(f"{RUNS}/qgen_prompts/task_a_rules_v3.txt").read()
CHECK = open(f"{RUNS}/qgen_prompts/check_rules_v3.txt").read()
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


def render(d, run, checked, src=None, dest=None, drop_q=()):
    """Drop conditions that still fail, write relevant_if / partially_if from the list -> final_<run>.yaml."""
    text = cq.norm(open(checked).read())
    kept = load_yaml(src or f"{d}/kept_{run}.yaml")
    out, dropped = [], []
    for qi, q in enumerate(kept.get("questions") or [], 1):
        if qi in drop_q:
            dropped.append({"question_dropped": q.get("sentence"), "reason": drop_q[qi]}); continue
        conds = []
        for c in q.get("conditions") or []:
            if not isinstance(c, dict):
                dropped.append(c); continue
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
    yaml.safe_dump(res, open(dest or f"{d}/final_{run}.yaml", "w"), allow_unicode=True, sort_keys=False, width=100)
    return res


def for_checker(final):
    """Only what the checker needs: sentence, used and the numbered conditions (saves tokens)."""
    qs = []
    for i, q in enumerate(final["questions"], 1):
        qs.append({"question": i, "sentence": q["sentence"], "used": q.get("used"),
                   "conditions": [{"condition": j, **{k: c.get(k) for k in ("text", "level", "test", "step", "quote")
                                                      if c.get(k)}} for j, c in enumerate(q["conditions"], 1)]})
    return yaml.safe_dump({"questions": qs}, allow_unicode=True, sort_keys=False, width=1000)



PAT = re.compile(r"\b(other than|different from|differs? from|differing from|unlike|independent of|same as|"
                 r"an? different|another)\b|\[DATASET-\d+\]", re.I)


def pattern_hits(doc):
    hits = []
    for i, q in enumerate(doc.get("questions") or []):
        for where, t in [("sentence", q.get("sentence"))] + [(f"condition {j + 1}", c.get("text"))
                                                            for j, c in enumerate(q.get("conditions") or [])
                                                            if isinstance(c, dict)]:
            m = PAT.search(str(t or ""))
            if m:
                hits.append({"question": i + 1, "where": where, "text": t, "problem":
                             f"relative or comparative wording ('{m.group(0)}'): state the property in its own "
                             "right, as a kind, or leave it out; never name other data"})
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
    """Checker v3 once on rulestest2's final questions; retry B where it generalises or deletes."""
    d = f"{OUT}/{p}"; os.makedirs(d, exist_ok=True)
    checked = f"{RUNS}/big2/{p}/{p}.checked.txt"
    ctext = open(checked).read()
    log = LOGS["new" if kind == "link_only" else "full"]
    src = f"{SRC}/{p}/final.yaml" if os.path.exists(f"{SRC}/{p}/final.yaml") else f"{SRC}/{p}/final_r1.yaml"
    fin = load_yaml(src)
    if not fin.get("questions"):
        return p, 0, 0
    yaml.safe_dump(fin, open(f"{d}/input.yaml", "w"), allow_unicode=True, sort_keys=False, width=100)
    prompt = CHECK + "\n\nTHE QUESTIONS:\n" + for_checker(fin) + "\n\nTHE PAPER:\n\n" + ctext
    r = claude(CHECK_MODEL, CHECK_EFFORT, prompt, f"{d}/check_c1.json", False)
    open(f"{d}/check_c1.raw", "w").write(r)
    chk = parse_check(r)
    if chk is None:
        yaml.safe_dump(fin, open(f"{d}/final.yaml", "w"), allow_unicode=True, sort_keys=False, width=100)
        open(f"{d}/check_c1.unparsed", "w").write("not parseable; final = input"); return p, len(fin["questions"]), len(fin["questions"])
    drop_q = {}
    for q in chk.get("questions", []):
        for kk in ("too_broad", "own_data"):
            if (q.get(kk) or {}).get("answer") == "yes":
                drop_q[q["question"]] = f"checker v3 {kk}: {(q.get(kk) or {}).get('why', '')}"
    acts = [(q["question"], c) for q in chk.get("questions", []) for c in q.get("conditions", [])
            if c.get("verdict") in ("generalise", "delete") and q["question"] not in drop_q]
    base = TASK + "\n\nThe paper:\n\n" + ctext
    before = {k: v for k, v in fin.items() if k != "dropped_by_code"} | {"questions": [
        {k: v for k, v in q.items() if k not in ("relevant_if", "partially_if")} for q in fin["questions"]]}
    yaml.safe_dump(before, open(f"{d}/before_B.yaml", "w"), allow_unicode=True, sort_keys=False, width=1000)
    if not acts:
        render(d, "B", checked, src=f"{d}/before_B.yaml", dest=f"{d}/final.yaml", drop_q=drop_q)
        return p, len(fin["questions"]), len(fin["questions"]) - len(drop_q)
    verdicts = [{"question": qi, **{k: c.get(k) for k in ("condition", "verdict", "why", "broader", "test", "step", "quote")
                                     if c.get(k)}} for qi, c in acts]
    fb = ("A checker read the paper and your conditions. Apply its verdicts below: remove each condition marked "
          "delete; replace each condition marked generalise with the broader kind it gives, using its test, step "
          "and quote (you may word the kind better, but it stays a kind, not an instance). Leave every other "
          "condition unchanged. Questions and conditions are numbered from 1 in the order of your answer. Then "
          "make the sentence name only things that are still conditions. Give the whole YAML again." +
          (" Leave out these questions, which the checker found too broad or the authors' own data: "
           + ", ".join(map(str, sorted(drop_q))) + "." if drop_q else "") +
          "\n\nVerdicts:\n" + json.dumps(verdicts, ensure_ascii=False) + "\n\nYour answer:\n" + open(f"{d}/before_B.yaml").read())
    raw = claude("opus", "medium", base + "\n\n" + fb, f"{d}/questions_retryB.json", False)
    open(f"{d}/questions_B.yaml", "w").write(fence(raw))
    subprocess.run(["python3", "-I", f"{BLANK}/check_quotes.py", checked, f"{d}/questions_B.yaml", log,
                    f"{d}/kept_B.yaml"], stdout=open(f"{d}/quotes_B.json", "w"), stderr=open(f"{d}/quotes_B.err", "w"))
    srcB = f"{d}/kept_B.yaml" if os.path.exists(f"{d}/kept_B.yaml") else f"{d}/questions_B.yaml"
    res = render(d, "B", checked, src=srcB, dest=f"{d}/final.yaml")
    return p, len(fin["questions"]), len(res["questions"])


rows = [l.split("\t") for l in open(f"{OUT}/sample.txt") if l.strip()]
args = [a for a in sys.argv[1:] if a != "--plan"]
if args:
    rows = [r for r in rows if r[0] in args]
if "--plan" in sys.argv:
    print(f"{len(rows)} papers: checker v3 once per paper with questions, writer retry B where it acts")
    sys.exit()
with ThreadPoolExecutor(int(os.environ.get("PAR", "4"))) as ex:
    for p, n1, n2 in ex.map(lambda r: paper(r[0], r[1]), rows):
        print("done", p, "questions before checker", n1, "final", n2, flush=True)
