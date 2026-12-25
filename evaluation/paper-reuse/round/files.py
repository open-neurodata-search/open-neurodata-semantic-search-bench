"""The metadata files and tables of the judged datasets, fetched once and kept for every re-run and later run.

    files.py missing PAIRS.json CATALOGUE.tsv STORE K/N [LIST.json]   datasets of part K that neither STORE nor LIST has, written to STORE/ids.txt
    files.py add     NEW STORE NAME                          move NEW/mirror/* and NEW/meta.sqlite into STORE
    files.py take    PAIRS.json STORE DATA K/N               move what judging shard K needs from its part into DATA
    files.py check   PAIRS.json DATA K/N                     fail unless DATA holds every dataset of judging shard K
    files.py index   LIST.json RUN < STORE.tar.gz            write the list of a store that a run keeps, without unpacking it
    files.py layer   LIST.json RUN STORE                     add the datasets of STORE, which run RUN keeps, to the list
    files.py layers  PAIRS.json LIST.json K/N                the runs whose stores hold a dataset judging shard K needs

A run keeps only the datasets it fetched itself. LIST names, per part, every run that keeps a store and the datasets in it, so
a later run reads each store where it is instead of copying it (26 Dec 2026: 78 GB were copied to judge 209 pairs).

STORE is one part: mirror/<id>/, tables/<name>.sqlite (from build_table.py), logs/<name>.json (fetch_meta.py's log),
catalogue.sha256. add prints how many datasets have a file that could not be downloaded; such a file is missing
from the judge's file list, though the card, built earlier, may name it. A dataset belongs to a
part by the hash of its id, so it is in one part only and in the same part in every run. Judging shard K of N judges
the pairs whose dataset is in part K of N, so it loads that one part and no other. The files are those of the
versions pinned in the catalogue: a store made with another catalogue is not used. take keeps the rows of a dataset in
the order build_table.py wrote them, so lookup.py shows the judge the same as with a table built for the shard alone.
Only counts are printed: the names of the judged datasets are part of the sealed round.
"""
import hashlib
import json
import os
import shutil
import sqlite3
import sys
import tarfile

TABLES = {"meta": "dataset, source, path, field, value, n_files integer",
          "truncated": "dataset, path, field, distinct_values integer",
          "cut_values": "dataset, path, field, values_cut integer"}


def split(text):
    k, n = map(int, text.split("/"))
    return k, n


def part_of(ds, n):
    return int(hashlib.sha256(ds.encode()).hexdigest(), 16) % n


def pairs(path):
    return sorted(map(tuple, json.load(open(path))))


def of_shard(some, k, n):
    """The pairs judging shard k of n judges: those whose dataset is in part k, so the shard needs one part only."""
    return [p for p in sorted(map(tuple, some)) if part_of(p[1], n) == k]


def shard_datasets(path, shard):
    k, n = split(shard)
    return {ds for _, ds in of_shard(pairs(path), k, n)}


def held(store):
    d = f"{store}/mirror"
    return {x for x in os.listdir(d) if x.startswith("ds")} if os.path.isdir(d) else set()


def missing(pairs_file, catalogue, store, part, listed=None):
    k, n = split(part)
    os.makedirs(f"{store}/mirror", exist_ok=True)
    os.makedirs(f"{store}/tables", exist_ok=True)
    sha, mark = hashlib.sha256(open(catalogue, "rb").read()).hexdigest(), f"{store}/catalogue.sha256"
    if held(store) and (not os.path.exists(mark) or open(mark).read().strip() != sha):
        sys.exit("the kept files were made with another catalogue: start without them")
    open(mark, "w").write(sha + "\n")
    have = held(store)
    if listed:
        old = json.load(open(listed))
        if old["catalogue"] != sha:
            sys.exit("the kept files were made with another catalogue: start without them")
        have = have.union(*(x["ids"] for x in old["layers"]))
    want = {ds for _, ds in pairs(pairs_file) if part_of(ds, n) == k}
    todo = sorted(want - have)
    open(f"{store}/ids.txt", "w").write("".join(d + "\n" for d in todo))
    print(f"part {part}: {len(want)} datasets needed, {len(want) - len(todo)} kept from before, {len(todo)} to fetch")


