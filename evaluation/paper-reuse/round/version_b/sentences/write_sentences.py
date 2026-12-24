"""Step 3 of PLAN.md: writes each question from its conditions alone, and a second model checks it.

    python3 sentences/write_sentences.py test --cap USD    made-up conditions (test_write.json) and planted mistakes (test_check.json)
    python3 sentences/write_sentences.py run --cap USD     the 188 questions, from the conditions marked as used in conditions/runs/selected.jsonl;
                                                           start again to resume. Results: runs/sentences.jsonl, counts: runs/progress.txt

The writer (Opus) sees only the numbered conditions, needs and wishes apart: no paper, purpose, dataset or old sentence.
The checker (Sonnet) sees the conditions and the sentence. Code checks the form. A sentence that fails goes back with the
problems, up to RETRIES times; then code builds a plain one from the conditions and marks it. No question is dropped.
Resumable: every answer is saved with its prompt (runs/calls), the cap counts all starts (runs/ledger.jsonl).
"""
import collections, json, re, sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / "conditions")); sys.dont_write_bytecode = True
import check_support as cs
O = H / "runs"; O.mkdir(exist_ok=True); cs.C, cs.LEDGER, cs.WORKERS = O / "calls", O / "ledger.jsonl", 1
cs.spent = sum(json.loads(l)["usd"] for l in open(cs.LEDGER)) if cs.LEDGER.exists() else 0.0
WRITER, CHECKER, RETRIES, MAX_WORDS = "claude-opus-5-6", "claude-sonnet-5-5", 3, 110

WRITE = """A neuroscientist is looking for an existing dataset and types what they need into a search box. You write that request from a list of conditions the dataset has to meet.

Form:
- One sentence that starts with "I need" and states every need.
- If there are wishes, a second sentence that starts with "Ideally" and states every wish. No wishes, no second sentence.
- Plain, natural wording, the way a researcher would type it, not a list of the conditions one after another. Merge conditions that belong together or overlap. Be as short as you can without losing a condition.

Content:
- Every condition must be recognisable, with the same strictness: "each participant" stays each participant, "at least 20" stays at least 20, "A or B" stays A or B.
- Add nothing: no further property, no example, no number, no typical feature of such data.
- Do not say what the data are for or what will be analysed. If a condition explains its own purpose ("so that ...", "as a measure of ..."), keep the property and leave out the explanation.
- Leave out words that only refer to the dataset itself, such as "the dataset includes".

NEEDS:
{needs}

WISHES:
{wishes}

Output only the request."""

CHECK = """A request for a dataset was written from numbered conditions. Needs must be stated as needed, wishes as wished for ("ideally"). You check whether the request says the same as the conditions, no less and no more.

For each condition, first write in a few words what the request says about it, then answer:
- same: whoever follows the request would look for this property, with the same strictness. Other wording and merging with another condition are fine. A property that other words of the request imply counts as stated. If a condition explains its own purpose ("so that ...", "as a measure of ..."), the request should leave the explanation out; that is same.
- changed: it is there, but stricter, looser or about something else.
- missing: a reader would not know it.
Whether the request states it as a need or as a wish is a separate answer, stated_as. It does not make a condition changed.

Then list what the request adds: properties a dataset would have to have that no condition asks for, and any statement of what the data are for. Judge by meaning. Ordinary words that hold for any dataset meeting the conditions are not additions.

CONDITIONS:
{conditions}

REQUEST:
{sentence}

Output only this JSON: {{"conditions": [{{"condition": 1, "why": "a few words", "answer": "same|changed|missing", "stated_as": "need|wish|null"}}, ...], "added": ["..."]}}"""

RETRY = "\n\nAn earlier version was:\n{sentence}\n\nIt has these problems:\n{problems}\nWrite the request again without them."


def form(s, conds):
    """Problems code can see."""
    bad = []; wish = any(c["level"] != "core" for c in conds)
    if not s.startswith("I need"): bad.append('does not start with "I need"')
    if ("Ideally" in s) != wish: bad.append('the sentence starting with "Ideally" is missing' if wish else 'has an "Ideally" sentence although there are no wishes')
    if "\n" in s or re.search(r"\[|\]|\bds\d{6}\b|https?:", s): bad.append("has a line break, a placeholder, an accession number or a link")
    if len(s.split()) > MAX_WORDS: bad.append(f"longer than {MAX_WORDS} words")
    return bad


