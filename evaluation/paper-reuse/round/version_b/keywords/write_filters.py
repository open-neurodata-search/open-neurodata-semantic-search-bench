"""Step 4 of PLAN.md: turns each keyword query into a request to OpenNeuro's search, with the site's filters where the need calls for them.

    python3 keywords/write_filters.py test --cap USD    made-up needs (test_filters.json) with expected filters, and requests with planted mistakes
    python3 keywords/write_filters.py run --cap USD     the 188 queries of runs/keywords.jsonl, both versions; needs runs/FREEZE_filters.sha256; resumable

Two versions from the same prompt, which differ only in the filters on offer:
  all        every filter with fixed choices or a range, as a user would find them on the site
  reliable   modality and number of participants, the ones filled in for at least 90% of the public datasets (97% each, 24 Dec 2026)
The model (Opus) sees the sentence, the keyword query and the filters. It may only drop words of the query, not add any. It is not told that a filter hides
datasets with an empty field, because the site doesn't say so either. Sonnet checks, code checks the form, a request with a problem goes back up to RETRIES times.
The request has the fields of OpenNeuro's API (DatasetSearchInput, commit e5884bc). If the filters cover every word, the whole keyword query stays as
keywords, because the site doesn't rank results without any.
Not offered: free-text fields (task, authors, study domain, PET details), which the keywords cover; date, dataset type, BRAIN Initiative, synthetic data;
"Other" as diagnosis or study type, which would hide nearly every dataset that fits.
"""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import write_keywords as wk
cs, O, H = wk.cs, wk.O, wk.H
FIELDS = {
 "modality": ("Modality", ["MRI", "PET", "EEG", "iEEG", "MEG", "NIRS"], "one choice. Keeps datasets with this type of data. MRI stands for every kind of MRI"),
 "subjectCountRange": ("Number of Participants", 200, "from and to, in steps of 10 from 0 to 200, where 200 as the upper end means no limit"),
 "diagnosis": ("Diagnosis", ["Healthy / Control", "Schizophrenia", "ADD/ADHD", "Alzheimers"], "one choice"),
 "species": ("Species", ["Human", "Rat", "Mouse", "Other"], "one choice"),
 "studyStructure": ("Study Type", ["Cross-Sectional", "Longitudinal"], "one choice"),
 "sex": ("Sex", ["Male", "Female"], "one choice. Keeps datasets with participants of this sex"),
 "ageRange": ("Age of Participants", 100, "from and to, in steps of 10 from 0 to 100. Keeps datasets with participants in this range")}
VERSIONS = {"all": list(FIELDS), "reliable": ["modality", "subjectCountRange"]}
offer = lambda v: "\n".join(f"- {k} ({FIELDS[k][0]}): {FIELDS[k][2]}" + (f". Choices: {', '.join(FIELDS[k][1])}" if isinstance(FIELDS[k][1], list) else "") for k in VERSIONS[v])
RULES = """- Set a filter if the need asks for what it does, stated or beyond doubt (patients are human). Leave it alone if the need doesn't settle it, or if no choice fits.
- That something is recorded, such as age or sex, is no reason to set its filter.
- One choice only: if the need asks for several of the choices, leave the filter alone. Patients with healthy controls count as the patients' diagnosis.
- What is only wished for ("Ideally") sets no filter, because a filter excludes the rest.
- If a range doesn't fit the steps, take the next wider one."""
WRITE = """A neuroscientist needs a dataset and searches a catalogue of open neuroscience datasets. The catalogue has a search box and filters. You turn their need and the words they would type into one search request.

THE NEED:
{sentence}

THE WORDS THEY WOULD TYPE:
{query}

THE FILTERS:
{filters}

Filters:
{rules}

Words: start from the words above and leave out those that a filter you set covers fully. Every other word stays, in the same order and spelling. Add none. A filter that is broader than the word doesn't cover it: MRI covers neither "diffusion MRI" nor "fMRI".

Output only this JSON, with only the filters you set: {{"filters": {{"<name>": "<choice>" or [from, to]}}, "words": "..."}}"""
CHECK = """A researcher's need was turned into a search request with filters and words. You check the filters and the words that were left out.

THE NEED:
{sentence}

THE FILTERS ON OFFER:
{filters}

Rules for the filters:
{rules}

FILTERS SET: {set}
WORDS THAT STAY IN THE SEARCH BOX: {kept}
WORDS LEFT OUT BECAUSE A FILTER COVERS THEM: {gone}

List only clear mistakes:
- wrong: a filter that is set against the rules or to a value that doesn't fit.
- missing: a filter that the rules call for and that is not set.
- lost: a word from the list of words left out that no filter that is set covers fully. A filter that is broader than the word doesn't cover it: MRI covers neither "diffusion MRI" nor "fMRI". Words that stay in the search box are not lost, and what neither list names is not your concern.

Output only this JSON, with empty lists if there is nothing: {{"wrong": ["..."], "missing": ["..."], "lost": ["..."]}}"""
tok = lambda s: s.split()


def last(a):
    """The last JSON object of an answer: the checker sometimes corrects itself and writes a second one."""
    dec, d, i = json.JSONDecoder(), None, a.find("{")
    while i >= 0:
        try: d, end = dec.raw_decode(a, i); i = a.find("{", end)
        except ValueError: i = a.find("{", i + 1)
    if d is None: raise ValueError("no JSON")
    return d


