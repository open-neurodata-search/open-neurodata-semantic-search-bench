"""Step 11: what the engine jobs need around run_engine.py.

    runs.py ask    SET_DIR WORK             BIDS-Eye: write WORK/questions.yaml, the sentences without an answer yet
    runs.py take   SET_DIR WORK             BIDS-Eye: keep the answers in WORK/run.json; exit 3 if some failed
    runs.py gather OUT NAME=RUN_DIR...      the run files as OUT/<name>.jsonl, the rest under OUT/details/
    runs.py hashes RUNS_DIR                 sha256 of each run file (public)

BIDS-Eye gets neutral ids (q001, ...), because the ids of the set name the papers. A sentence is sent again only if
its send failed. Everything it answered, with the time, is kept in WORK/answers.jsonl.
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
import score  # noqa: E402


def neutral(set_dir):
    return {f"q{n:03}": q for n, q in enumerate(score.load_set(Path(set_dir)).questions.values(), 1)}


def answered(work):
    f = Path(work) / "answers.jsonl"
    return {r["id"]: r for r in map(json.loads, f.read_text().splitlines())} if f.exists() else {}


def ask(set_dir, work):
    have, qs = answered(work), neutral(set_dir)
    todo = [{"id": i, "question": q.meta["question"]} for i, q in qs.items() if i not in have]
    (Path(work) / "questions.yaml").write_text(yaml.safe_dump({"queries": todo}, allow_unicode=True, sort_keys=False))
    print(f"{len(qs)} questions, {len(have)} answered, {len(todo)} to send")


def take(set_dir, work):
    work, qs = Path(work), neutral(set_dir)
    have = answered(work)
    run = json.loads((work / "run.json").read_text())
    with (work / "answers.jsonl").open("a") as f:
        for r in run["results"]:
            if r["id"] in qs and r["id"] not in have and not r.get("error") and isinstance(r.get("returned"), list):
                have[r["id"]] = r
                f.write(json.dumps({**r, "meta": run["meta"]}, ensure_ascii=False) + "\n")
    with (work / "ranking.jsonl").open("w") as f:
        f.writelines(json.dumps({"question": qs[i].id, "ranking": have[i]["returned"]}) + "\n" for i in qs if i in have)
    print(f"{len(have)} of {len(qs)} questions answered; {sum(not r['returned'] for r in have.values())} with an empty list")
    if len(have) < len(qs):
        sys.exit(3)


def gather(out, *named):
    out = Path(out)
    (out / "details").mkdir(parents=True)
    for x in named:
        name, folder = x.split("=", 1)
        runs = [f for f in Path(folder).glob("*.jsonl") if not f.name.endswith(".cache.jsonl")]
        if len(runs) != 1:
            sys.exit(f"{name}: {len(runs)} run files")
        shutil.copy(runs[0], out / f"{name}.jsonl")
        shutil.copy(runs[0].with_suffix(".manifest.json"), out / f"{name}.manifest.json")
        shutil.copytree(folder, out / "details" / name)
    print(f"{len(named)} runs")


def hashes(runs):
    for f in sorted(Path(runs).glob("*.jsonl")):
        print(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}")


if __name__ == "__main__":
    commands = {"ask": ask, "take": take, "gather": gather, "hashes": hashes}
    if len(sys.argv) < 3 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]](*sys.argv[2:])
