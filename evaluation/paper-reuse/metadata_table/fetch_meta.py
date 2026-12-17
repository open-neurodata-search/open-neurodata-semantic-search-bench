"""Download the metadata files of datasets at their pinned version and check every file.

Usage:
    fetch_meta.py catalogue.tsv out_dir --sample 20 --seed 1   # a random sample
    fetch_meta.py catalogue.tsv out_dir ds000001 ds003523      # named datasets
    fetch_meta.py catalogue.tsv out_dir --all
    fetch_meta.py catalogue.tsv out_dir --shard 3/8           # every 8th dataset from the 4th

Metadata files (.json, .tsv, .tsv.gz, README*, CHANGES, LICENSE) are downloaded whole, except
recordings stored as tables (RECORDINGS: physiology, stimulus, motion, eye tracking, time series;
PHYSIO_LIKE: _physio plus letters, such as _physioPULS.tsv), which are data, not descriptions. A file over HARD_CAP bytes is listed as over_limit instead.
Spreadsheets (SHEETS) under sourcedata/ and phenotype/ are downloaded up to SHEET_CAP bytes each, unless the
files of one naming pattern together exceed SHEET_GROUP_CAP bytes (listed as sheet_groups_over_limit).
Every other file becomes an empty placeholder, so pybids still sees the file tree.
Every download is checked against OpenNeuro's file id:
- a plain file's id is its git blob hash (sha1 of "blob <size>\\0" + content);
- an annexed file's id is a git-annex key such as MD5E-s1780--9ce4...d361e1.md (md5 of content).
With FETCH_GIT=github, plain files are first read from OpenNeuro's GitHub mirror
(github.com/OpenNeuroDatasets/<id>) at the pinned commit (the catalogue's hexsha), in one shallow
fetch per dataset instead of one download per file. The file list still comes from OpenNeuro, every
file is checked against its OpenNeuro id as above, and any file the mirror lacks (annexed files, a
mirror that lags or is empty, a fetch that fails) is downloaded from OpenNeuro as without it.
Writes out_dir/fetch_log.json: per dataset the tag, file counts, over-limit files and failures.
"""
import hashlib, json, os, random, re, shutil, subprocess, sys, time, urllib.error, urllib.request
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
# Many files of one naming pattern are recordings saved as spreadsheets, not descriptions: ds008192
# has 1,310 motion-capture .csv files under sourcedata/, each under SHEET_CAP, 8.3 GB together, and
# ran the table build out of memory. Files whose names differ only in sub-/ses- labels and digits
# form one group; a group over SHEET_GROUP_CAP bytes becomes placeholders and is listed in the log.
SHEET_GROUP_CAP = 50_000_000
sheet_group = lambda name: re.sub(r"\d+", "#", re.sub(r"(sub|ses)-[^/_.]+", r"\1-*", name))
GIT = os.environ.get("FETCH_GIT", "")
MIRROR = "https://github.com/OpenNeuroDatasets/{}.git"
GIT_TIMEOUT = 600  # a hanging fetch falls back to OpenNeuro after 10 minutes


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


def git_blobs(ds, sha, ids, tmp):
    """{blob id: bytes} for the wanted ids found in the mirror at commit sha; {} and a reason on any failure."""
    shutil.rmtree(tmp, ignore_errors=True)
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    try:
        run = lambda *a, **k: subprocess.run(["git", "-C", tmp, *a], check=True, capture_output=True,
                                             env=env, timeout=GIT_TIMEOUT, **k)
        os.makedirs(tmp)
        subprocess.run(["git", "init", "-q", tmp], check=True, capture_output=True, env=env)
        run("fetch", "-q", "--depth", "1", "--no-tags", MIRROR.format(ds), sha)
        r = run("cat-file", "--batch", input="".join(i + "\n" for i in ids).encode())
        out, buf, pos = {}, r.stdout, 0
        while pos < len(buf):
            nl = buf.index(b"\n", pos)
            head = buf[pos:nl].split()
            if len(head) == 3 and head[1] == b"blob":
                n = int(head[2])
                out[head[0].decode()] = buf[nl + 1:nl + 1 + n]
                pos = nl + 1 + n + 1
            else:
                pos = nl + 1
        return out, None
    except Exception as e:
        err = getattr(e, "stderr", b"") or b""
        return {}, f"{type(e).__name__}: {err.decode(errors='replace').strip() or e}"[:300]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def get(job):
    path, fid, url, blobs = job
    if os.path.exists(path) and os.path.getsize(path) and matches(fid, open(path, "rb").read()):
        return ("ok", path)  # fetched and checked in an earlier pass
    data = blobs.get(fid)
    if data is not None and matches(fid, data):
        open(path, "wb").write(data)
        return ("git", path)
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
        is_sheet = lambda f: (os.path.basename(f["filename"]).lower().endswith(SHEETS)
                              and f["filename"].startswith(SHEET_DIRS)
                              and (f["size"] or 0) <= SHEET_CAP and f["urls"])
        groups = {}  # pattern -> [files, bytes], over the spreadsheets that would be downloaded
        for f in files:
            if is_sheet(f):
                g = groups.setdefault(sheet_group(f["filename"]), [0, 0])
                g[0] += 1; g[1] += f["size"] or 0
        sheet_groups = {k: {"files": n, "bytes": b} for k, (n, b) in sorted(groups.items()) if b > SHEET_GROUP_CAP}
        for f in files:
            p = os.path.join(out, ds, f["filename"])
            os.makedirs(os.path.dirname(p), exist_ok=True)
            base = os.path.basename(f["filename"])
            if base.endswith(RECORDINGS) or PHYSIO_LIKE.search(base):
                recordings.append(f["filename"])
            elif is_sheet(f):
                if sheet_group(f["filename"]) not in sheet_groups:
                    jobs.append((p, f["id"], f["urls"][0]))
                    continue
            elif base.endswith(META) or base in NAMES:
                if (f["size"] or 0) <= HARD_CAP and f["urls"]:
                    jobs.append((p, f["id"], f["urls"][0]))
                    continue
                big.append(f["filename"])
            open(p, "wb").close()
            placeholders += 1
        blobs, git_err = {}, None
        if GIT:
            ids = sorted({fid for _, fid, _ in jobs if re.fullmatch(r"[0-9a-f]{40}", fid)})
            if ids:
                blobs, git_err = git_blobs(ds, rows[ds][2], ids, os.path.join(out, ".git-tmp"))
        with ThreadPoolExecutor(8) as ex:
            res = list(ex.map(get, [j + (blobs,) for j in jobs]))
        del blobs
        log[ds] = {"tag": tag, "hexsha": rows[ds][2], "files": len(files),
                   "ok": sum(s in ("ok", "git") for s, _ in res),
                   "failed": [os.path.relpath(p, out) for s, p in res if s not in ("ok", "git")],
                   "over_limit": big, "recordings_skipped": len(recordings),
                   "sheet_groups_over_limit": sheet_groups, "placeholders": placeholders,
                   "secs": round(time.time() - t, 1)}
        if GIT:
            log[ds]["from_git"] = sum(s == "git" for s, _ in res)
            if git_err:
                log[ds]["git_failed"] = git_err
        print(ds, tag, {k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in log[ds].items()}, flush=True)
        json.dump(log, open(os.path.join(out, "fetch_log.json"), "w"), indent=1)
    bad = [d for d, r in log.items() if r.get("listing_failed") or r.get("failed")]
    print(f"{len(log)} datasets, {len(bad)} with failures: {bad[:20]}", flush=True)


main()
