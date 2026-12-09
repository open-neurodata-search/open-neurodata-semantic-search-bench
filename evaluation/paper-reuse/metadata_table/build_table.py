"""Dry-run test: one neutral SQLite table of all metadata in the mirrored datasets.

Table `meta(dataset, source, path, field, value, n_files)`:
- source 'pybids': entities and sidecar metadata as pybids indexes them (BIDSLayout, validate=False)
- source 'json':   top-level keys of dataset_description.json (pybids skips them); when pybids
                   fails on a dataset, of every .json file
- source 'tsv':    every column of every .tsv file with its distinct values
- source 'text':   README / CHANGES / LICENSE text, one row per file
Values over MAX_CHARS characters (not README text) are cut and marked; see table cut_values.
A column with only numbers (n/a aside) gets one row with its range.
Paths have sub-/ses- labels replaced by '*', so identical rows across subjects fold into one
row with n_files counting them. No cleaning, no synonyms, no categories.
"""
import csv, gzip, json, os, re, sqlite3, sys, time
from collections import defaultdict

import bids

MAX_DISTINCT = 500  # per (dataset, path, field); the rest is counted, not stored
MAX_CHARS = 2000  # longer values are cut and marked; the raw file stays readable

mirror, out = sys.argv[1], sys.argv[2]
fold = lambda p: re.sub(r"(sub|ses)-[^/_.]+", r"\1-*", p)


def num(v):
    try:
        return float(v)
    except ValueError:
        return None


def val(v):
    return v if isinstance(v, str) else json.dumps(v, sort_keys=True)


def main():
    if os.path.exists(out):
        os.remove(out)
    db = sqlite3.connect(out)
    db.execute("create table meta(dataset, source, path, field, value, n_files integer)")
    db.execute("create table truncated(dataset, path, field, distinct_values integer)")
    db.execute("create table cut_values(dataset, path, field, values_cut integer)")
    stats = {}
    for ds in sorted(d for d in os.listdir(mirror) if d.startswith("ds")):
        root = os.path.join(mirror, ds)
        t = time.time()
        rows = defaultdict(int)  # (source, path, field, value) -> n_files
        err = None
        try:
            layout = bids.BIDSLayout(root, validate=False, index_metadata=True)
            for f in layout.get(return_type="object"):
                rel = fold(os.path.relpath(f.path, root))
                for k, v in f.get_entities(metadata="all").items():
                    rows[("pybids", rel, k, val(v))] += 1
        except Exception as e:  # fallback: read every .json sidecar directly
            err = f"{type(e).__name__}: {e}"[:200]
            rows.clear()
            for dp, _, fns in os.walk(root):
                for fn in fns:
                    p = os.path.join(dp, fn)
                    if not fn.endswith(".json") or not os.path.getsize(p):
                        continue
                    try:
                        d = json.load(open(p, errors="replace"))
                    except Exception:
                        continue
                    if isinstance(d, dict):
                        rel = fold(os.path.relpath(p, root))
                        for k, v in d.items():
                            rows[("json", rel, k, val(v))] += 1
        # pybids doesn't index dataset_description.json's own fields (name, authors, licence):
        # copy its top-level keys as they are
        dd = os.path.join(root, "dataset_description.json")
        if err is None and os.path.exists(dd) and os.path.getsize(dd):
            try:
                d = json.load(open(dd, errors="replace"))
                for k, v in (d.items() if isinstance(d, dict) else []):
                    rows[("json", "dataset_description.json", k, val(v))] += 1
            except Exception:
                pass
        for dp, _, fns in os.walk(root):
            for fn in fns:
                p = os.path.join(dp, fn)
                rel = fold(os.path.relpath(p, root))
                if fn in ("README", "README.md", "README.txt", "CHANGES", "LICENSE") and os.path.getsize(p):
                    rows[("text", rel, fn, open(p, errors="replace").read())] += 1
                if not (fn.endswith(".tsv") or fn.endswith(".tsv.gz")) or not os.path.getsize(p):
                    continue
                op = gzip.open if fn.endswith(".gz") else open
                try:
                    with op(p, "rt", errors="replace", newline="") as fh:
                        r = csv.reader(fh, delimiter="\t")
                        head = next(r, None)
                        if fn.endswith(".gz") and head is not None and not any(head):
                            continue
                        cols = defaultdict(set)
                        for line in r:
                            for h, v in zip(head or [], line):
                                cols[h].add(v)
                    for h, vs in cols.items():
                        nums = [num(v) for v in vs if v not in ("n/a", "")]
                        if nums and all(x is not None for x in nums):
                            # numeric column: one row with its range, not every number
                            rows[("tsv", rel, h, f"numeric {min(nums):g} to {max(nums):g}, {len(nums)} distinct")] += 1
                            for v in vs & {"n/a", ""}:
                                rows[("tsv", rel, h, v)] += 1
                        else:
                            for v in vs:
                                rows[("tsv", rel, h, v)] += 1
                except Exception:
                    pass
        # cap distinct values per (path, field), record the cap
        per = defaultdict(list)
        long_values = defaultdict(int)
        for (src, path, field, value), n in rows.items():
            if src != "text" and len(value) > MAX_CHARS:
                long_values[(path, field)] += 1
                value = value[:MAX_CHARS] + f" [cut, {len(value)} characters]"
            per[(src, path, field)].append((value, n))
        for (path, field), k in long_values.items():
            db.execute("insert into cut_values values (?,?,?,?)", (ds, path, field, k))
        kept = 0
        for (src, path, field), vs in per.items():
            if len(vs) > MAX_DISTINCT:
                db.execute("insert into truncated values (?,?,?,?)", (ds, path, field, len(vs)))
                vs = sorted(vs, key=lambda x: -x[1])[:MAX_DISTINCT]
            db.executemany("insert into meta values (?,?,?,?,?,?)",
                           [(ds, src, path, field, v, n) for v, n in vs])
            kept += len(vs)
        stats[ds] = {"rows": kept, "secs": round(time.time() - t, 1), "pybids_error": err}
        print(ds, stats[ds], flush=True)
    db.commit()
    db.execute("create index i_field on meta(field)")
    db.commit()
    db.execute("vacuum")
    json.dump(stats, open(out + ".stats.json", "w"), indent=1)


main()
