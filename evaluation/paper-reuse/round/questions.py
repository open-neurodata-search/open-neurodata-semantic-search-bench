"""Step 7: from blanked papers to the ordered pool of questions.

    questions.py write BLANKED_DIR PROMPTS_DIR CATALOGUE.tsv OUT --seed COMMIT_HASH --papers 1-300 [--shard K/N]
    questions.py order POOL.jsonl OUT [OUT ...]

The papers that may be read are those with a dataset found by code (blank.py) and not in dry_run_papers.txt as `pool`.
Code sorts them once by sha256(seed + PMCID); --papers takes a range of places in this order. Papers are read down the
order, range by range, until there are enough questions; nobody picks papers.
write, per paper:
  1. attack.md on two models; apply_check.py blanks what either lists.
  2. collect.md writes the questions; code checks the fields and every quote (check_quotes.py). What fails goes
     back once with the reasons; a question that fails again is dropped.
  3. A question stays if a dataset it used is in the catalogue.
  A paper whose prompt the model refuses three times gives no question and is counted as "no question, model refused".
order: the questions of all ranges read so far, in the order of their papers. It refuses if a paper in between was not
finished, so no paper can be left out unseen. Labelling goes down this order.
Local to the run: every file names papers or holds questions and is sealed. Only counts are printed.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import yaml

from agent import Agent, Halt, Refused, last_json

HERE = os.path.dirname(os.path.abspath(__file__))
BLANK = f"{HERE}/../blanking"
spec = importlib.util.spec_from_file_location("check_quotes", f"{BLANK}/check_quotes.py")
cq = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cq)


def listed(path):
    """{PMCID: second column} of a list file."""
    return {w[0]: w[1] for w in (l.split() for l in open(path)) if len(w) > 1 and not w[0].startswith("#")}


def fence(text):
    m = re.search(r"```(?:ya?ml)?\s*\n(.*?)```", text, re.S)
    return m.group(1) if m else text


def field_errors(doc, text):
    """What is wrong with the writer's answer, as a list the writer can act on. text: the normalised paper."""
    if not isinstance(doc, dict) or not (doc.get("questions") or doc.get("no_question")):
        return [{"problem": "not the YAML asked for: it needs `questions` or `no_question`"}]
    qs = doc.get("questions") or []
    if not isinstance(qs, list) or not all(isinstance(q, dict) for q in qs):
        return [{"problem": "`questions` is not a list of questions"}]
    errors = [{"problem": "more than three questions"}] if len(qs) > 3 else []
    for i, q in enumerate(qs, 1):
        bad = lambda why, **k: errors.append({"question": i, "problem": why, **k})
        if not str(q.get("sentence") or "").strip():
            bad("no sentence")
        conds = q.get("conditions")
        if not isinstance(conds, list) or not all(isinstance(c, dict) for c in conds):
            bad("`conditions` is not a list of conditions")
            continue
        if not any(c.get("level") == "core" for c in conds):
            bad("no core condition")
        for j, c in enumerate(conds, 1):
            if not str(c.get("text") or "").strip():
                bad("no text", condition=j)
            if c.get("level") not in ("core", "secondary"):
                bad("level is not core or secondary", condition=j)
            if not c.get("quote") or not cq.found(str(c["quote"]), text):
                bad("quote not found in the paper", condition=j)
        for s in q.get("evidence") or []:
            if not cq.found(str(s), text):
                bad("evidence quote not found in the paper", quote=s)
        named = {p for s in q.get("evidence") or [] for p in cq.PLACEHOLDER.findall(str(s))}
        if not q.get("used") or not set(q["used"]) & named:
            bad("no placeholder in `used` that an evidence quote names")
    return errors


def parse(answer):
    try:
        return yaml.safe_load(fence(answer))
    except yaml.YAMLError as e:
        return {"questions": [], "_yaml": str(e)[:300]}


