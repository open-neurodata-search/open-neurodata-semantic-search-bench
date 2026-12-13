"""Download the metadata files of datasets at their pinned version and check every file.

Usage:
    fetch_meta.py catalogue.tsv out_dir --sample 20 --seed 1   # a random sample
    fetch_meta.py catalogue.tsv out_dir ds000001 ds003523      # named datasets
    fetch_meta.py catalogue.tsv out_dir --all
    fetch_meta.py catalogue.tsv out_dir --shard 3/8           # every 8th dataset from the 4th

Metadata files (.json, .tsv, .tsv.gz, README*, CHANGES, LICENSE) are downloaded whole, except
recordings stored as tables (RECORDINGS: physiology, stimulus, motion, eye tracking, time series;
PHYSIO_LIKE: _physio plus letters, such as _physioPULS.tsv), which are data, not descriptions. A file over HARD_CAP bytes is listed as over_limit instead.
Every other file becomes an empty placeholder, so pybids still sees the file tree.
Every download is checked against OpenNeuro's file id:
- a plain file's id is its git blob hash (sha1 of "blob <size>\\0" + content);
- an annexed file's id is a git-annex key such as MD5E-s1780--9ce4...d361e1.md (md5 of content).
Writes out_dir/fetch_log.json: per dataset the tag, file counts, over-limit files and failures.
"""
import hashlib, json, os, random, re, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

URL = "https://openneuro.org/crn/graphql"
HARD_CAP = 500_000_000  # safety stop only; no metadata file of the dry run came near it
RECORDINGS = ("_physio.tsv", "_physio.tsv.gz", "_stim.tsv", "_stim.tsv.gz", "_motion.tsv",
              "_motion.tsv.gz", "_eyetrack.tsv", "_eyetrack.tsv.gz", "_timeseries.tsv",
              "_timeseries.tsv.gz")
# Scanner physiology logs saved under BIDS-like names (ds006642: sub-*_physioPULS.tsv, 15 MB each,
# not tab-separated) are recordings too.
PHYSIO_LIKE = re.compile(r"_physio[A-Za-z]+\.tsv(\.gz)?$")
META = (".json", ".tsv", ".tsv.gz")
NAMES = ("README", "README.md", "README.txt", "README.rst", "CHANGES", "LICENSE")
# Spreadsheets and tables under sourcedata/ and phenotype/ hold clinical and behavioural details
# (diagnoses, onset zones, scores) that the BIDS files often leave out; small ones are fetched too.
SHEETS = (".csv", ".csv.gz", ".xlsx", ".xls", ".ods")
SHEET_DIRS = ("sourcedata/", "phenotype/")
SHEET_CAP = 10_000_000


def gql(q, v):
    """OpenNeuro's API answers 502/504 now and then: retry with growing waits before giving up."""
    b = json.dumps({"query": q, "variables": v}).encode()
    for wait in (5, 15, 45, 120, 300, 0):
        try:
            req = urllib.request.Request(URL, b, {"content-type": "application/json"})
            return json.load(urllib.request.urlopen(req, timeout=300))
        except Exception as e:
            if not wait:
                raise
            print(f"  retry in {wait}s: {type(e).__name__}: {e}", flush=True)
            time.sleep(wait)


def matches(fid, data):
    m = re.match(r"(MD5|SHA256)E?-s(\d+)--([0-9a-f]+)", fid)
    if m:
        h = hashlib.md5 if m.group(1) == "MD5" else hashlib.sha256
        return int(m.group(2)) == len(data) and h(data).hexdigest() == m.group(3)
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() == fid


def get(job):
    path, fid, url = job
    if os.path.exists(path) and os.path.getsize(path) and matches(fid, open(path, "rb").read()):
        return ("ok", path)  # fetched and checked in an earlier pass
    for i, wait in enumerate((2, 10, 30, 90, 0)):
        try:
            data = urllib.request.urlopen(url, timeout=120).read()
        except urllib.error.HTTPError as e:
            # a pinned version that S3 no longer holds stays gone (ds003676, ds008951: hundreds of
            # files); waiting 132 s on each ran parts over the job time limit, so stop after the second try
            if e.code in (403, 404) and i >= 1:
                return ("fail", path)
            time.sleep(wait)
            continue
        except Exception:
            time.sleep(wait)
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
    os.makedirs(out, exist_ok=True)  # a part can start with a dataset that has no files
    lp = os.path.join(out, "fetch_log.json")
    log = json.load(open(lp)) if os.path.exists(lp) else {}  # a second pass adds to the first
    for ds in ids:
        tag, t = rows[ds][1], time.time()
        try:
            d = gql('query($d:ID!,$t:String!){snapshot(datasetId:$d,tag:$t){files(recursive:true)'
                    '{id filename size directory urls}}}', {"d": ds, "t": tag})
            files = [f for f in d["data"]["snapshot"]["files"] if not f["directory"]]
        except Exception as e:  # listed, not dropped: the summary counts these
            log[ds] = {"tag": tag, "hexsha": rows[ds][2], "listing_failed": f"{type(e).__name__}: {e}"[:300]}
            print(ds, tag, "LISTING FAILED", log[ds]["listing_failed"], flush=True)
            json.dump(log, open(os.path.join(out, "fetch_log.json"), "w"), indent=1)
            continue
        jobs, big, recordings, placeholders = [], [], [], 0
        for f in files:
            p = os.path.join(out, ds, f["filename"])
            os.makedirs(os.path.dirname(p), exist_ok=True)
            base = os.path.basename(f["filename"])
            if base.endswith(RECORDINGS) or PHYSIO_LIKE.search(base):
                recordings.append(f["filename"])
            elif (base.lower().endswith(SHEETS) and f["filename"].startswith(SHEET_DIRS)
                  and (f["size"] or 0) <= SHEET_CAP and f["urls"]):
                jobs.append((p, f["id"], f["urls"][0]))
                continue
            elif base.endswith(META) or base in NAMES:
                if (f["size"] or 0) <= HARD_CAP and f["urls"]:
                    jobs.append((p, f["id"], f["urls"][0]))
                    continue
                big.append(f["filename"])
            open(p, "wb").close()
            placeholders += 1
        with ThreadPoolExecutor(8) as ex:
            res = list(ex.map(get, jobs))
        log[ds] = {"tag": tag, "hexsha": rows[ds][2], "files": len(files),
                   "ok": sum(s == "ok" for s, _ in res),
                   "failed": [os.path.relpath(p, out) for s, p in res if s != "ok"],
                   "over_limit": big, "recordings_skipped": len(recordings),
                   "placeholders": placeholders,
                   "secs": round(time.time() - t, 1)}
        print(ds, tag, {k: (len(v) if isinstance(v, list) else v) for k, v in log[ds].items()}, flush=True)
        json.dump(log, open(os.path.join(out, "fetch_log.json"), "w"), indent=1)
    bad = [d for d, r in log.items() if r.get("listing_failed") or r.get("failed")]
    print(f"{len(log)} datasets, {len(bad)} with failures: {bad[:20]}", flush=True)


main()
