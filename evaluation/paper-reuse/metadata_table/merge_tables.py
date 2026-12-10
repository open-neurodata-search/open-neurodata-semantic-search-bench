"""Merge the per-shard tables built by build_table.py into one, unchanged.

Usage: merge_tables.py [--remove-inputs] meta.sqlite shard1.sqlite shard2.sqlite ...
--remove-inputs deletes each shard once its rows are in, so the disk holds one copy.
Copies every row of meta, truncated and cut_values; fails if a dataset appears in two shards.
"""
import os, sqlite3, sys

args = sys.argv[1:]
remove = args[0] == "--remove-inputs"
if remove:
    args = args[1:]
out, shards = args[0], args[1:]
if os.path.exists(out):
    os.remove(out)
db = sqlite3.connect(out)
db.execute("create table meta(dataset, source, path, field, value, n_files integer)")
db.execute("create table truncated(dataset, path, field, distinct_values integer)")
db.execute("create table cut_values(dataset, path, field, values_cut integer)")
seen = set()
for s in sorted(shards):
    db.execute("attach ? as s", (s,))
    ds = {r[0] for r in db.execute("select distinct dataset from s.meta")}
    if ds & seen:
        raise SystemExit(f"{s}: datasets already merged from another shard: {sorted(ds & seen)[:5]}")
    seen |= ds
    for t in ("meta", "truncated", "cut_values"):
        db.execute(f"insert into {t} select * from s.{t}")
    db.commit()
    db.execute("detach s")
    if remove:
        os.remove(s)
    print(s, len(ds), "datasets", flush=True)
db.execute("create index i_field on meta(field)")
db.commit()  # no vacuum: rows were only added, and it would need a second copy on disk
print(len(seen), "datasets in", out)
