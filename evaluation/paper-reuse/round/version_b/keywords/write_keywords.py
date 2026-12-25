"""Step 4 of PLAN.md: one keyword query per question, from the sentence alone, the same for every keyword engine.

    python3 keywords/write_keywords.py test --cap USD    made-up sentences (test_write.json) and made-up queries with planted mistakes (test_check.json)
    python3 keywords/write_keywords.py run --cap USD     the 188 questions of sentences/runs/sentences_v6.jsonl; needs runs/FREEZE.sha256 (sha256sum of
                                                         this file, the two tests and the sentences); start again to resume

The writer (Opus) sees the sentence and what the search box does: no condition list, paper, dataset, engine or result. The checker (Sonnet) sees the
sentence, the query and what was left out. Code checks the form. A query with a problem goes back with it, up to RETRIES times; after that the last
version stays and is marked. T2* keeps its star; an engine that reads * as an operator gets it escaped, the same way for every question. No question is dropped, and nobody picks between versions. No query is searched before all are written and hashed.
"""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; sys.dont_write_bytecode = True; sys.path.insert(0, str(H.parent / "conditions"))
import check_support as cs
O = H / "runs"; O.mkdir(exist_ok=True); cs.C, cs.LEDGER, cs.WORKERS = O / "calls", O / "ledger.jsonl", 3
cs.spent = sum(json.loads(l)["usd"] for l in open(cs.LEDGER)) if cs.LEDGER.exists() else 0.0
WRITER, CHECKER, RETRIES = "claude-opus-5-6", "claude-sonnet-5-5", 3
REASONS = {"relation": "how things belong together, in which order, or for whom (the same participants, each participant, before and after), which single words can't say",
           "amount": "a number, a minimum or a range, which would only match the digits",
           "absence": "something the dataset must not have; typing it would find it",
           "every_entry": "nearly every dataset in the catalogue has it, so the word doesn't tell them apart",
           "implied": "a term that is already in the query says it"}
WHY = "\n".join(f"- {k}: {v}" for k, v in REASONS.items())
BOX = "The search box compares the typed words with the title and the description of each dataset. A dataset is found if some of the words occur in it, and ranks higher the more of them occur and the rarer they are. It does not understand sentences."
WRITE = """A neuroscientist needs an existing dataset and uses the search box of a catalogue of open neuroscience datasets. You write the words they type.

{box}

THE NEED:
{sentence}

First list every requirement in the need, wishes after "Ideally" included, one property each. Then give for each one the search terms, or the reason why it is left out.

Terms:
- A term is one word or a fixed expression of a few words. Use the word the description of such a dataset would most likely use, usually the common name or abbreviation in the field.
- One wording per requirement, no synonyms side by side. Do not repeat a word that is already in the query.
- As specific as the need, neither narrower nor broader. Add nothing the need does not ask for. Do not replace a general property by one well-known case of it: "a questionnaire on sleepiness" is not "Epworth", unless the need names it.
- If the need says "A or B" or gives examples, use the terms for all of them.
- Plain words only: no sentence, no quotation marks, no AND, OR, + or -.

Leaving out: every requirement that words can express has to be in the query. Leave one out only for one of these reasons:
{why}
That a term might find little, or that the query gets long, is no reason. If only a part of a requirement can be typed, type that part and give the reason for the rest.

Output only this JSON: {{"requirements": [{{"requirement": "...", "terms": ["..."], "left_out": "what is not in the query, or null", "reason": "relation|amount|absence|every_entry|implied, or null"}}, ...]}}"""
CHECK = """A researcher's need was turned into words for a search box. You check the translation.

{box}

THE NEED:
{sentence}

THE QUERY:
{query}

LEFT OUT, WITH REASON:
{left}

Valid reasons:
{why}

List three kinds of mistakes, and only clear ones:
- missing: a property the need asks for that is neither in the query, in any usual wording, nor in the list of what was left out.
- bad_reason: something left out that words could express, or whose reason does not hold.
- added: a word in the query that asks for something the need does not ask for, or for something narrower or broader. One well-known case in place of a general property is narrower: "Epworth" for "a questionnaire on sleepiness". A usual name or abbreviation for what the need says is not an addition.
Whether the query would find much does not matter.

Output only this JSON, with empty lists if there is nothing: {{"missing": ["..."], "bad_reason": ["..."], "added": ["..."]}}"""
RETRY = "\n\nAn earlier version was:\n{old}\n\nIt has these problems:\n{problems}\nWrite the list again without them."
js = lambda a: json.loads(a[a.index("{"):a.rindex("}") + 1])


