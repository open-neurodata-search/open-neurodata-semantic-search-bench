"""Build rate.html: a blind set of questions to rate by hand, with the paper text and the writer's quotes marked.

15 questions from big2 run 1 (the same draw as big2/rate_these.md, seed 20261212) and 15 from armB run 1
(seed 20261214), shuffled together (seed 20261215). Which arm wrote which question is in key.json, not in the page.
Usage: python3 make_rating_page.py   (from any folder; paths are relative to this file)
"""
import importlib.util, json, os, random

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.dirname(HERE)
CQ = "/home/paul_johannssen/Desktop/open-neurodata-semantic-search-bench/evaluation/paper-reuse/blanking/check_quotes.py"
spec = importlib.util.spec_from_file_location("check_quotes", CQ)
cq = importlib.util.module_from_spec(spec); spec.loader.exec_module(cq)


def norm_map(text):
    """Normalise as check_quotes.norm does, keeping for each output char the index of its source char."""
    out, idx = [], []
    for i, ch in enumerate(text):
        s = cq.unicodedata.normalize("NFKC", ch).translate(str.maketrans(cq.QUOTES)).translate(cq.DASHES)
        s = s.replace("…", "...")
        for c in s:
            if c.isspace():
                if out and out[-1] == " ":
                    continue
                c = " "
            out.append(c); idx.append(i)
    return "".join(out), idx


def spans(quote, ntext, idx):
    """Character spans in the original text for each part of the quote (split at '...'), or [] if not found."""
    res, pos = [], 0
    for part in [p.strip(" .") for p in cq.norm(quote).split("...")]:
        if not part:
            continue
        i = ntext.find(part, pos)
        if i < 0:
            return []
        res.append([idx[i], idx[i + len(part) - 1] + 1])
        pos = i + len(part)
    return res


def pick(run_dir, seed):
    allq = json.load(open(f"{RUNS}/{run_dir}/questions_all.json"))
    r1 = [q for q in allq if q["run"] == "r1"]
    return [(run_dir, q) for q in random.Random(seed).sample(r1, min(15, len(r1)))]


items = pick("big2", 20261212) + pick("armB", 20261214)
random.Random(20261215).shuffle(items)

papers, out, key = {}, [], {}
for n, (run_dir, q) in enumerate(items, 1):
    p = q["pmcid"]
    fin = yaml.safe_load(open(f"{RUNS}/{run_dir}/{p}/final_r1.yaml"))
    full = next(x for x in fin["questions"] if x["sentence"] == q["sentence"])
    if p not in papers:
        papers[p] = open(f"{RUNS}/big2/{p}/{p}.checked.txt", encoding="utf-8").read()
    ntext, idx = norm_map(papers[p])
    ev = [{"quote": e, "spans": spans(e, ntext, idx)} for e in full.get("evidence") or []]
    item_id = f"Q{n:02d}"
    key[item_id] = {"arm": run_dir, "pmcid": p, "sentence": q["sentence"]}
    out.append({"id": item_id, "pmcid": p, "kind": q["kind"], "sentence": full["sentence"],
                "relevant_if": full.get("relevant_if", ""), "partially_if": full.get("partially_if", ""),
                "used": full.get("used") or [], "used_accessions": full.get("used_accessions") or [],
                "why": full.get("why_this_need", ""), "evidence": ev})

data = {"items": out, "papers": papers}
html = open(f"{HERE}/template.html", encoding="utf-8").read().replace(
    "/*DATA*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
open(f"{HERE}/rate.html", "w", encoding="utf-8").write(html)
json.dump(key, open(f"{HERE}/key.json", "w"), indent=1, ensure_ascii=False)
missing = sum(1 for it in out for e in it["evidence"] if not e["spans"])
print(f"{len(out)} questions, {len(papers)} papers, {missing} quotes not located, {os.path.getsize(HERE + '/rate.html')//1024} KB")
