"""Dry-run test: one neutral SQLite table of all metadata in the mirrored datasets.

Table `meta(dataset, source, path, field, value, n_files)`:
- source 'pybids': entities and sidecar metadata as pybids indexes them (BIDSLayout, validate=False)
- source 'json':   top-level keys of dataset_description.json (pybids skips them); when pybids
                   fails on a dataset, of every .json file
- source 'tsv':    every column of every .tsv file with its distinct values
- source 'text':   README / CHANGES / LICENSE text, one row per file
- source 'sheet':  every column of every .csv/.xlsx/.xls/.ods file under sourcedata/ or phenotype/
                   (one table per sheet), with its distinct values, as for .tsv
Values over MAX_CHARS characters (not README text) are cut and marked; see table cut_values.
A column with only numbers (n/a aside) gets one row with its range.
Paths have sub-/ses- labels replaced by '*', so identical rows across subjects fold into one
row with n_files counting them. No cleaning, no synonyms, no categories.
"""
import csv, gzip, json, multiprocessing, os, pickle, re, resource, sqlite3, sys, tempfile, time
from collections import defaultdict

import bids

MAX_DISTINCT = 500  # per (dataset, path, field); the rest is counted, not stored
MAX_CHARS = 2000  # longer values are cut and marked; the raw file stays readable
PYBIDS_MEMORY = 8 * 1024**3  # bytes pybids may use on one dataset; above it, the files are read directly

mirror, out = sys.argv[1], sys.argv[2]
fold = lambda p: re.sub(r"(sub|ses)-[^/_.]+", r"\1-*", p)


def num(v):
    try:
        return float(v)
    except ValueError:
        return None


def val(v):
    return v if isinstance(v, str) else json.dumps(v, sort_keys=True)


def _pybids_child(root, result):
    resource.setrlimit(resource.RLIMIT_DATA, (PYBIDS_MEMORY, PYBIDS_MEMORY))
    try:
        rows = defaultdict(int)
        layout = bids.BIDSLayout(root, validate=False, index_metadata=True)
        for f in layout.get(return_type="object"):
            rel = fold(os.path.relpath(f.path, root))
            for k, v in f.get_entities(metadata="all").items():
                rows[("pybids", rel, k, val(v))] += 1
        out = (dict(rows), None)
    except Exception as e:  # MemoryError included; the peak shows whether the limit was the cause
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024
        out = (None, f"{type(e).__name__}: {e}"[:200] + f" (peak {peak} MB, limit {PYBIDS_MEMORY // 1024**2} MB)")
    with open(result, "wb") as fh:
        pickle.dump(out, fh)


def rss(pid):
    """Resident memory of a process in bytes (0 once it is gone)."""
    try:
        for line in open(f"/proc/{pid}/status"):
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) * 1024
    except OSError:
        pass
    return 0


def pybids_rows(root):
    """pybids's rows for one dataset, in a child process with a memory limit, so one
    dataset with a huge file tree can't take the whole build down. (rows, None) or (None, error)."""
    with tempfile.NamedTemporaryFile(suffix=".pkl") as tmp:
        p = multiprocessing.get_context("fork").Process(target=_pybids_child, args=(root, tmp.name))
        p.start()
        peak = 0
        while p.is_alive():  # RLIMIT_DATA alone doesn't hold pybids, so watch the real memory too
            peak = max(peak, rss(p.pid))
            if peak > PYBIDS_MEMORY:
                p.kill()
            p.join(0.5)
        if p.exitcode != 0 or not os.path.getsize(tmp.name):
            return None, (f"pybids process ended with exit code {p.exitcode} "
                          f"(peak {peak // 1024**2} MB, limit {PYBIDS_MEMORY // 1024**2} MB)")
        rows, err = pickle.load(open(tmp.name, "rb"))
    return (defaultdict(int, rows) if rows is not None else None), err


SHEETS = (".csv", ".csv.gz", ".xlsx", ".xls", ".ods")


def read_sheets(p):
    """(sheet name, header, rows) for each sheet of a spreadsheet or each .csv; nothing on any error."""
    low = p.lower()
    try:
        if low.endswith((".csv", ".csv.gz")):
            op = gzip.open if low.endswith(".gz") else open
            with op(p, "rt", errors="replace", newline="") as fh:
                sample = fh.read(65536); fh.seek(0)
                try:
                    dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
                except Exception:
                    dialect = csv.excel
                r = list(csv.reader(fh, dialect))
            return [("", r[0], r[1:])] if r else []
        if low.endswith(".xlsx"):
            import openpyxl
            wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
            out = []
            for ws in wb.worksheets:
                r = [["" if c is None else str(c) for c in row] for row in ws.iter_rows(values_only=True)]
                r = [x for x in r if any(v.strip() for v in x)]
                if r:
                    out.append((ws.title, r[0], r[1:]))
            return out
        if low.endswith(".xls"):
            import xlrd
            wb = xlrd.open_workbook(p)
            return [(sh.name, [str(v) for v in sh.row_values(0)], [[str(v) for v in sh.row_values(i)] for i in range(1, sh.nrows)])
                    for sh in wb.sheets() if sh.nrows]
        if low.endswith(".ods"):
            return []  # no reader installed; the file stays listed and readable as bytes
    except Exception:
        return []
    return []


def add_columns(rows, src, rel, head, body):
    cols = defaultdict(set)
    for line in body:
        for h, v in zip(head or [], line):
            cols[str(h)].add(str(v))
    for h, vs in cols.items():
        nums = [num(v) for v in vs if v not in ("n/a", "", "None")]
        if nums and all(x is not None for x in nums):
            rows[(src, rel, h, f"numeric {min(nums):g} to {max(nums):g}, {len(nums)} distinct")] += 1
            for v in vs & {"n/a", ""}:
                rows[(src, rel, h, v)] += 1
        else:
            for v in vs:
                rows[(src, rel, h, v)] += 1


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
        rows, err = pybids_rows(root)  # (source, path, field, value) -> n_files
        if rows is None:  # fallback: read every .json sidecar directly
            rows = defaultdict(int)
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
                if not os.path.getsize(p):
                    continue
                if fn.lower().endswith(SHEETS) and re.match(r"(sourcedata|phenotype)/", os.path.relpath(p, root)):
                    for sheet, head, body in read_sheets(p):
                        add_columns(rows, "sheet", rel + (f" [{sheet}]" if sheet else ""), head, body)
                    continue
                if not (fn.endswith(".tsv") or fn.endswith(".tsv.gz")):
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
