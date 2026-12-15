"""Lookup tool for one dataset. Usage: lookup.py DATASET query "SQL" | list [prefix] | read PATH

DATASET is fixed per judge call by the runner (it writes a wrapper), so a judge only sees its dataset.
"""
import os
import sqlite3
import sys

WORK = os.environ.get("PAPER_REUSE_WORK") or sys.exit("set PAPER_REUSE_WORK to the working folder (see runs-2026-12/README.md)")
TABLE = f"{WORK}/jdg/meta.sqlite"
FILES = f"{WORK}/jdg/files"
MAX_OUT = 20000


def out(s):
    s = str(s)
    print(s[:MAX_OUT] + (f"\n[cut at {MAX_OUT} characters]" if len(s) > MAX_OUT else ""))


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    ds, cmd, args = sys.argv[1], sys.argv[2], sys.argv[3:]
    root = os.path.realpath(os.path.join(FILES, ds))
    if cmd == "query":
        db = sqlite3.connect(":memory:")
        db.execute(f"attach 'file:{TABLE}?mode=ro' as src")
        db.execute("create table meta as select * from src.meta where dataset = ?", (ds,))
        db.execute("detach src")
        try:
            rows = db.execute(" ".join(args)).fetchmany(500)
        except Exception as e:
            out(f"SQL error: {e}")
            return
        out("\n".join(" | ".join("" if v is None else str(v) for v in r) for r in rows) or "(no rows)")
    elif cmd == "list":
        prefix = args[0] if args else ""
        paths = []
        for d, _, fs in os.walk(root):
            for f in fs:
                rel = os.path.relpath(os.path.join(d, f), root)
                if rel.startswith(prefix) and not rel.startswith("."):
                    paths.append(rel)
        paths.sort()
        out("\n".join(paths[:2000]) + (f"\n[{len(paths)} paths, first 2000 shown]" if len(paths) > 2000 else ""))
    elif cmd == "read" and args:
        p = os.path.realpath(os.path.join(root, args[0]))
        if not p.startswith(root + os.sep) or not os.path.isfile(p):
            out("no such file")
        elif os.path.getsize(p) == 0:
            out("(a data file, or empty: data files are not available in this run)")
        else:
            if p.endswith(".gz"):
                import gzip
                out(gzip.open(p, "rt", errors="replace").read())
            else:
                out(open(p, errors="replace").read())
    else:
        sys.exit(__doc__)


main()
