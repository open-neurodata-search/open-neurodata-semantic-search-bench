"""Run a search engine on a question set and write the run file score.py reads.

    python3 evaluation/run_engine.py --engine bm25-lite --set openneuro-ephys-2026-12 \\
        --cards CARDS_DIR --out results/bm25-lite-1 [--score]

    --engine NAME          a built-in adapter (see `--list`), FILE.py:Class or package.module:Class
    --opt key=value        a setting of the adapter, repeatable; the value is read as YAML
    --config FILE.yaml     the same settings from a file (--opt wins)
    --set ID [--sets DIR]  the question set (default folder: data/sets)
    --cards DIR            one text file per dataset, <id>.md: what a local engine indexes.
                           Only datasets of the set's catalogue are indexed
    --k 100                results asked for per question
    --query-field question the question field sent to the engine
    --pool-depth 20        list the first N results per question that have no judged label yet
    --allow-remote         let an adapter send the questions to another machine
    --score                score the run afterwards (score.py score --out the same folder)

It writes into --out:

    <set>.jsonl            the run file: {"set", "question", "ranking": ["archive:id", ...]} per question
    <set>.manifest.json    engine name, version and settings, k, the set's digest, the cards' digest
    <set>.cache.jsonl      every answered question as it arrives. A run that stops is taken up from
                           here; a question is asked again only if its text, k or the engine changed
    <set>.unjudged.tsv     question, dataset and rank of results in the first --pool-depth without a
                           judged label: what the judges need to read before this engine's score is fair

An adapter is one class with a `search(query, k)` method; see engines/__init__.py.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Dict, List

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engines  # noqa: E402
import score    # noqa: E402


def cache_key(engine_id: str, text: str, k: int) -> str:
    return hashlib.sha256(json.dumps([engine_id, text, k]).encode()).hexdigest()[:24]


def read_cache(path: Path) -> Dict[str, dict]:
    rows = {}
    if path.exists():
        for line in path.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                rows[r["question"]] = r
    return rows


def with_archive(ids: List[str], archive: str) -> List[str]:
    return [str(d) if ":" in str(d) else f"{archive}:{d}" for d in ids]


def unjudged(qs: score.QuestionSet, run: Dict[str, List[str]], depth: int) -> List[tuple]:
    """(question, dataset, rank) of catalogue datasets in the first `depth` results that no judge has decided."""
    rows = []
    for qid, ranking in run.items():
        q = qs.questions[qid]
        for rank, d in enumerate(list(dict.fromkeys(ranking))[:depth], start=1):
            label = q.labels.get(d)
            if d in qs.catalogue and (label in ("unread", "unsure") or (label is None and qs.unlisted == "unjudged")):
                rows.append((qid, d, rank))
    return rows


def run(engine_spec: str, options: dict, qs: score.QuestionSet, set_folder: Path, out: Path, k: int = 100,
        cards: Path = None, query_field: str = "question", pool_depth: int = 20, allow_remote: bool = False,
        log=print) -> Path:
    cls = engines.load(engine_spec)
    if cls.remote and not allow_remote:
        raise SystemExit(f"{engine_spec} sends the question text to another machine, which may log it. "
                         "For questions that are not public yet this publishes them. Pass --allow-remote to go on.")
    archive = qs.meta.get("archive", "")
    eng = cls(**options)
    manifest = {"set": qs.id, "set_sha256": score.set_digest(set_folder), "k": k, "query_field": query_field}
    if cls.needs_corpus:
        if not cards:
            raise SystemExit(f"{engine_spec} indexes the cards: pass --cards DIR")
        corpus = engines.Corpus.from_cards(cards, archive, qs.catalogue)
        missing = len(qs.catalogue) - len(corpus.docs)
        log(f"{len(corpus.docs)} cards of {len(qs.catalogue)} catalogue datasets" + (f" ({missing} without a card)" if missing else ""))
        h = hashlib.sha256()
        for d in sorted(corpus.docs):
            h.update(d.encode() + b"\0" + hashlib.sha256(corpus.docs[d].encode()).digest())
        manifest.update({"cards": len(corpus.docs), "cards_sha256": h.hexdigest(), "catalogue_without_card": missing})
        eng.prepare(corpus)
    described = eng.describe()
    manifest = {"engine": described, **manifest}
    engine_id = json.dumps([described, manifest.get("cards_sha256")], sort_keys=True, default=str)

    out.mkdir(parents=True, exist_ok=True)
    cache_path = out / f"{qs.id}.cache.jsonl"
    cache = read_cache(cache_path)
    questions = {qid: str(q.meta.get(query_field) or "") for qid, q in qs.questions.items()}
    empty = [qid for qid, text in questions.items() if not text.strip()]
    if empty:
        raise SystemExit(f"{len(empty)} questions have no `{query_field}`: {empty[:5]}")
    keys = {qid: cache_key(engine_id, text, k) for qid, text in questions.items()}
    todo = {qid: text for qid, text in questions.items() if cache.get(qid, {}).get("key") != keys[qid]}
    log(f"{len(questions)} questions, {len(questions) - len(todo)} from the cache, {len(todo)} to ask")
    started = time.time()
    if todo:
        with cache_path.open("a") as fh:
            def keep(qid, ranking):
                cache[qid] = {"question": qid, "key": keys[qid], "ranking": with_archive(ranking, archive)[:k]}
                fh.write(json.dumps(cache[qid]) + "\n")
                fh.flush()
            if type(eng).search_many is engines.Engine.search_many:      # one question at a time: keep each as it arrives
                for n, (qid, text) in enumerate(todo.items(), start=1):
                    keep(qid, eng.search(text, k))
                    if n % 25 == 0:
                        log(f"  {n} of {len(todo)}")
            else:
                for qid, ranking in eng.search_many(todo, k).items():
                    keep(qid, ranking)
    eng.close()

    rankings = {qid: cache[qid]["ranking"] for qid in questions}
    run_path = out / f"{qs.id}.jsonl"
    run_path.write_text("".join(json.dumps({"set": qs.id, "question": qid, "ranking": r}) + "\n"
                                for qid, r in rankings.items()))
    pending = unjudged(qs, rankings, pool_depth)
    (out / f"{qs.id}.unjudged.tsv").write_text("question\tdataset\trank\n" + "".join(f"{q}\t{d}\t{r}\n" for q, d, r in pending))
    manifest.update({"questions": len(questions), "asked_now": len(todo), "seconds": round(time.time() - started, 1),
                     "run_sha256": score.sha256(run_path.read_bytes()), "pool_depth": pool_depth,
                     "unjudged_in_pool_depth": len(pending),
                     "shortest_ranking": min((len(r) for r in rankings.values()), default=0)})
    (out / f"{qs.id}.manifest.json").write_text(json.dumps(manifest, indent=1, default=str))
    log(f"wrote {run_path}; {len(pending)} results in the first {pool_depth} have no judged label"
        + (f" (listed in {qs.id}.unjudged.tsv)" if pending else ""))
    return run_path


def option_value(text: str):
    """A number, true/false, or a list/mapping written in brackets; anything else is the text as typed."""
    try:
        value = yaml.safe_load(text)
    except yaml.YAMLError:
        return text
    return value if isinstance(value, (bool, int, float)) or text[:1] in ("[", "{") else text


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--engine")
    p.add_argument("--opt", action="append", default=[], metavar="key=value")
    p.add_argument("--config", type=Path)
    p.add_argument("--set")
    p.add_argument("--sets", type=Path, default=score.SETS)
    p.add_argument("--cards", type=Path)
    p.add_argument("--out", type=Path)
    p.add_argument("--k", type=int, default=100)
    p.add_argument("--query-field", default="question")
    p.add_argument("--pool-depth", type=int, default=20)
    p.add_argument("--allow-remote", action="store_true")
    p.add_argument("--score", action="store_true")
    p.add_argument("--list", action="store_true", help="list the built-in adapters")
    a = p.parse_args(argv)
    if a.list:
        for name, module in engines.BUILTIN.items():
            doc = (Path(engines.__file__).parent / f"{module}.py").read_text().split('"""')[1].strip().splitlines()[0]
            print(f"{name:14} {doc}")
        return 0
    if not (a.engine and a.set and a.out):
        p.error("--engine, --set and --out are needed")
    options = yaml.safe_load(a.config.read_text()) or {} if a.config else {}
    for item in a.opt:
        key, _, value = item.partition("=")
        options[key] = option_value(value)
    folder = a.sets / a.set
    if not (folder / "set.yaml").exists():
        p.error(f"no set {a.set} in {a.sets}")
    qs = score.load_set(folder)
    run_path = run(a.engine, options, qs, folder, a.out, a.k, a.cards, a.query_field, a.pool_depth, a.allow_remote)
    if a.score:
        return score.main(["score", str(run_path), "--sets", str(a.sets), "--out", str(a.out)])
    return 0


if __name__ == "__main__":
    sys.exit(main())
