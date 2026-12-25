"""Step 7 of the round (protocol 2026-12b, version 9): turns each sentence into Neurobagel's filters. Neurobagel has no text search.

    python3 neurobagel/write_neurobagel.py test --cap USD    made-up needs and filters with planted mistakes (test_neurobagel.json)
    python3 neurobagel/write_neurobagel.py run --cap USD     the 188 sentences; needs runs/FREEZE.sha256; resumable; writes runs/filters.jsonl

Opus sees the sentence and the filters with the terms of Neurobagel's OpenNeuro node (terms.json, 25 Dec 2026; terms without a name left out). Sonnet checks, code checks the form,
filters with a problem go back up to RETRIES times. Opus also lists the needs no filter can express, so that we can count the questions Neurobagel can express fully.
The model is not told how many datasets carry a term. The filters are applied to the local copy (index.py): nothing is sent to Neurobagel."""
import json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / "keywords"))
import write_keywords as wk, write_filters as wf
cs, O = wk.cs, H / "runs"; O.mkdir(exist_ok=True); cs.C, cs.LEDGER = O / "calls", O / "ledger.jsonl"; cs.spent = sum(json.loads(l)["usd"] for l in open(cs.LEDGER)) if cs.LEDGER.exists() else 0.0
TERMS = json.loads((H / "terms.json").read_text()); LISTS = ("image_modal", "diagnosis", "assessment", "pipeline"); NUM = ("min_age", "max_age", "min_num_imaging_sessions", "min_num_phenotypic_sessions")
FILTERS = "\n".join(["- min_age, max_age: a number in years, each may be used alone", "- sex: Male or Female", *(f"- {k} ({n}): a list with one or more of: {'; '.join(TERMS[k])}" for k, n in zip(LISTS, ("type of scan", "diagnosis", "questionnaire or test", "processing already done"))),
    "- min_num_imaging_sessions: at least this many scan sessions of the same participant, counting only sessions that have every type of scan and processing you set", "- min_num_phenotypic_sessions: at least this many sessions with participant data, counting only sessions that meet the filters for age, sex, diagnosis and test"])
RULES = """- A dataset is found if at least one participant meets all filters together. If a list has several entries, that participant needs every one of them.
- Set a filter if the need asks for what it does, stated or beyond doubt (functional MRI is BOLD fMRI; anatomical or structural MRI is T1-weighted MRI; children up to 12 is max_age 12). Leave it alone if the need doesn't settle it or no term fits.
- For patients and a healthy comparison group, set the patients' diagnosis only, because nobody has both. If the need asks for two groups of patients, or for one type of scan or another, leave that filter alone.
- A diagnosis or test that is not in the list is not replaced by a broader or related one.
- That something is recorded, such as age or sex, is no reason to set its filter.
- What is only wished for ("Ideally") sets no filter, because a filter excludes the rest."""
WRITE = """A neuroscientist needs a dataset and uses a search tool that has only filters, no text search. You turn their need into the filters.

THE NEED:
{sentence}

THE FILTERS:
{filters}

Rules:
{rules}

Then list every requirement of the need, wishes left out, that the filters you set don't express, or express only in part.

Output only this JSON, with only the filters you set: {{"filters": {{"<name>": <value>}}, "not_expressed": ["..."]}}"""
CHECK = """A researcher's need was turned into filters of a search tool that has no text search. You check them.

THE NEED:
{sentence}

THE FILTERS ON OFFER:
{filters}

Rules:
{rules}

FILTERS SET: {set}
REQUIREMENTS SAID TO BE NOT EXPRESSED, OR ONLY IN PART: {left}

List only clear mistakes:
- wrong: a filter that is set against the rules or to a value that doesn't fit.
- missing: a filter that the rules call for and that is not set.
- hidden: a requirement of the need, not a wish, that no filter set expresses fully and that is missing from the line REQUIREMENTS SAID TO BE NOT EXPRESSED above. A requirement named in that line is not hidden, whatever its wording: the search tool simply can't express it.

Output only this JSON, with empty lists if there is nothing: {{"wrong": ["..."], "missing": ["..."], "hidden": ["..."]}}"""


def form(d):
    fl, bad = {}, []
    for k, x in (d.get("filters") or {}).items():
        if k in NUM: ok = type(x) in (int, float) and 0 <= x <= 120
        elif k == "sex": ok = x in TERMS["sex"]
        else: ok = k in LISTS and isinstance(x, list) and bool(x) and all(t in TERMS[k] for t in x)
        if ok: fl[k] = sorted(x) if isinstance(x, list) else x
        else: bad.append(f"{k} can't be set to {json.dumps(x)}")
    return fl, bad