def build(d):
    """(query, left out, problems of form). The query holds each word once, in the order of the requirements."""
    bad, terms, left, seen = [], [], [], set()
    for r in d["requirements"]:
        t = [re.sub(r"\s+", " ", str(x)).strip() for x in r.get("terms") or []]
        for x in t:
            if re.search(r'[+|"*()~\\]|(?<!\w)-|\b(AND|OR|NOT)\b', x.replace("T2*", "T2")): bad.append(f"the term {x} has a sign or an operator")
        terms += [x for x in t if x]
        if r.get("left_out") or not t:
            if r.get("reason") not in REASONS: bad.append(f"no valid reason for leaving out: {r.get('left_out') or r.get('requirement')}")
            left.append([str(r.get("left_out") or r.get("requirement")), r.get("reason")])
    words = [w for w in " ".join(terms).replace(",", " ").split() if not (w.lower() in seen or seen.add(w.lower()))]
    if not words: bad.append("the query is empty")
    return " ".join(words), left, bad


def check(sentence, query, left):
    p = CHECK.format(box=BOX, sentence=sentence, query=query, left="\n".join(f"- {a} ({b})" for a, b in left) or "- nothing", why=WHY)
    for extra in ("", "\n\nOutput the JSON only."):
        try: d = js(cs.claude(p + extra, CHECKER)); return {k: [str(x) for x in d[k]] for k in ("missing", "bad_reason", "added")}
        except (ValueError, KeyError, TypeError): pass
    return None


def one(sentence):
    tries, extra = [], ""
    for _ in range(RETRIES + 1):
        a = cs.claude(WRITE.format(box=BOX, sentence=sentence, why=WHY) + extra, WRITER)
        try: d = js(a); q, left, bad = build(d)
        except (ValueError, KeyError, TypeError, AttributeError): tries.append({"query": None, "problems": ["not the JSON that was asked for"]}); extra = "\n\nOutput the JSON only."; continue
        if not bad:
            c = check(sentence, q, left); bad = ["the check could not be read"] if c is None else [f"{k}: {x}" for k, v in c.items() for x in v]
        tries.append({"query": q, "left_out": left, "requirements": d["requirements"], "problems": bad})
        if not bad: break
        extra = RETRY.format(old=json.dumps(d, ensure_ascii=False), problems="\n".join(f"- {b}" for b in bad))
    last = next((t for t in reversed(tries) if t["query"]), None)
    if last is None: raise RuntimeError("no readable query")
    return {"query": last["query"], "left_out": last["left_out"], "requirements": last["requirements"], "passed": not last["problems"], "tries": tries}


def test():
    T = json.loads((H / "test_check.json").read_text()); ok = 0
    with ThreadPoolExecutor(cs.WORKERS) as ex: res = list(ex.map(lambda t: check(t["sentence"], t["query"], t["left_out"]), T))
    for i, (t, c) in enumerate(zip(T, res), 1):
        got = sorted(k for k, v in (c or {"unreadable": 1}).items() if v); good = bool(got) == bool(t["expected"]) and set(t["expected"]) <= set(got); ok += good
        if not good: print(f"check {i}: expected {t['expected']}, got", c)
    print(f"checker: {ok} of {len(T)} as expected")
    W = json.loads((H / "test_write.json").read_text())
    with ThreadPoolExecutor(cs.WORKERS) as ex: rows = list(ex.map(one, W))
    for s, r in zip(W, rows): print(f"\n{s}\n  -> {r['query']}\n  left out: {r['left_out']}\n  tries {len(r['tries'])}, passed {r['passed']}" + "".join(f"\n  problem: {p}" for t in r["tries"] for p in t["problems"]))
    print(f"\n{sum(r['passed'] for r in rows)} of {len(rows)} passed | ${cs.spent:.2f}")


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
    t = O / "keywords.tmp"; t.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)); t.replace(O / "keywords.jsonl")
    print(f"{len(rows)} of {len(Q)} written, {sum(r['passed'] for r in rows)} passed, first try {sum(len(r['tries']) == 1 for r in rows)}, ${cs.spent:.2f}", stop or "")


if __name__ == "__main__": test() if sys.argv[1] == "test" else run()
