"""Digests 1b and 2b (protocol 2026-12b, steps 5 and 6): the questions with every engine's input, later with all labels, and the hashes that fix them.

    make_set.py info SRC OUT.json                          marks and groups per question, for the analysis. SRC: the builder's folder (closed until the reveal)
    make_set.py one SRC INFO.json CATALOGUE.tsv OUT        questions, inputs and info; no labels
    make_set.py demo CATALOGUE.tsv OUT                     a set from the 20 unrelated searches of openneuro_search/test_searches.json, to try the engines
    make_set.py two ONE CATALOGUE.tsv OUT --labels LABELS.jsonl --runs RUNS_DIR [--variants NAME=LABELS.jsonl ...]

A question has these fields for run_engine.py --query-field: `question` (the sentence), `keywords`, and as JSON for OpenNeuro's search `request_all`,
`request_reliable` and `request_plain` (the keywords without filters).
two: LABELS holds {"question", "dataset", "label"}. It stops if a dataset in the top 10 of a main run (analyse.MAIN) or a live service (analyse.LIVE), counted without the datasets of late.txt, has no label. A variant holds only the pairs
whose label differs; label null means the pair counts as not judged. OUT is sealed, OUT.txt (hashes and counts) is public. Prints counts only.
"""
import argparse, collections, json, os, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent)]
import digest, label, question_groups, score, yaml
ID = "openneuro-paper-reuse-2026-12b"; digest.SET = ID
rd = lambda p: [json.loads(l) for l in open(p) if l.strip()]


def info(src, out):
    src = Path(src); C = src / "conditions/runs"; v6 = {r["question"]: r["parts"] for r in rd(C / "conditions_v6.jsonl")}; ids = set(v6)
    Q = {q["id"]: q for q in rd(src / "questions_pool/pool_257.jsonl") if q["id"] in ids}; final = [r for r in rd(C / "final.jsonl") if r["question"] in ids]
    needs = collections.Counter(r["question"] for r in rd(C / "selected.jsonl") if r["level"] == "core" and r["question"] in ids)
    marks = {"lost_core": {r["question"] for r in final if r["level"] == "core" and r["decision"].startswith("remove")},
             "too_strict": {r["question"] for r in final if r["too_strict_both"]}, "disputed_after_vote": {r["question"] for r in final if r["decision"] == "disputed"},
             "over_4_needs": {q for q, n in needs.items() if n > 4}, "disputed_condition": {q for q, ps in v6.items() if any(p.get("disputed") and p["used"] for p in ps)},
             "maybe_several_datasets": {r["question"] for r in rd(C / "combined.jsonl") if r["question"] in ids and r["result"] != "alone"}}
    sent = {r["question"]: r["sentence"] for r in rd(src / "sentences/runs/sentences_v6.jsonl")}
    w = {q: set(question_groups.re.findall(r"[a-z0-9]+", s.lower())) - question_groups.FILLER for q, s in sent.items()}
    linked = question_groups.groups(sent, lambda a, b: Q[a]["paper"] == Q[b]["paper"] or bool(set(Q[a]["used"]) & set(Q[b]["used"])))
    similar = question_groups.groups(sent, lambda a, b: len(w[a] & w[b]) >= .7 * len(w[a] | w[b]))
    json.dump({q: {"paper": Q[q]["paper"], "linked": linked[q], "similar": similar[q], "marks": sorted(m for m, s in marks.items() if q in s)} for q in sorted(ids)}, open(out, "w"), indent=1)
    print(f"{len(ids)} questions, {len(set(linked.values()))} linked groups;", ", ".join(f"{m} {len(s)}" for m, s in marks.items()))


def write(questions, cat, out, labels):
    """The set in score.py's layout. A used dataset counts as relevant, as in the first protocol."""
    root = Path(out) / "sets" / ID; dump = lambda m: label.CANARY + yaml.safe_dump(m, sort_keys=False, allow_unicode=True, width=110)
    for q in questions:
        d = root / "questions" / q["id"]; d.mkdir(parents=True); (d / "question.yaml").write_text(dump(q))
        rows = {x: ("relevant", "used_by_source_paper") for x in q["used"]} if labels is not None else {}
        for (i, x), l in (labels or {}).items():
            if i == q["id"] and x not in rows: rows[x] = (l, "judges")
        (d / "answers.tsv").write_text(label.CANARY + "dataset\tlabel\tin_catalogue\tdecided_by\treason\n" + "".join(f"openneuro:{x}\t{l}\t{'yes' if x in cat else 'no'}\t{by}\t\n" for x, (l, by) in sorted(rows.items())))
    (root / "catalogue.txt").write_text(label.CANARY + "".join(f"openneuro:{d}\n" for d in sorted(cat)))
    (root / "set.yaml").write_text(dump({"id": ID, "archive": "openneuro", "questions": len(questions), "catalogue_size": len(cat), "use": "test", "unlisted": "unjudged", "unlisted_rule": "Labels come from pooling; a dataset without a row was not judged."}))


