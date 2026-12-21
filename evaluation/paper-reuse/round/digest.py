"""Steps 10 and 12: the question set at two moments, and the hashes that fix it.

    digest.py one   POOL.jsonl CATALOGUE.tsv OUT --count N --known LABELS.jsonl --check CHECK.tsv
    digest.py two   ONE CATALOGUE.tsv OUT --pool LABELS.jsonl... --runs RUNS_DIR --human HUMAN.tsv --seed S [--checks NAME=LABELS.jsonl...]
    digest.py check DIR DIGEST.txt

one: the first N questions of the order, without those the human check dropped, and the known-item labels.
CHECK.tsv holds the human check, one line per decision: question <tab> keep or drop <tab> why. Every question whose
used dataset misses a condition or leaves it open needs a line; the step stops without it.
two: the same questions with the pooled labels added, without those of datasets OpenNeuro no longer serves
(withdrawn.txt). It stops if a dataset in a run's top 10 that is still served has no label, or if a
label of `one` changed, or if the human labels are not for the pairs the seed draws (human.py). Labels of the depth check, the rejection check and the sensitivity check are hashed, but do
not enter the set: they would give some questions a deeper pool than others.
check: hashes the folder again and compares.
Both write OUT (holds the questions: seal it) and OUT.txt (hashes and counts only: public).
"""
import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
import human  # noqa: E402
import label  # noqa: E402
import score  # noqa: E402

SET = "openneuro-paper-reuse-2026-12"


def tsv(path, columns):
    rows = [r for r in csv.reader(open(path), delimiter="\t", quoting=csv.QUOTE_NONE) if r and not r[0].startswith("#")]
    if any(len(r) != columns for r in rows):
        sys.exit(f"{os.path.basename(path)}: every line needs {columns} columns")
    return rows


def listing(folder):
    """One line per set and per other file: sha256, two spaces, name."""
    folder = Path(folder)
    sets = [f"{score.set_digest(d)}  sets/{d.name}" for d in sorted((folder / "sets").iterdir())]
    rest = [f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(folder).as_posix()}"
            for f in sorted(folder.rglob("*")) if f.is_file() and "sets" not in f.relative_to(folder).parts[:1]]
    return sets + rest


def finish(out, counts):
    problems = score.validate(Path(out) / "sets")
    if problems:
        sys.exit(f"{len(problems)} problems in the set files")       # the lines name questions: not for the log
    text = "".join(l + "\n" for l in [f"# {c}" for c in counts] + listing(out))
    Path(f"{str(out).rstrip('/')}.txt").write_text(text)
    print(text, end="")


def write_set(questions, catalogue, out, labels):
    r = subprocess.run([sys.executable, str(HERE / "label.py"), "set", questions, catalogue, f"{out}/sets/{SET}",
                        "--labels", *labels], capture_output=True, text=True)
    if r.returncode:
        sys.exit("writing the set failed")


def fresh(out):
    if os.path.exists(out):
        sys.exit(f"{out} exists already")
    os.makedirs(out)


def cmd_one(a):
    fresh(a.out)
    questions = label.load(a.pool)[:a.count]
    if len(questions) < a.count:
        sys.exit(f"the pool holds only {len(questions)} questions")
    ids = {q["id"] for q in questions}
    known = [r for r in label.load(a.known) if r["question"] in ids]
    decided = {}
    for q, what, why in tsv(a.check, 3):
        if what not in ("keep", "drop") or not why.strip() or q not in ids or q in decided:
            sys.exit("human check: one line per question of the set, with keep or drop and a reason")
        decided[q] = what
    seen = {r["question"] for r in known}
    open_ = {r["question"] for r in known if r["not_met_or_unclear"]} | (ids - seen)
    if open_ - set(decided):
        sys.exit(f"{len(open_ - set(decided))} questions with an open condition in the known-item check, or without one, are not settled")
    kept = [q for q in questions if decided.get(q["id"]) != "drop"]
    have = {q["id"] for q in kept}
    with open(f"{a.out}/questions.jsonl", "w") as f:
        f.writelines(json.dumps(q, ensure_ascii=False) + "\n" for q in kept)
    with open(f"{a.out}/known_labels.jsonl", "w") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in known if r["question"] in have)
    shutil.copy(a.check, f"{a.out}/question_check.tsv")
    write_set(f"{a.out}/questions.jsonl", a.catalogue, a.out, [f"{a.out}/known_labels.jsonl"])
    finish(a.out, [f"digest 1: {len(kept)} questions, {len(questions) - len(kept)} dropped in the human check, "
                   f"{sum(r['question'] in have for r in known)} known-item labels"])