def check(s, conds):
    """Problems the second model sees. None: no readable answer."""
    p = CHECK.format(sentence=s, conditions="\n".join(f"{i}. ({'need' if c['level'] == 'core' else 'wish'}) {c['text']}" for i, c in enumerate(conds, 1)))
    for extra in ("", "\n\nAnswer with the JSON only, one entry per condition."):
        a = cs.claude(p + extra, CHECKER)
        try:
            d = json.loads(a[a.index("{"):a.rindex("}") + 1]); rows = {r["condition"]: r for r in d["conditions"]}
            if set(rows) == set(range(1, len(conds) + 1)) and all(r["answer"] in ("same", "changed", "missing") for r in rows.values()) and isinstance(d["added"], list): break
        except (ValueError, KeyError, TypeError): pass
    else: return None
    bad = []
    for i, c in enumerate(conds, 1):
        want = "need" if c["level"] == "core" else "wish"
        if rows[i]["answer"] != "same": bad.append(f"{rows[i]['answer']}: \"{c['text']}\" ({rows[i].get('why')})")
        elif rows[i].get("stated_as") != want: bad.append(f"stated as a {rows[i].get('stated_as')}, but it is a {want}: \"{c['text']}\"")
    return bad + [f"added: {x}" for x in d["added"]]


def plain(conds):
    part = lambda core: "; ".join(c["text"].rstrip(". ") for c in conds if (c["level"] == "core") == core)
    return f"I need a dataset that meets these conditions: {part(True)}." + (f" Ideally also: {part(False)}." if part(False) else "")


def write(conds):
    listed = lambda core: "\n".join(f"- {c['text']}" for c in conds if (c["level"] == "core") == core) or "(none)"
    p = WRITE.format(needs=listed(True), wishes=listed(False)); extra, tries = "", []
    for _ in range(1 + RETRIES):
        s = cs.claude(p + extra, WRITER).strip().strip('"'); bad = form(s, conds); bad = bad or check(s, conds)
        tries.append({"sentence": s, "problems": bad if bad is not None else ["the checker gave no readable answer"]})
        if bad == []: return {"sentence": s, "by": "model", "tries": tries}
        extra = RETRY.format(sentence=s, problems="\n".join(f"- {b}" for b in tries[-1]["problems"]))
    return {"sentence": plain(conds), "by": "code", "tries": tries}


def run():
    text = {d["id"]: d["conditions"] for d in map(json.loads, open(H.parent / "questions_pool/pool_257.jsonl"))}; Q = collections.defaultdict(list)
    for r in map(json.loads, open(H.parent / "conditions/runs/selected.jsonl")):
        if r["used"]: Q[r["question"]].append({"item": r["item"], "level": r["level"], "text": text[r["question"]][r["item"] - 1]["text"]})
    out, stop = [], None
    with ThreadPoolExecutor(4) as ex:
        jobs = {ex.submit(write, c): q for q, c in Q.items()}
        for f in as_completed(jobs):
            q = jobs[f]
            try: out.append({"question": q, "conditions": Q[q], **f.result()})
            except cs.Stop as e: stop = str(e); continue
            except RuntimeError as e: cs.log("left out, start again to retry:", e); continue
            t = O / "sentences.tmp"; t.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in sorted(out, key=lambda r: r["question"]))); t.replace(O / "sentences.jsonl")
            n = collections.Counter(len(r["tries"]) if r["by"] == "model" else "by code" for r in out); w = sorted(len(r["sentence"].split()) for r in out)
            (O / "progress.txt").write_text(f"{len(out)} of {len(Q)} questions, ${cs.spent:.2f} spent with the tests\ntries: {dict(n)}\nwords: median {w[len(w) // 2]}, longest {w[-1]}\n")
    print((O / "progress.txt").read_text(), "finished" if len(out) == len(Q) else f"not finished, stopped: {stop}")


if __name__ == "__main__":
    if sys.argv[1] == "run": run(); sys.exit()
    if sys.argv[1] != "test": sys.exit(__doc__)
    W, K = json.load(open(H / "test_write.json")), json.load(open(H / "test_check.json")); start = cs.spent
    with ThreadPoolExecutor(4) as ex:
        w = [ex.submit(write, t["conditions"]) for t in W]; k = [ex.submit(check, t["sentence"], next(x for x in W if x["name"] == t["of"])["conditions"]) for t in K]
        w, k = [f.result() for f in w], [f.result() for f in k]
    json.dump({"write": w, "check": k}, open(O / "test.json", "w"), indent=1, ensure_ascii=False)
    for t, r in zip(W, w):
        print(f"\n## {t['name']}: {len(t['conditions'])} conditions, by {r['by']}, {len(r['tries'])} tries, {len(r['sentence'].split())} words\n{r['sentence']}")
        for x in r["tries"][:-1 if r["by"] == "model" else None]: print("   rejected:", x["sentence"], "|", x["problems"])
    print(); right = 0
    for t, b in zip(K, k):
        ok = b is not None and (bool(b) == bool(t["wrong"])) and (not t["wrong"] or any(t["wrong"] in x for x in b)); right += ok
        print("right" if ok else "WRONG", "|", t["what"], "|", b)
    print(f"checker: {right} of {len(K)} right; ${cs.spent - start:.2f} now, ${cs.spent:.2f} in all")
