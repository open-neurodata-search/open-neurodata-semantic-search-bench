"""One row per dataset with its licence and authors, read from dataset_description.json in the table.

Usage: notice.py meta.sqlite NOTICE.tsv
Values are copied as stored; a dataset with no License field gets an empty cell.
"""
import json, sqlite3, sys

db = sqlite3.connect(sys.argv[1])
rows = {}
for ds, field, value in db.execute(
        "select dataset, field, value from meta where path='dataset_description.json' "
        "and field in ('License', 'Authors', 'Name') order by dataset"):
    rows.setdefault(ds, {})[field] = value
with open(sys.argv[2], "w") as f:
    f.write("dataset\tlicense\tname\tauthors\n")
    for ds in sorted({r[0] for r in db.execute("select distinct dataset from meta")}):
        r = rows.get(ds, {})
        clean = lambda v: (v or "").replace("\t", " ").replace("\n", " ")
        f.write(f"openneuro:{ds}\t{clean(r.get('License'))}\t{clean(r.get('Name'))}\t{clean(r.get('Authors'))}\n")
