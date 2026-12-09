"""Download the metadata files of datasets at their pinned version and check every file.

Usage:
    fetch_meta.py catalogue.tsv out_dir --sample 20 --seed 1   # a random sample
    fetch_meta.py catalogue.tsv out_dir ds000001 ds003523      # named datasets
    fetch_meta.py catalogue.tsv out_dir --all
    fetch_meta.py catalogue.tsv out_dir --shard 3/8           # every 8th dataset from the 4th

Metadata files (.json, .tsv, .tsv.gz, README*, CHANGES, LICENSE) are downloaded whole, except
recordings stored as tables (RECORDINGS: physiology, stimulus, motion, eye tracking, time series),
which are data, not descriptions. A file over HARD_CAP bytes is listed as over_limit instead.
Every other file becomes an empty placeholder, so pybids still sees the file tree.
Every download is checked against OpenNeuro's file id:
- a plain file's id is its git blob hash (sha1 of "blob <size>\\0" + content);
- an annexed file's id is a git-annex key such as MD5E-s1780--9ce4...d361e1.md (md5 of content).
Writes out_dir/fetch_log.json: per dataset the tag, file counts, over-limit files and failures.
"""
import hashlib, json, os, random, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

URL = "https://openneuro.org/crn/graphql"
HARD_CAP = 500_000_000  # safety stop only; no metadata file of the dry run came near it
RECORDINGS = ("_physio.tsv", "_physio.tsv.gz", "_stim.tsv", "_stim.tsv.gz", "_motion.tsv",
              "_motion.tsv.gz", "_eyetrack.tsv", "_eyetrack.tsv.gz", "_timeseries.tsv",
              "_timeseries.tsv.gz")
META = (".json", ".tsv", ".tsv.gz")
NAMES = ("README", "README.md", "README.txt", "README.rst", "CHANGES", "LICENSE")


def gql(q, v):
    b = json.dumps({"query": q, "variables": v}).encode()
    req = urllib.request.Request(URL, b, {"content-type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=300))


def matches(fid, data):
    m = re.match(r"(MD5|SHA256)E?-s(\d+)--([0-9a-f]+)", fid)
    if m:
        h = hashlib.md5 if m.group(1) == "MD5" else hashlib.sha256
        return int(m.group(2)) == len(data) and h(data).hexdigest() == m.group(3)
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() == fid


def get(job):
    path, fid, url = job
    for _ in range(3):
        try:
            data = urllib.request.urlopen(url, timeout=120).read()
        except Exception:
            time.sleep(2)
            continue
        if not matches(fid, data):
            return ("badhash", path)
        open(path, "wb").write(data)
        return ("ok", path)
    return ("fail", path)


def main():
    cat, out, *rest = sys.argv[1:]
    rows = {r[0]: r for r in (l.rstrip("\n").split("\t") for l in open(cat) if not l.startswith("#"))}
    if rest[:1] == ["--all"]:
        ids = sorted(rows)
    elif rest[:1] == ["--sample"]:
        n, seed = int(rest[1]), int(rest[rest.index("--seed") + 1]) if "--seed" in rest else 1
        random.seed(seed)
        ids = random.sample(sorted(rows), n)  # sorted first, so the draw doesn't depend on file order
    elif rest[:1] == ["--shard"]:
        k, n = map(int, rest[1].split("/"))
        ids = sorted(rows)[k::n]
    else:
        ids = rest
    log = {}
    for ds in ids:
        tag, t = rows[ds][1], time.time()
        d = gql('query($d:ID!,$t:String!){snapshot(datasetId:$d,tag:$t){files(recursive:true)'
                '{id filename size directory urls}}}', {"d": ds, "t": tag})
        files = [f for f in d["data"]["snapshot"]["files"] if not f["directory"]]
        jobs, big, recordings, placeholders = [], [], [], 0
        for f in files:
            p = os.path.join(out, ds, f["filename"])
            os.makedirs(os.path.dirname(p), exist_ok=True)
            base = os.path.basename(f["filename"])
            if base.endswith(RECORDINGS):
                recordings.append(f["filename"])
            elif base.endswith(META) or base in NAMES:
                if (f["size"] or 0) <= HARD_CAP and f["urls"]:
                    jobs.append((p, f["id"], f["urls"][0]))
                    continue
                big.append(f["filename"])
            open(p, "wb").close()
            placeholders += 1
        with ThreadPoolExecutor(16) as ex:
            res = list(ex.map(get, jobs))
        log[ds] = {"tag": tag, "hexsha": rows[ds][2], "files": len(files),
                   "ok": sum(s == "ok" for s, _ in res),
                   "failed": [os.path.relpath(p, out) for s, p in res if s != "ok"],
                   "over_limit": big, "recordings_skipped": len(recordings),
                   "placeholders": placeholders,
                   "secs": round(time.time() - t, 1)}
        print(ds, tag, {k: (len(v) if isinstance(v, list) else v) for k, v in log[ds].items()}, flush=True)
    json.dump(log, open(os.path.join(out, "fetch_log.json"), "w"), indent=1)


main()
