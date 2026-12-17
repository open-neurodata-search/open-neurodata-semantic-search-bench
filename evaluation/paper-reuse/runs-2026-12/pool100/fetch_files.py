"""Files and table rows of the pooled datasets, for the judges' lookup tools.

The cards come from GitHub Actions run 49334689544 (cards_all/cards). That run keeps tables and cards, not the
downloaded files, so the files of the datasets in the pool are fetched here: same code (cards-ci 5af3f60 in
~/Desktop/bench-cards, unchanged), same pinned catalogue (the run's catalogue.tsv), FETCH_GIT=github.

Per dataset of pool.json up to band N: fetch its metadata files, build its table, pack the files into
cards_run/mirror/<ds>.tar.gz, keep cards_run/tables/<ds>.sqlite and cards_run/logs/<ds>.json. No card is written.
cards_run/cards is a link to cards_all/cards. --merge joins the tables into cards_run/meta.sqlite (no network).
Resumable: done datasets are skipped, a half-done one is redone; failures are listed in cards_run/failed.json.
Downloaded files are untrusted: the code runs with python -I and never from inside them.
Usage: python3 fetch_files.py --upto N [--workers 4] | --merge | --status
"""
import json, os, shutil, sqlite3, subprocess, sys, tarfile, time
from concurrent.futures import ThreadPoolExecutor

H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
CODE = os.path.expanduser("~/Desktop/bench-cards/evaluation/paper-reuse/metadata_table")
PY = f"{R}/judge1/.venv/bin/python"
CR = f"{R}/cards_run"
CAT = f"{CR}/catalogue.tsv"
D = {k: f"{CR}/{k}" for k in ("stage", "tables", "mirror", "logs")}
for p in D.values():
    os.makedirs(p, exist_ok=True)
if not os.path.lexists(f"{CR}/cards"):
    os.symlink(f"{R}/cards_all/cards", f"{CR}/cards")
LIMIT = {"fetch": 2 * 3600, "table": 3600}
MIN_FREE = 5 * 1024**3
POOL = json.load(open(f"{H}/pool.json"))["pairs"]


def ids(upto):
    return sorted({d for _, d, b in POOL if b <= upto})


def done(ds):
    return all(os.path.exists(p) for p in (f"{D['tables']}/{ds}.sqlite", f"{D['mirror']}/{ds}.tar.gz", f"{D['logs']}/{ds}.json"))


def step(name, args, ds):
    r = subprocess.run([PY, "-I", *args], cwd=CR, capture_output=True, text=True, timeout=LIMIT[name],
                       env=dict(os.environ, FETCH_GIT="github"))
    open(f"{D['stage']}/{ds}.{name}.out", "w").write(r.stdout[-20000:] + r.stderr[-20000:])
    if r.returncode:
        raise RuntimeError(f"{name} exit {r.returncode}: {(r.stderr or r.stdout)[-300:]}")


def lock(ds):
    """One process per dataset: a lock file with the holder's pid. Waits while another live process holds it."""
    path = f"{D['stage']}/{ds}.lock"
    while True:
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, str(os.getpid()).encode()); os.close(fd)
            return path
        except FileExistsError:
            try:
                pid = int(open(path).read() or 0)
                if pid == os.getpid():  # another thread of this process: cannot happen, each dataset is one job
                    return path
                os.kill(pid, 0)
            except (ValueError, ProcessLookupError, FileNotFoundError):
                try:
                    os.remove(path)  # stale
                except FileNotFoundError:
                    pass
                continue
            except PermissionError:
                pass
            time.sleep(10)


def one(ds):
    if done(ds) or ds in os.environ.get("SKIP", "").split(","):
        return ds, "skip", 0
    lk = lock(ds)
    try:
        return fetch_one(ds)
    finally:
        if os.path.exists(lk):
            os.remove(lk)