def form(d, query, v):
    """(filters, words, words left out, problems of form)"""
    bad, fl = [], {}
    for k, x in (d.get("filters") or {}).items():
        if k not in VERSIONS[v]: bad.append(f"{k} is not on offer"); continue
        c = FIELDS[k][1]; ok = x in c if isinstance(c, list) else isinstance(x, list) and len(x) == 2 and all(type(n) is int and 0 <= n <= c and n % 10 == 0 for n in x) and x[0] < x[1]
        if ok: fl[k] = x
        else: bad.append(f"{k} can't be set to {json.dumps(x)}")
    words, rest, gone = tok(str(d.get("words") or "")), tok(query), []
    for w in words:
        while rest and rest[0] != w: gone.append(rest.pop(0))
        if not rest: bad.append(f"the words must be words of the query in the same order; {w} is not"); break
        rest.pop(0)
    return fl, words, gone + rest, bad


def request(fl, words, query):
    """The input of OpenNeuro's API, as the site would send it."""
    r = {"keywords": [" ".join(words) or query]}
    for k, x in fl.items():
        r[k] = x.lower() if k == "modality" else x
        if k == "subjectCountRange": r[k] = [x[0] or None, None if x[1] == 200 else x[1]]
    return r


def check(sentence, v, fl, kept, gone):
    p = CHECK.format(sentence=sentence, filters=offer(v), rules=RULES, set=json.dumps(fl), kept=" ".join(kept) or "none", gone=", ".join(gone) or "none")
    for extra in ("", "\n\nOutput the JSON only."):
        try: d = last(cs.claude(p + extra, wk.CHECKER)); return {k: [str(x) for x in d[k]] for k in ("wrong", "missing", "lost")}
        except (ValueError, KeyError, TypeError): pass
    return None


def one(sentence, query, v):
    tries, extra = [], ""
    for _ in range(wk.RETRIES + 1):
        a = cs.claude(WRITE.format(sentence=sentence, query=query, filters=offer(v), rules=RULES) + extra, wk.WRITER)
        try: d = wk.js(a); fl, words, gone, bad = form(d, query, v)
        except (ValueError, KeyError, TypeError, AttributeError): extra = "\n\nOutput the JSON only."; tries.append({"request": None, "problems": ["not the JSON that was asked for"]}); continue
        if not bad:
            c = check(sentence, v, fl, words, gone); bad = ["the check could not be read"] if c is None else [f"{k}: {x}" for k, y in c.items() for x in y]; good = True
        else: good = False
        tries.append({"request": request(fl, words, query) if good else None, "filters": fl, "left_out": gone, "problems": bad})
        if not bad: break
        extra = wk.RETRY.format(old=json.dumps(d, ensure_ascii=False), problems="\n".join(f"- {b}" for b in bad)).replace("Write the list", "Write the request")
    end = next((t for t in reversed(tries) if t["request"]), None) or {"request": {"keywords": [query]}, "filters": {}, "left_out": [], "problems": ["no valid request: the plain keywords"]}
    return {k: end[k] for k in ("request", "filters", "left_out")} | {"passed": not end["problems"], "tries": tries}


def test():
    T = json.loads((H / "test_filters.json").read_text()); ex = ThreadPoolExecutor(cs.WORKERS); n = 0
    for t, c in zip(T["check"], ex.map(lambda t: check(t["sentence"], "all", t["filters"], tok(t["kept"]), t["left_out"]), T["check"])):
        got = [k for k, x in (c or {"unreadable": 1}).items() if x]; good = set(t["expected"]) <= set(got) and bool(got) == bool(t["expected"]); n += good
        if not good: print("check:", t["sentence"][:70], "expected", t["expected"], "got", c)
    print(f"checker: {n} of {len(T['check'])} as expected"); jobs = [(t, v) for t in T["write"] for v in VERSIONS]; n = 0
    for (t, v), r in zip(jobs, ex.map(lambda j: one(j[0]["sentence"], j[0]["query"], j[1]), jobs)):
        want = {k: x for k, x in t["filters"].items() if k in VERSIONS[v]}; good = r["filters"] == want; n += good
        print(f"{'ok ' if good else 'BAD'} {v:8} {t['query']}\n      -> {json.dumps(r['request'])} tries {len(r['tries'])}, passed {r['passed']}" + ("" if good else f"\n      expected {want}") + "".join(f"\n      problem: {p}" for x in r["tries"] for p in x["problems"]))
    print(f"filters as expected: {n} of {len(jobs)} | ${cs.spent:.2f}")


def run():
    import subprocess
    if subprocess.run(["sha256sum", "-c", "--quiet", str(O / "FREEZE_filters.sha256")], cwd=H.parent).returncode: sys.exit("not frozen, or changed since")
    sent = {r["question"]: r["sentence"] for r in map(json.loads, open(H.parent / "sentences/runs/sentences_v6.jsonl"))}; K = [json.loads(l) for l in open(O / "keywords.jsonl")]; rows, stop = [], None

    def work(j):
        try: return {"question": j[0]["question"], "version": j[1], **one(sent[j[0]["question"]], j[0]["query"], j[1])}
        except cs.Stop as e: return e
    jobs = [(k, v) for k in K for v in VERSIONS]
    with ThreadPoolExecutor(cs.WORKERS) as ex:
        for k, r in enumerate(ex.map(work, jobs), 1):
            if isinstance(r, dict): rows.append(r)
            else: stop = str(r)
            if k % 20 == 0: (O / "progress_filters.txt").write_text(f"{len(rows)} of {k} written, ${cs.spent:.2f}\n")
    t = O / "filters.tmp"; t.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)); t.replace(O / "filters.jsonl")
    print(f"{len(rows)} of {len(jobs)} written, {sum(r['passed'] for r in rows)} passed, ${cs.spent:.2f}", stop or "")


if __name__ == "__main__": test() if sys.argv[1] == "test" else run()
