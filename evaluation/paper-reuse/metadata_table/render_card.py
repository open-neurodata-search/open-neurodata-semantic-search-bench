"""Render one text card per dataset from the metadata table: every row, grouped by path and field.

Usage: render_card.py meta.sqlite out_dir
Card layout (one line per path+field, values joined by ' | ', sorted by n_files then value):
    ## <path>
    <field>: <value> | <value> ...
README/CHANGES text comes first. Nothing is reworded. Per field at most CARD_VALUES values
(the most common first), each cut to CARD_CHARS characters; the line then says how many more
values the table holds. The full table stays queryable.
"""
import os, sqlite3, sys
from itertools import groupby

CARD_VALUES, CARD_CHARS = 20, 300
db, out = sqlite3.connect(sys.argv[1]), sys.argv[2]
os.makedirs(out, exist_ok=True)
for (ds,) in db.execute("select distinct dataset from meta order by 1").fetchall():
    lines = [f"# {ds}"]
    for path, field, value in db.execute(
            "select path, field, value from meta where dataset=? and source='text' order by path", (ds,)):
        lines += [f"## {path}", value.strip()]
    rows = db.execute("select path, field, value from meta where dataset=? and source!='text' "
                      "order by path, field, n_files desc, value", (ds,)).fetchall()
    for path, g in groupby(rows, key=lambda r: r[0]):
        lines.append(f"## {path}")
        for field, h in groupby(g, key=lambda r: r[1]):
            vs = [r[2] for r in h]
            shown = [v if len(v) <= CARD_CHARS else v[:CARD_CHARS] + " [cut]" for v in vs[:CARD_VALUES]]
            more = f" | [{len(vs) - CARD_VALUES} more values in the table]" if len(vs) > CARD_VALUES else ""
            lines.append(f"{field}: " + " | ".join(shown) + more)
    open(os.path.join(out, ds + ".md"), "w").write("\n".join(lines) + "\n")