def fetch_one(ds):
    if done(ds):
        return ds, "skip", 0
    if shutil.disk_usage(CR).free < MIN_FREE:
        return ds, "disk", 0
    t = time.time(); st = f"{D['stage']}/{ds}"
    shutil.rmtree(st, ignore_errors=True)
    for p in (f"{D['tables']}/{ds}.sqlite", f"{D['mirror']}/{ds}.tar.gz", f"{D['logs']}/{ds}.json"):
        if os.path.exists(p):
            os.remove(p)
    try:
        step("fetch", [f"{CODE}/fetch_meta.py", CAT, st, ds], ds)
        log = json.load(open(f"{st}/fetch_log.json")).get(ds, {})
        # ALLOW_FAILED=ds...,ds...: datasets whose failed files are gone at the source (HTTP 404), checked by hand;
        # they are built without those files, as the GitHub run built them. The fetch log keeps the list.
        if log.get("listing_failed") or (log.get("failed") and ds not in os.environ.get("ALLOW_FAILED", "").split(",")):
            raise RuntimeError(f"fetch incomplete: {str(log.get('listing_failed') or log.get('failed'))[:200]}")
        step("table", [f"{CODE}/build_table.py", st, f"{st}.sqlite"], ds)
        with tarfile.open(f"{D['mirror']}/{ds}.tar.gz.part", "w:gz") as tf:
            if os.path.isdir(f"{st}/{ds}"):
                tf.add(f"{st}/{ds}", arcname=ds)
        os.replace(f"{D['mirror']}/{ds}.tar.gz.part", f"{D['mirror']}/{ds}.tar.gz")
        shutil.move(f"{st}.sqlite", f"{D['tables']}/{ds}.sqlite")
        shutil.copy(f"{st}/fetch_log.json", f"{D['logs']}/{ds}.json")  # written last: marks the dataset done
    except Exception as e:
        return ds, f"failed: {type(e).__name__}: {e}"[:400], time.time() - t
    finally:
        shutil.rmtree(st, ignore_errors=True)
        for p in (f"{st}.sqlite", f"{st}.sqlite.stats.json"):
            if os.path.exists(p):
                os.remove(p)
    return ds, "ok", time.time() - t


if "--status" in sys.argv:
    for n in range(1, 11):
        i = ids(n)
        print(f"bands 1-{n}: {sum(done(d) for d in i)} of {len(i)} datasets done")
    sys.exit()

if "--merge" in sys.argv:
    out = f"{CR}/meta.sqlite.part"
    if os.path.exists(out):
        os.remove(out)
    db = sqlite3.connect(out)
    have = [d for d in ids(10) if done(d)]
    for i, ds in enumerate(have):
        db.execute("attach ? as s", (f"{D['tables']}/{ds}.sqlite",))
        for t in ("meta", "truncated", "cut_values"):
            if i == 0:
                db.execute(f"create table {t} as select * from s.{t} where 0")
            db.execute(f"insert into {t} select * from s.{t}")
        db.commit(); db.execute("detach s")
    db.execute("create index meta_ds on meta(dataset)"); db.commit(); db.close()
    os.replace(out, f"{CR}/meta.sqlite")
    print(f"merged {len(have)} datasets into {CR}/meta.sqlite"); sys.exit()

upto = int(sys.argv[sys.argv.index("--upto") + 1])
W = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
todo = [d for d in ids(upto) if not done(d) and d not in os.environ.get("SKIP", "").split(",")]
print(f"bands 1-{upto}: {len(ids(upto)) - len(todo)} done, {len(todo)} to fetch, {W} workers", flush=True)
failed = {}
with ThreadPoolExecutor(W) as ex:
    for k, (ds, s, secs) in enumerate(ex.map(one, todo), 1):
        if s.startswith("failed") or s == "disk":
            failed[ds] = s
        print(f"[{k}/{len(todo)}] {ds} {s} {secs:.0f}s", flush=True)
json.dump(failed, open(f"{CR}/failed.json", "w"), indent=1)
print(f"{len(failed)} failed. " + ("Rerun the same command to retry." if failed else "Run --merge."))