def one(src, info_file, catalogue, out):
    src = Path(src); digest.fresh(out); marks = json.loads(Path(info_file).read_text()); cat = label.catalogue(catalogue)
    sent = {r["question"]: r["sentence"] for r in rd(src / "sentences/runs/sentences_v6.jsonl")}; key = {r["question"]: r["query"] for r in rd(src / "keywords/runs/keywords.jsonl")}
    req = {(r["question"], r["version"]): r["request"] for r in rd(src / "keywords/runs/filters.jsonl")}; pool = {q["id"]: q for q in rd(src / "questions_pool/pool_257.jsonl")}
    parts = {r["question"]: [{"text": p["text"], "level": p["result"]} for p in r["parts"] if p["used"]] for r in rd(src / "conditions/runs/conditions_v6.jsonl")}
    ids = sorted(parts)
    if not set(ids) == set(sent) == set(key) == set(marks) or set(req) != {(q, v) for q in ids for v in ("all", "reliable")}: sys.exit("the files hold different questions")
    J = lambda x: json.dumps(x, ensure_ascii=False); ephys = label.electrophysiology(catalogue)
    Q = [{"id": q, "archive": "openneuro", "origin": "other", "origin_note": "A data need of a published paper, written by a model from the need's conditions.", "kind": "paper_need", "paper": pool[q]["paper"],
          "question": sent[q], "keywords": key[q], "request_all": J(req[q, "all"]), "request_reliable": J(req[q, "reliable"]), "request_plain": J({"keywords": [key[q]]}),
          "relevant_if": "Every condition holds; partially relevant if only wishes are missing.", "conditions": parts[q], "used": pool[q]["used"],
          "track": ["openneuro"] + (["ephys"] if ephys & set(pool[q]["used"]) else []), "scored": True} for q in ids]
    write(Q, cat, out, None); shutil.copy(info_file, f"{out}/info.json"); digest.finish(out, [f"digest 1b: {len(Q)} questions, each with a sentence, a keyword query and two requests to OpenNeuro"])


def demo(catalogue, out):
    digest.fresh(out); T = json.loads((HERE / "openneuro_search/test_searches.json").read_text()); J = json.dumps
    Q = [{"id": f"demo_{n:02}", "archive": "openneuro", "origin": "other", "origin_note": "Made up to try the engines.", "question": f"I need a dataset about {t['keywords'][0]}.", "keywords": t["keywords"][0],
          "request_all": J(t), "request_reliable": J({k: v for k, v in t.items() if k in ("keywords", "modality", "subjectCountRange")}), "request_plain": J({"keywords": t["keywords"]}), "relevant_if": "made up", "used": []} for n, t in enumerate(T, 1)]
    write(Q, label.catalogue(catalogue), out, None); print(f"{len(Q)} made-up questions")


def two(first, catalogue, out, labels, runs, variants):
    import analyse
    digest.fresh(out); shutil.copy(f"{first}/info.json", out); cat, gone = label.catalogue(catalogue), label.withdrawn()
    Q = [yaml.safe_load(f.read_text()) for f in sorted(Path(first, "sets", ID, "questions").glob("*/question.yaml"))]; ids = {q["id"] for q in Q}; used = {(q["id"], d) for q in Q for d in q["used"]}
    rows = {(r["question"], r["dataset"]): r["label"] for r in rd(labels) if r["dataset"] not in gone}
    if any(q not in ids for q, _ in rows) or set(rows.values()) - set(score.JUDGED) - {"unsure"}: sys.exit("a label belongs to no question of digest 1b, or is not one of the four")
    files = sorted(Path(runs).glob("*.jsonl")); main = [f for f in files if f.stem in analyse.MAIN]; live = [f for f in files if f.stem in analyse.LIVE]
    missing, _ = label.unlabelled(main + live, ids, cat, set(rows) | used, 1, 10, {d.split(":")[1] for d in analyse.late()}, scored=True)
    if len(main) != len(analyse.MAIN) or missing: sys.exit(f"{len(main)} of {len(analyse.MAIN)} main runs, {len(missing)} pairs in a top 10 without a label")
    write(Q, cat, out, rows); os.makedirs(f"{out}/variants")
    for v in variants:
        name, path = v.split("=", 1); V = rd(path)
        if any((r["question"], r["dataset"]) not in rows for r in V): sys.exit(f"variant {name}: a pair without a label")
        shutil.copy(path, f"{out}/variants/{name}.jsonl")
    Path(out, "runs.sha256").write_text("".join(f"{score.sha256(f.read_bytes())}  {f.name}\n" for f in files))
    if (diff := digest.changed(first, out)): sys.exit("digest 1b no longer holds: " + ", ".join(diff))
    digest.finish(out, [f"digest 2b: {len(Q)} questions, {len(rows)} labels, {len(files)} runs, {len(variants)} other label sets"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest="cmd", required=True)
    for name, pos in (("info", ("src", "out")), ("demo", ("catalogue", "out")), ("one", ("src", "info", "catalogue", "out")), ("two", ("one", "catalogue", "out"))):
        s = sub.add_parser(name); [s.add_argument(x) for x in pos]
        if name == "two": s.add_argument("--labels", required=True); s.add_argument("--runs", required=True); s.add_argument("--variants", nargs="*", default=[])
    a = ap.parse_args()
    if a.cmd == "info": info(a.src, a.out)
    elif a.cmd == "demo": demo(a.catalogue, a.out)
    elif a.cmd == "one": one(a.src, a.info, a.catalogue, a.out)
    else: two(a.one, a.catalogue, a.out, a.labels, a.runs, a.variants)
