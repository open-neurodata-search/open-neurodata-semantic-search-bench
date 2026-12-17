"""Phrasing-variant dry run on the five stage-2 questions (rulestest3 v3 finals). Sonnet, effort low.

Feeds two decisions: (1) whether the headline score becomes the mean over a fixed set of variants instead of
the one sentence; (2) whether the blind round trip is good enough to certify equivalence, or needs a
human-rated sample (sheet.md).

1. generate: one call per question sees only the core conditions (not the paper, not the sentence) and writes
   one variant per cell of CELLS. Logic fixed: every core condition, joined by "and", no "or", no negation.
2. typos by code: two character-level typos (seeded) in cells k1 and s1.
3. round trip, blind: per variant, one call lists the requirements the text states, without seeing conditions.
4. compare: one call matches that list to the numbered core conditions: each condition present or missing,
   each listed item matched or extra. Code: a variant is equivalent iff nothing missing and nothing extra.
5. spread by code: token Jaccard to the canonical sentence and mean pairwise Jaccard within a question.
   No embedding model: the cached ones are used by an engine to be scored.
The original v3 sentence goes through 3 and 4 too (cell "v3").
Usage: python3 run.py
"""
import json, os, random, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import yaml

def _empty_cwd(base, _made={}):
    """A fresh empty folder inside the runs folder for the CLI to start in; removed when the script ends."""
    if base not in _made:
        import atexit, shutil, tempfile
        _made[base] = tempfile.mkdtemp(prefix=".cwd_", dir=base)
        atexit.register(shutil.rmtree, _made[base], True)
    return _made[base]

H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
OUT = f"{H}/out"; os.makedirs(OUT, exist_ok=True)
PIDS = [l.split("\t")[0] for l in open(f"{R}/judge2/draw_questions.tsv") if l.startswith("PMC")]
Q = {p: yaml.safe_load(open(f"{R}/rulestest3/{p}/final.yaml"))["questions"][0] for p in PIDS}
CORE = {p: [c["text"] for c in Q[p]["conditions"] if c["level"] == "core"] for p in PIDS}
CELLS = {
    "k1": "keyword string, technical terms, as short as possible",
    "k2": "keyword string, plain words a non-specialist would use instead of technical terms",
    "k3": "keyword string, technical terms, requirements in the reverse of the listed order",
    "s1": "one full sentence starting \"I need\", technical terms, each requirement spelled out",
    "s2": "one full sentence starting \"I need\", plain words instead of technical terms, each requirement spelled out",
    "q1": "a question, as typed into a search box, technical terms, short",
    "q2": "a question, plain words instead of technical terms, each requirement spelled out",
    "i1": "one full sentence that states what the data is for (an analysis a researcher wants to run) so that the requirements follow from it, instead of listing every one",
}
GEN = """A researcher searches a catalogue of open neuroscience datasets. Their need is exactly these requirements, all of which a dataset must meet:

{conds}

Write the search they might type, once for each style below. Every version must ask for all of the requirements and nothing else: no extra requirement, no alternatives ("or"), no exclusions ("not", "without", "no"), and no requirement made looser or stricter. Only the wording, word order and register change.

Styles:
{cells}

Output: only this JSON, nothing before or after it: {{"variants": {{"<style id>": "<text>"}}}}"""
EXTRACT = """Below is a search someone typed into a catalogue of open neuroscience datasets. List every separate requirement a dataset must meet to match this search, one short phrase each, in your own words. List only what the search asks for, nothing you would add.

SEARCH: {text}

Output: only this JSON, nothing before or after it: {{"requirements": ["...", "..."]}}"""
COMPARE = """Two lists describe what a dataset must have. List A is the reference. List B was written by someone who only saw a search text.

A:
{a}

B:
{b}

For each item of A: is it in B, with the same meaning and neither looser nor stricter? For each item of B: which item of A does it match, or is it extra (a requirement A does not have)?

Output: only this JSON, nothing before or after it:
{{"a": [{{"item": 1, "in_b": "yes" | "no" | "looser" | "stricter", "why": "few words"}}], "b": [{{"item": 1, "matches_a": <number or 0 for extra>, "why": "few words"}}]}}"""


def claude(prompt, path, model="sonnet", effort="low"):
    if os.path.exists(path):
        return json.load(open(path)).get("result", "")
    cmd = ["claude", "-p", "--model", model, "--effort", effort, "--tools", "", "--no-session-persistence",
           "--strict-mcp-config", "--output-format", "json"]
    env = dict(os.environ, DISABLE_PROMPT_CACHING="1"); env.pop("FORCE_PROMPT_CACHING_5M", None)
    for _ in range(3):
        r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=_empty_cwd(R), env=env, timeout=900)
        try:
            rec = json.loads(r.stdout)
        except Exception:
            continue
        if rec.get("result") and not rec.get("is_error"):
            json.dump(rec, open(path, "w"), ensure_ascii=False); return rec["result"]
    return ""


def parse(s):
    m = re.search(r"\{.*\}", s or "", re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except Exception:
        return None


def typo(text, seed):
    rnd = random.Random(seed); w = text.split()
    idx = [i for i, x in enumerate(w) if len(x) > 4 and x.isalpha()]
    for i in rnd.sample(idx, min(2, len(idx))):
        x = list(w[i]); j = rnd.randrange(1, len(x) - 1)
        op = rnd.choice(["swap", "drop", "double"])
        if op == "swap": x[j], x[j + 1 if j + 1 < len(x) else j - 1] = x[j + 1 if j + 1 < len(x) else j - 1], x[j]
        elif op == "drop": del x[j]
        else: x.insert(j, x[j])
        w[i] = "".join(x)
    return " ".join(w)


num = lambda xs: "\n".join(f"{i}. {x}" for i, x in enumerate(xs, 1))
V = {}
for p in PIDS:
    r = parse(claude(GEN.format(conds=num(CORE[p]), cells="\n".join(f"- {k}: {v}" for k, v in CELLS.items())), f"{OUT}/gen_{p}.json")) or {}
    v = {k: t for k, t in (r.get("variants") or {}).items() if k in CELLS}
    v["v3"] = Q[p]["sentence"]
    for k in ("k1", "s1"):
        if k in v:
            v[k + "t"] = typo(v[k], f"{p}-{k}")
    V[p] = v


def trip(a):
    p, k = a
    ex = parse(claude(EXTRACT.format(text=V[p][k]), f"{OUT}/extract_{p}_{k}.json")) or {}
    reqs = ex.get("requirements") or []
    cmp = parse(claude(COMPARE.format(a=num(CORE[p]), b=num(reqs)), f"{OUT}/compare_{p}_{k}.json")) or {}
    return p, k, reqs, cmp


res = {}
with ThreadPoolExecutor(6) as ex:
    for p, k, reqs, cmp in ex.map(trip, [(p, k) for p in PIDS for k in V[p]]):
        missing = [x["item"] for x in cmp.get("a", []) if x.get("in_b") != "yes"]
        extra = [x["item"] for x in cmp.get("b", []) if not x.get("matches_a")]
        res.setdefault(p, {})[k] = {"text": V[p][k], "extracted": reqs, "compare": cmp, "not_kept": missing,
                                    "extra": extra, "equivalent": bool(cmp) and not missing and not extra}
json.dump({"core": CORE, "cells": CELLS, "results": res}, open(f"{H}/result.json", "w"), indent=1, ensure_ascii=False)
print("done")