def changed(one, two):
    """What differs between the two moments other than added labels."""
    a, b = (score.load_set(Path(d) / "sets" / SET) for d in (one, two))
    out = []
    if a.catalogue != b.catalogue:
        out.append("catalogue")
    if {i: q.meta for i, q in a.questions.items()} != {i: q.meta for i, q in b.questions.items()}:
        out.append("questions")
    gone = sum((b.questions[i].labels | b.questions[i].outside).get(d) != l
               for i, q in a.questions.items() if i in b.questions for d, l in (q.labels | q.outside).items())
    if gone:
        out.append(f"{gone} labels")
    return out


def cmd_two(a):
    fresh(a.out)
    for f in ("questions.jsonl", "known_labels.jsonl", "question_check.tsv"):
        shutil.copy(f"{a.one}/{f}", a.out)
    ids = {q["id"] for q in label.load(f"{a.out}/questions.jsonl")}
    pooled = label.pooled(a.pool)
    left_out = len(label.labelled(a.pool)) - len(pooled)
    if any(q not in ids for q, _ in pooled):
        sys.exit("a pooled label belongs to no question of digest 1")
    if set(pooled) & set(label.labelled([f"{a.out}/known_labels.jsonl"])):
        sys.exit("a known-item label was made again")
    with open(f"{a.out}/pool_labels.jsonl", "w") as f:
        f.writelines(json.dumps(pooled[k], ensure_ascii=False) + "\n" for k in sorted(pooled))
    files = [f"{a.out}/known_labels.jsonl", f"{a.out}/pool_labels.jsonl"]
    runs = sorted(Path(a.runs).glob("*.jsonl"))
    missing, _ = label.unlabelled(runs, ids, label.catalogue(a.catalogue), label.labelled(files), 1, 10)
    if not runs or missing:
        sys.exit(f"{len(runs)} runs, {len(missing)} pairs in a top 10 without a label: finish the pool first")
    by_hand = tsv(a.human, 3)
    if any(l not in human.LABELS for *_, l in by_hand) or sorted((q, d) for q, d, _ in by_hand) != sorted(human.pairs(pooled, a.seed)):
        sys.exit("human labels: question, dataset and one of the four labels, for each pair the seed draws and no other")
    shutil.copy(a.human, f"{a.out}/human_labels.tsv")
    os.makedirs(f"{a.out}/checks")
    for c in a.checks:
        name, path = c.split("=", 1)
        shutil.copy(path, f"{a.out}/checks/{name}.jsonl")
    (Path(a.out) / "runs.sha256").write_text(
        "".join(f"{hashlib.sha256(r.read_bytes()).hexdigest()}  {r.name}\n" for r in runs))
    write_set(f"{a.out}/questions.jsonl", a.catalogue, a.out, files)
    diff = changed(a.one, a.out)
    if diff:
        sys.exit("digest 1 no longer holds: " + ", ".join(diff))
    finish(a.out, [f"digest 2: {len(ids)} questions, {len(pooled)} pooled labels from {len(runs)} runs, {len(by_hand)} human labels",
                   f"{left_out} labels of datasets that are no longer served left out"])


def cmd_check(a):
    want = [l for l in Path(a.digest).read_text().splitlines() if not l.startswith("#")]
    if listing(a.dir) != want:
        sys.exit(f"{a.digest}: the files are not the ones that were hashed")
    print(f"{a.digest}: matches")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("one")
    for x in ("pool", "catalogue", "out"):
        s.add_argument(x)
    s.add_argument("--count", type=int, required=True); s.add_argument("--known", required=True); s.add_argument("--check", required=True)
    s = sub.add_parser("two")
    for x in ("one", "catalogue", "out"):
        s.add_argument(x)
    s.add_argument("--pool", nargs="+", required=True); s.add_argument("--runs", required=True)
    s.add_argument("--human", required=True); s.add_argument("--seed", required=True); s.add_argument("--checks", nargs="*", default=[])
    s = sub.add_parser("check")
    s.add_argument("dir"); s.add_argument("digest")
    a = ap.parse_args()
    globals()[f"cmd_{a.cmd}"](a)