class Writer:
    def __init__(self, blanked, prompts, catalogue, out, cfg):
        self.blanked, self.out, self.cfg = blanked, out, cfg
        self.prompt = {k: open(f"{prompts}/{k}.md").read() for k in ("attack", "collect")}
        self.catalogue = {l.split("\t")[0].strip() for l in open(catalogue) if not l.startswith("#")}
        self.seen = listed(f"{HERE}/../seen_papers.txt")
        self.agent = Agent(out, cfg["effort"])
        for d in ("papers", "checked"):
            os.makedirs(f"{out}/{d}", exist_ok=True)

    def check_blanking(self, e):
        """Both attackers' lists applied to the blanked text -> path of the checked text."""
        p = e["pmcid"]
        src, dst = f"{self.blanked}/{p}.blanked.txt", f"{self.out}/checked/{p}.checked.txt"
        facts = {t: {"id": ds, **{k: e["facts"][ds].get(k) for k in ("name", "authors", "institutions")}}
                 for t, ds in e["placeholders"].items()}
        prompt = (f"{self.prompt['attack']}\n\nBLANKED IDENTIFIERS:\n{json.dumps(facts, ensure_ascii=False)}"
                  f"\n\nTHE PAPER:\n\n{open(src).read()}")
        lists = []
        for n, model in enumerate(self.cfg["attack"], 1):
            got = last_json(self.agent.call(f"{p}.attack{n}", model, prompt), "passages")
            if got is None:  # no readable list: asked once more, then the paper stops rather than go on half checked
                got = last_json(self.agent.call(f"{p}.attack{n}b", model, prompt + "\n\nAnswer with the JSON only."), "passages")
            if got is None:
                return None
            lists.append(f"{self.out}/checked/{p}.attack{n}.json")
            json.dump(got, open(lists[-1], "w"), ensure_ascii=False)
        r = subprocess.run([sys.executable, "-I", f"{BLANK}/apply_check.py", src, dst, *lists], capture_output=True, text=True)
        if r.returncode:
            return None
        open(f"{self.out}/checked/{p}.apply.json", "w").write(r.stdout)
        return dst

    def paper(self, e):
        p = e["pmcid"]
        path = f"{self.out}/papers/{p}.json"
        if os.path.exists(path):
            return json.load(open(path))["status"]
        try:
            res = self.read(e)
        except Refused:
            res = {"pmcid": p, "place": e["place"], "status": "no question, model refused", "questions": []}
        tmp = f"{path}.tmp"
        json.dump(res, open(tmp, "w"), ensure_ascii=False, indent=1)
        os.replace(tmp, path)
        return res["status"]

    def read(self, e):
        p = e["pmcid"]
        checked = self.check_blanking(e)
        res = {"pmcid": p, "place": e["place"], "status": "blanking check unreadable", "questions": []}
        if checked:
            text = open(checked).read()
            norm = cq.norm(text)
            base = f"{self.prompt['collect']}\n\nTHE PAPER:\n\n{text}"
            answer = self.agent.call(f"{p}.collect", self.cfg["collect"], base)
            doc = parse(answer)
            errors = field_errors(doc, norm)
            if errors:
                answer = self.agent.call(
                    f"{p}.collect_retry", self.cfg["collect"], base + "\n\nYour answer below failed these checks. Fix "
                    "only what they name, keep the rest, and give the whole YAML again.\n\nFAILED CHECKS:\n"
                    + json.dumps(errors, ensure_ascii=False) + f"\n\nYOUR ANSWER:\n{fence(answer)}")
                doc = parse(answer)
                errors = field_errors(doc, norm)
            res = self.keep(e, doc, errors)
        return res

    def keep(self, e, doc, errors):
        p = e["pmcid"]
        res = {"pmcid": p, "place": e["place"], "questions": [], "errors": errors}
        if any("question" not in x for x in errors):
            return {**res, "status": "answer unreadable"}
        if not doc.get("questions"):
            return {**res, "status": "no question", "reason": doc.get("no_question")}
        failed = {x["question"] for x in errors}
        for i, q in enumerate(doc["questions"], 1):
            named = {x for s in q.get("evidence") or [] for x in cq.PLACEHOLDER.findall(str(s))}
            used = [e["placeholders"][x] for x in q.get("used") or [] if x in named and x in e["placeholders"]]
            if i in failed or not set(used) & self.catalogue:
                continue
            group = self.seen.get(p)
            res["questions"].append({
                "id": f"{p}_q{i}", "paper": p, "sentence": str(q["sentence"]).strip(),
                "conditions": [{k: c[k] for k in ("text", "level", "quote")} for c in q["conditions"]],
                "used": sorted(set(used)), "evidence": q["evidence"],
                **{f"{g}_for": ["BIDS-Eye"] if group == g else [] for g in ("development", "held_out")}})
        return {**res, "status": "kept" if res["questions"] else "questions dropped by code"}


