"""Render one text card per dataset from the metadata table, by fixed rules, the same for every dataset.

Usage: render_card.py meta.sqlite out_dir
Nothing is reworded; the full table stays queryable. Card layout:
    # <dataset>
    ## <README / CHANGES / ...>          text first, whole
    ## Lines shared by several files      each with the number of file groups it appears in
    ## <path pattern> (<n> files)
    <field>: <value> | <value> ...
Rules, in order:
1. Fold. Paths already have sub-/ses- labels as '*'; run-, echo-, chunk- and split- labels are folded
   the same way, files inside a recording folder (.mefd, .ds, .mff, .zarr) fold into that folder,
   and their rows merged. Numeric ranges of one field merge into one range. An entity
   line whose single value the path already shows (suffix, extension, task-rest, ...) is left out.
   A line that appears under SHARED_MIN or more path patterns is printed once, in the shared section.
2. Wide tables. A table file with more than WIDE_COLUMNS columns lists its column names, not values.
3. Cap. Sections go text, dataset level, raw data, derivatives; a section that would take the card
   past CARD_CHARS characters is left out, and the card ends with how many were.
Per field at most CARD_VALUES values (the most common first), each cut to VALUE_CHARS characters.
"""
import os, re, sqlite3, sys
from collections import Counter, defaultdict

CARD_VALUES, VALUE_CHARS = 20, 300
SHARED_MIN = 3
WIDE_COLUMNS = 50
WIDE_NAMES = 300  # column names listed for a wide table
CARD_CHARS = 120_000  # about 30,000 tokens
FOLD = re.compile(r"(run|echo|chunk|split)-[^/_.]+")
INSIDE_RECORDING = re.compile(r"^(.*?\.(?:mefd|ds|mff|zarr))/.*$")
NUMERIC = re.compile(r"numeric (\S+) to (\S+), (\d+) distinct")
# pybids entity name -> its key in BIDS file names
ENTITY_KEYS = {"task": "task", "acquisition": "acq", "ceagent": "ce", "tracer": "trc", "staining": "stain",
               "reconstruction": "rec", "direction": "dir", "run": "run", "modality": "mod", "echo": "echo",
               "flip": "flip", "inv": "inv", "mt": "mt", "part": "part", "processing": "proc",
               "recording": "recording", "space": "space", "atlas": "atlas", "roi": "roi", "split": "split",
               "nucleus": "nuc", "volume": "voi", "chunk": "chunk", "sample": "sample", "tracksys": "tracksys",
               "hemi": "hemi", "res": "res", "den": "den", "label": "label", "desc": "desc", "seg": "seg",
               "model": "model", "subset": "subset", "from": "from", "to": "to", "mode": "mode"}


def fold(path):
    return INSIDE_RECORDING.sub(r"\1", FOLD.sub(r"\1-*", path))


def cut(v):
    return v if len(v) <= VALUE_CHARS else v[:VALUE_CHARS] + " [cut]"


def field_line(field, values):
    """values: Counter value -> number of files."""
    nums = [NUMERIC.fullmatch(v) for v in values]
    if values and all(nums):
        lo = min(float(m[1]) for m in nums)
        hi = max(float(m[2]) for m in nums)
        return f"{field}: numeric {lo:g} to {hi:g}"
    vs = [v for v, _ in sorted(values.items(), key=lambda kv: (-kv[1], kv[0]))]
    more = f" | [{len(vs) - CARD_VALUES} more values in the table]" if len(vs) > CARD_VALUES else ""
    return f"{field}: " + " | ".join(cut(v) for v in vs[:CARD_VALUES]) + more


def shown_in_path(path, field, values):
    """An entity line adds nothing when the path already shows its single value."""
    if len(values) != 1:
        return False
    v = next(iter(values))
    name = os.path.basename(path)
    if field == "extension":
        return name.endswith(v)
    if field == "suffix":
        return bool(re.search(rf"(^|_){re.escape(v)}\.", name))
    if field == "datatype":
        return f"/{v}/" in f"/{path}"
    key = ENTITY_KEYS.get(field)
    return bool(key) and bool(re.search(rf"(^|[_/]){key}-{re.escape(v)}([_./]|$)", path))


def order(path):
    if path.startswith("derivatives/"):
        return 3
    if "/" in path:
        return 2
    return 1


def render(db, ds):
    out = [f"# {ds}"]
    for path, value in db.execute("select path, value from meta where dataset=? and source='text' order by path", (ds,)):
        out += [f"## {path}", value.strip()]
    fields = defaultdict(lambda: defaultdict(Counter))  # pattern -> field -> value -> files
    tsv = defaultdict(set)
    for path, field, value, n, source in db.execute(
            "select path, field, value, n_files, source from meta where dataset=? and source!='text'", (ds,)):
        p = fold(path)
        fields[p][field][value] += n or 1
        if source == "tsv":
            tsv[p].add(field)
    bodies, nfiles = {}, {}
    for p, fs in fields.items():
        nfiles[p] = sum(fs["extension"].values()) if "extension" in fs else 1
        if len(tsv[p]) > WIDE_COLUMNS:
            names = sorted(tsv[p])
            more = f" [+{len(names) - WIDE_NAMES} more]" if len(names) > WIDE_NAMES else ""
            rest = [field_line(f, fs[f]) for f in sorted(fs) if f not in tsv[p] and not shown_in_path(p, f, fs[f])]
            bodies[p] = rest + [f"columns ({len(names)}, values in the table): " + ", ".join(names[:WIDE_NAMES]) + more]
        else:
            bodies[p] = [field_line(f, fs[f]) for f in sorted(fs) if not shown_in_path(p, f, fs[f])]
    count = Counter(line for b in bodies.values() for line in set(b))
    shared = {line for line, c in count.items() if c >= SHARED_MIN}
    if shared:
        out.append("## Lines shared by several files")
        out += [f"{line}  (in {count[line]} file groups)" for line in sorted(shared, key=lambda l: (-count[l], l))]
    size = sum(len(l) + 1 for l in out)
    paths = sorted(bodies, key=lambda p: (order(p), p))
    left_out = 0
    for p in paths:
        section = [f"## {p}" + (f" ({nfiles[p]} files)" if nfiles[p] > 1 else "")] + [l for l in bodies[p] if l not in shared]
        s = sum(len(l) + 1 for l in section)
        if size + s > CARD_CHARS:
            left_out += 1
            continue
        out += section
        size += s
    if left_out:
        out.append(f"## [card kept under {CARD_CHARS:,} characters: {left_out} more file groups are in the table]")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    db, out = sqlite3.connect(sys.argv[1]), sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for (ds,) in db.execute("select distinct dataset from meta order by 1").fetchall():
        open(os.path.join(out, ds + ".md"), "w").write(render(db, ds))
