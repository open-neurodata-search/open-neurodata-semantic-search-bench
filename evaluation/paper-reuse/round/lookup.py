"""The judges' three tools for one dataset, as a small MCP server over stdin and stdout. No shell is involved, so a
judge can do nothing else and cannot reach another dataset, the questions or the labels.

Usage (started by Claude Code from the configuration agent.py gives it): lookup.py DATASET
ROUND_DATA: the folder with meta.sqlite and mirror/ of the datasets being judged.
"""
import gzip
import json
import os
import sqlite3
import sys

MAX_OUT = 20000
TEXT = {"type": "string"}
TOOLS = [
    {"name": "query_table", "description": "Read-only SQL on table meta(dataset, source, path, field, value, n_files): every "
     "key and value of every metadata file of this dataset. At most 500 rows.",
     "inputSchema": {"type": "object", "properties": {"sql": TEXT}, "required": ["sql"]}},
    {"name": "list_files", "description": "The dataset's file paths. Files whose content was not fetched are marked [not fetched]. "
     "Optional: only paths that start with `prefix`, only paths that contain `contains`.",
     "inputSchema": {"type": "object", "properties": {"prefix": TEXT, "contains": TEXT}}},
    {"name": "read_file", "description": "The content of a fetched file. Optional: only lines that contain `contains` (the first "
     "line, with a table's column names, is always given).",
     "inputSchema": {"type": "object", "properties": {"path": TEXT, "contains": TEXT}, "required": ["path"]}},
]


def cut(s):
    return s if len(s) <= MAX_OUT else s[:MAX_OUT] + f"\n[cut at {MAX_OUT} characters]"


class Dataset:
    def __init__(self, data, ds):
        self.root = os.path.realpath(f"{data}/mirror/{ds}")
        self.db = sqlite3.connect(":memory:")
        self.db.execute("attach ? as src", (f"file:{os.path.realpath(data)}/meta.sqlite?mode=ro",))
        self.db.execute("create table meta as select * from src.meta where dataset = ?", (ds,))
        self.db.commit()
        self.db.execute("detach src")
        self.db.set_authorizer(lambda action, *_: sqlite3.SQLITE_OK if action in (
            sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE) else sqlite3.SQLITE_DENY)

    def query_table(self, sql):
        try:
            rows = self.db.execute(sql).fetchmany(500)
        except (sqlite3.Error, sqlite3.Warning) as e:
            return f"SQL error: {e}"
        return "\n".join(" | ".join("" if v is None else str(v) for v in r) for r in rows) or "(no rows)"

    def list_files(self, prefix="", contains=""):
        paths = []
        for d, _, files in os.walk(self.root):
            for f in files:
                full = os.path.join(d, f)
                rel = os.path.relpath(full, self.root)
                if rel.startswith(prefix) and contains.lower() in rel.lower() and rel != "fetch_log.json":
                    paths.append(rel + ("" if os.path.getsize(full) else "  [not fetched]"))
        paths.sort()
        return "\n".join(paths[:2000]) + (f"\n[{len(paths)} paths, first 2000 shown]" if len(paths) > 2000 else "") or "(no such files)"

    def read_file(self, path, contains=""):
        p = os.path.realpath(os.path.join(self.root, path))
        if not p.startswith(self.root + os.sep) or not os.path.isfile(p):
            return "no such file"
        if not os.path.getsize(p):
            return "This file exists in the dataset but was not fetched. Its content is unknown."
        with (gzip.open if p.endswith(".gz") else open)(p, "rt", errors="replace") as f:
            lines = f.read().splitlines()
        if contains:
            lines = lines[:1] + [x for x in lines[1:] if contains.lower() in x.lower()]
        return "\n".join(lines)


def main(ds):
    data = Dataset(os.environ["ROUND_DATA"], ds)
    for line in sys.stdin:
        try:
            m = json.loads(line)
        except ValueError:
            continue
        if "id" not in m:
            continue  # a notification
        method, params = m.get("method"), m.get("params") or {}
        reply = {"jsonrpc": "2.0", "id": m["id"]}
        if method == "initialize":
            reply["result"] = {"protocolVersion": params.get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}},
                               "serverInfo": {"name": "dataset", "version": "1"}}
        elif method == "tools/list":
            reply["result"] = {"tools": TOOLS}
        elif method == "tools/call" and params.get("name") in {t["name"] for t in TOOLS}:
            try:
                text, bad = cut(getattr(data, params["name"])(**(params.get("arguments") or {}))), False
            except (TypeError, OSError, EOFError) as e:
                text, bad = f"error: {type(e).__name__}", True
            reply["result"] = {"content": [{"type": "text", "text": text}], "isError": bad}
        elif method == "ping":
            reply["result"] = {}
        else:
            reply["error"] = {"code": -32601, "message": "unknown method"}
        print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