def write(a):
    cfg = yaml.safe_load(open(f"{HERE}/config.yaml"))
    skip = {p for p, kind in listed(f"{HERE}/../dry_run_papers.txt").items() if kind == "pool"}
    if a.include_dry_run:
        skip = set()
    log = [json.loads(l) for l in open(f"{a.blanked}/blank_log.jsonl")]
    papers = sorted((e for e in log if e.get("datasets") and e["pmcid"] not in skip),
                    key=lambda e: hashlib.sha256((a.seed + e["pmcid"]).encode()).hexdigest())
    for place, e in enumerate(papers, 1):
        e["place"] = place
    lo, hi = map(int, a.papers.split("-"))
    k, n = map(int, a.shard.split("/"))
    todo = papers[lo - 1:hi][k::n]
    print(f"{len(log)} papers, {sum(not e.get('datasets') for e in log)} without a dataset found by code, "
          f"{sum(e['pmcid'] in skip for e in log)} read in a dry run, {len(papers)} in the order; "
          f"places {a.papers}, shard {k}/{n}: {len(todo)} to read")
    w = Writer(a.blanked, a.prompts, a.catalogue, a.out, cfg)

    def safe(e):
        try:
            return w.paper(e)
        except Halt:
            return "not finished"

    with ThreadPoolExecutor(int(os.environ.get("PAR", "4"))) as ex:
        status = Counter(ex.map(safe, todo))
    json.dump(dict(status), open(f"{a.out}/status.json", "w"))
    print("papers:", dict(status))
    print(w.agent.summary())
    if status["not finished"]:
        sys.exit("not finished: run the same step again to go on")


def order(a):
    papers = {}
    for d in a.outs:
        for f in os.listdir(f"{d}/papers"):
            if f.endswith(".json"):
                p = json.load(open(f"{d}/papers/{f}"))
                papers[p["place"]] = p
    gaps = set(range(1, max(papers, default=0) + 1)) - set(papers)
    if gaps:
        sys.exit(f"{len(gaps)} papers in between were not finished: finish their range first")
    ranked = [q for place in sorted(papers) for q in papers[place]["questions"]]
    print(f"{len(papers)} papers read:", dict(Counter(p["status"] for p in papers.values())))
    with open(a.pool, "w") as f:
        f.writelines(json.dumps({"place": i, **q}, ensure_ascii=False) + "\n" for i, q in enumerate(ranked, 1))
    groups = Counter("development" if q["development_for"] else "held out" if q["held_out_for"] else "new" for q in ranked)
    print(f"{len(ranked)} questions in the pool; by paper for BIDS-Eye: {dict(groups)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("write")
    for x in ("blanked", "prompts", "catalogue", "out"):
        s.add_argument(x)
    s.add_argument("--seed", required=True)
    s.add_argument("--papers", required=True, help="places in the order, e.g. 1-300")
    s.add_argument("--shard", default="0/1")
    s.add_argument("--include-dry-run", action="store_true", help="for tests on papers the round leaves out")
    s = sub.add_parser("order")
    s.add_argument("pool")
    s.add_argument("outs", nargs="+")
    a = ap.parse_args()
    (write if a.cmd == "write" else order)(a)