def add(new, store, name):
    ids = open(f"{store}/ids.txt").read().split()
    lost = [d for d in ids if not os.path.isdir(f"{new}/mirror/{d}")]
    if lost:
        sys.exit(f"{len(lost)} datasets were not fetched. If OpenNeuro no longer serves them, run withdrawn.py and commit withdrawn.txt")
    if ids:
        for d in ids:
            shutil.move(f"{new}/mirror/{d}", f"{store}/mirror/{d}")
        shutil.move(f"{new}/meta.sqlite", f"{store}/tables/{name}.sqlite")
    os.remove(f"{store}/ids.txt")
    print(f"{len(ids)} datasets added, {len(held(store))} kept")
    log = f"{new}/mirror/fetch_log.json"
    if os.path.exists(log):
        failed = {d: len(r["failed"]) for d, r in json.load(open(log)).items() if d in ids and r.get("failed")}
        os.makedirs(f"{store}/logs", exist_ok=True)
        shutil.move(log, f"{store}/logs/{name}.json")
        print(f"files that could not be downloaded: {sum(failed.values())}, in {len(failed)} of the {len(ids)} datasets")


def take(pairs_file, store, data, shard):
    want = shard_datasets(pairs_file, shard) & held(store) - held(data)  # two runs may keep the same dataset
    os.makedirs(f"{data}/mirror", exist_ok=True)
    db = sqlite3.connect(f"{data}/meta.sqlite")
    for t, cols in TABLES.items():
        db.execute(f"create table if not exists {t}({cols})")
    db.execute("create temp table want(dataset primary key)")
    db.executemany("insert into want values (?)", [(d,) for d in sorted(want)])
    db.commit()
    for f in sorted(os.listdir(f"{store}/tables")):
        db.execute("attach ? as s", (f"{store}/tables/{f}",))
        for t in TABLES:
            db.execute(f"insert into main.{t} select * from s.{t} where dataset in (select dataset from want) order by s.{t}.rowid")
        db.commit()
        db.execute("detach s")
    db.execute("create index if not exists i_field on meta(field)")
    db.commit()
    for d in want:
        shutil.move(f"{store}/mirror/{d}", f"{data}/mirror/{d}")
    print(f"{len(want)} datasets taken")


def check(pairs_file, data, shard):
    want = shard_datasets(pairs_file, shard)
    lost = want - held(data)
    if lost:
        sys.exit(f"{len(lost)} of {len(want)} datasets have no files")
    print(f"files of all {len(want)} datasets are here")


def index(listed, run):
    ids, sha = set(), None
    with tarfile.open(fileobj=sys.stdin.buffer, mode="r|gz") as t:
        for m in t:
            path = os.path.normpath(m.name).split("/")
            if path == ["catalogue.sha256"]:
                sha = t.extractfile(m).read().decode().strip()
            elif path[0] == "mirror" and len(path) > 1 and path[1].startswith("ds"):
                ids.add(path[1])
    if not sha or not ids:
        sys.exit("this is not a store of kept files")
    json.dump({"catalogue": sha, "layers": [{"run": str(run), "ids": sorted(ids)}]}, open(listed, "w"))
    print(f"{len(ids)} datasets listed")


def layer(listed, run, store):
    sha, new = open(f"{store}/catalogue.sha256").read().strip(), held(store)
    old = json.load(open(listed)) if os.path.exists(listed) else {"catalogue": sha, "layers": []}
    if old["catalogue"] != sha:
        sys.exit("the kept files were made with another catalogue: start without them")
    old["layers"] = [x for x in old["layers"] if x["run"] != str(run)] + ([{"run": str(run), "ids": sorted(new)}] if new else [])
    json.dump(old, open(listed, "w"))
    print(f"{len(new)} datasets kept by this run, {sum(len(x['ids']) for x in old['layers'])} in {len(old['layers'])} runs")


def layers(pairs_file, listed, shard):
    want = shard_datasets(pairs_file, shard)
    print("\n".join(x["run"] for x in json.load(open(listed))["layers"] if want & set(x["ids"])))


if __name__ == "__main__":
    run = {"missing": (missing, (4, 5)), "add": (add, (3,)), "take": (take, (4,)), "check": (check, (3,)),
           "index": (index, (2,)), "layer": (layer, (3,)), "layers": (layers, (3,))}
    if len(sys.argv) < 2 or sys.argv[1] not in run or len(sys.argv) - 2 not in run[sys.argv[1]][1]:
        sys.exit(__doc__)
    run[sys.argv[1]][0](*sys.argv[2:])
