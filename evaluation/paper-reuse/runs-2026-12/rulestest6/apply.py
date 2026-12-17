"""Apply the v5 checker's verdicts (out/check_<p>.json) to the v4 questions of chosen papers: one writer call per
paper (Opus medium, caching off), the same retry B as rulestest4/run.py but under qgen_prompts/task_a_rules_v5.txt, then the
quote check and the render by code. Output in rulestest6/<p>/final.yaml; the v4 files are not touched.
Only verdicts generalise or delete are applied, plus the decisions in manual_verdicts.json, which replace the
checker's verdict for the same condition. Resumable: the writer call is a file. Local only: question text.
Usage: python3 apply.py PMC... [PMC...]     (MAXUSD=... optional)
"""
import json, os, subprocess, sys

import yaml

H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
os.environ["OUTDIR"] = "rulestest6"
ns = {"__file__": f"{R}/rulestest4/run.py", "__name__": "v4run"}
exec(open(f"{R}/rulestest4/run.py").read().split("\nrows = [l.split")[0], ns)  # functions only, no run
TASK = open(f"{R}/qgen_prompts/task_a_rules_v5.txt").read()
RERUN = set(open(f"{R}/rulestest5b/sample.txt").read().split())
KIND = dict(l.split("\t")[:2] for l in open(f"{R}/rulestest5/sample.txt") if l.strip())

for p in sys.argv[1:]:
    d = f"{H}/{p}"; os.makedirs(d, exist_ok=True)
    fin = yaml.safe_load(open(f"{R}/{'rulestest5b' if p in RERUN else 'rulestest5'}/{p}/final.yaml"))
    chk = ns["parse_check"](json.load(open(f"{H}/out/check_{p}.json"))["result"])
    acts = [(q["question"], c) for q in chk["questions"] for c in q["conditions"] if c.get("verdict") in ("generalise", "delete")]
    man = json.load(open(f"{H}/manual_verdicts.json")).get(p, []) if os.path.exists(f"{H}/manual_verdicts.json") else []
    over = {(m["question"], m["condition"]) for m in man}  # a manual decision replaces the checker's verdict
    acts = [(qi, c) for qi, c in acts if (qi, c["condition"]) not in over] + [(m["question"], m) for m in man]
    checked = f"{R}/big2/{p}/{p}.checked.txt"
    log = ns["LOGS"]["new" if KIND[p] == "link_only" else "full"]
    before = {"pmcid": fin.get("pmcid"), "questions": [{k: v for k, v in q.items() if k not in ("relevant_if", "partially_if")}
                                                       for q in fin["questions"]]}
    yaml.safe_dump(before, open(f"{d}/before_B.yaml", "w"), allow_unicode=True, sort_keys=False, width=1000)
    verdicts = [{"question": qi, **{k: c.get(k) for k in ("condition", "verdict", "why", "broader", "test", "step", "quote") if c.get(k)}}
                for qi, c in acts]
    json.dump(verdicts, open(f"{d}/verdicts.json", "w"), indent=1, ensure_ascii=False)
    fb = ("A checker read the paper and your conditions. Apply its verdicts below: remove each condition marked "
          "delete; replace each condition marked generalise with the broader kind it gives, using its test, step "
          "and quote (you may word the kind better, but it stays a kind, not an instance). Leave every other "
          "condition unchanged. Questions and conditions are numbered from 1 in the order of your answer. Then "
          "make the sentence name only core conditions that are still there, and mark them in_sentence. Give the whole YAML again."
          "\n\nVerdicts:\n" + json.dumps(verdicts, ensure_ascii=False) + "\n\nYour answer:\n" + open(f"{d}/before_B.yaml").read())
    try:
        raw = ns["claude"]("opus", "medium", TASK + "\n\nThe paper:\n\n" + open(checked).read() + "\n\n" + fb,
                           f"{d}/questions_B.json", False)
    except ns["Halt"] as e:
        print(p, "incomplete:", e); continue
    open(f"{d}/questions_B.yaml", "w").write(ns["fence"](raw))
    subprocess.run(["python3", "-I", f"{ns['BLANK']}/check_quotes.py", checked, f"{d}/questions_B.yaml", log, f"{d}/kept_B.yaml"],
                   stdout=open(f"{d}/quotes_B.json", "w"), stderr=open(f"{d}/quotes_B.err", "w"))
    src = f"{d}/kept_B.yaml" if os.path.exists(f"{d}/kept_B.yaml") else f"{d}/questions_B.yaml"
    res = ns["render"](d, "B", checked, src=src, dest=f"{d}/final.yaml")
    print(p, "verdicts applied", len(verdicts), "| conditions before",
          [len(q["conditions"]) for q in fin["questions"]], "after", [len(q["conditions"]) for q in res["questions"]],
          "| dropped by code", len(res["dropped_by_code"]),
          "| cost $%.2f" % (json.load(open(f"{d}/questions_B.json")).get("total_cost_usd") or 0), flush=True)