def request(fl):
    """The query of Neurobagel's API."""
    r = {k: x if k in NUM else TERMS["sex"][x] if k == "sex" else [TERMS[k][t] for t in x] for k, x in fl.items()}
    if "pipeline" in r: r["pipeline"] = [{"name": p} for p in r["pipeline"]]
    return r


def check(sentence, fl, left):
    p = CHECK.format(sentence=sentence, filters=FILTERS, rules=RULES, set=json.dumps(fl), left="; ".join(left) or "none")
    for extra in ("", "\n\nOutput the JSON only."):
        try: d = wf.last(cs.claude(p + extra, wk.CHECKER)); return {k: [str(x) for x in d[k]] for k in ("wrong", "missing", "hidden")}
        except (ValueError, KeyError, TypeError): pass
    return None


def one(sentence):
    tries, extra = [], ""
    for _ in range(wk.RETRIES + 1):
        a = cs.claude(WRITE.format(sentence=sentence, filters=FILTERS, rules=RULES) + extra, wk.WRITER)
        try: d = wf.last(a); fl, bad = form(d); left = [str(x) for x in d["not_expressed"]]
        except (ValueError, KeyError, TypeError, AttributeError): extra = "\n\nOutput the JSON only."; tries.append({"filters": None, "problems": ["not the JSON that was asked for"]}); continue
        good = not bad
        if good: c = check(sentence, fl, left); bad = ["the check could not be read"] if c is None else [f"{k}: {x}" for k, y in c.items() for x in y]
        tries.append({"filters": fl if good else None, "not_expressed": left, "problems": bad})
        if not bad: break
        extra = wk.RETRY.format(old=json.dumps(d, ensure_ascii=False), problems="\n".join(f"- {b}" for b in bad)).replace("Write the list", "Write the filters")
    end = next((t for t in reversed(tries) if t["filters"] is not None), {"filters": {}, "not_expressed": ["no valid filters"], "problems": ["no valid filters"]})
    return {"request": request(end["filters"]), "filters": end["filters"], "not_expressed": end["not_expressed"], "passed": not end["problems"], "tries": tries}


def test():
    T = json.loads((H / "test_neurobagel.json").read_text()); ex = ThreadPoolExecutor(cs.WORKERS); n = 0
    for t, c in zip(T["check"], ex.map(lambda t: check(t["sentence"], t["filters"], t["not_expressed"]), T["check"])):
        got = [k for k, x in (c or {"unreadable": 1}).items() if x]; good = set(t["expected"]) <= set(got) and bool(got) == bool(t["expected"]); n += good
        if not good: print("check:", t["sentence"][:80], "expected", t["expected"], "got", c)
    print(f"checker: {n} of {len(T['check'])} as expected"); n = 0
    for t, r in zip(T["write"], ex.map(lambda t: one(t["sentence"]), T["write"])):
        good = r["filters"] == {k: sorted(x) if isinstance(x, list) else x for k, x in t["filters"].items()} and bool(r["not_expressed"]) == t["something_left"]; n += good
        print(f"{'ok ' if good else 'BAD'} {t['sentence']}\n      -> {json.dumps(r['filters'])} left: {r['not_expressed']} tries {len(r['tries'])}, passed {r['passed']}" + ("" if good else f"\n      expected {t['filters']}, something left: {t['something_left']}") + "".join(f"\n      problem: {p}" for x in r["tries"] for p in x["problems"]))
    print(f"as expected: {n} of {len(T['write'])} | ${cs.spent:.2f}")


def run():
    import subprocess
    if subprocess.run(["sha256sum", "-c", "--quiet", str(O / "FREEZE.sha256")], cwd=H.parent).returncode: sys.exit("not frozen, or changed since")
    Q = [json.loads(l) for l in open(H.parent / "sentences/runs/sentences_v6.jsonl")]; rows, stop = [], None

    def work(q):
        try: return {"question": q["question"], **one(q["sentence"])}
        except cs.Stop as e: return e
    with ThreadPoolExecutor(cs.WORKERS) as ex:
        for k, r in enumerate(ex.map(work, Q), 1):
            if isinstance(r, dict): rows.append(r)
            else: stop = str(r)
            if k % 10 == 0: (O / "progress.txt").write_text(f"{len(rows)} of {k} written, ${cs.spent:.2f}\n")
    t = O / "filters.tmp"; t.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)); t.replace(O / "filters.jsonl")
    print(f"{len(rows)} of {len(Q)} written, {sum(r['passed'] for r in rows)} passed, {sum(not r['not_expressed'] for r in rows)} express every need, ${cs.spent:.2f}", stop or "")


if __name__ == "__main__": test() if sys.argv[1] == "test" else run()
