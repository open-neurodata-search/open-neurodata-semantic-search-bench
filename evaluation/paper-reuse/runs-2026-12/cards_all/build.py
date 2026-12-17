"""Cards for the whole catalogue, one dataset at a time, with judge1's fixed code (fetch_meta.py,
build_table.py, render_card.py, unchanged; FROM_COMMIT in judge1/code).

Per dataset: fetch its metadata files into stage/<ds>/, build tables/<ds>.sqlite, render cards/<ds>.md,
pack the fetched files into mirror/<ds>.tar.gz (for the judges' lookup tools later), keep the fetch log
in logs/<ds>.json, remove the stage. A dataset is done when its card, table, packed files and log exist.

Resumable: rerun the same command; done datasets are skipped, a half-done one is redone from scratch.
A step that fails or runs over its time limit is logged in failed.json and retried on the next run.
--merge joins the per-dataset tables into meta.sqlite (no network).
Catalogue: judge2/catalogue.tsv (OpenNeuro snapshot list fetched 2026-12-11), not the round's snapshot.
Downloaded files are untrusted: the code runs with python -I from this folder, never from inside them.
Usage: python3 build.py [--workers 4] | --status | --merge
"""
import json, os, shutil, sqlite3, subprocess, sys, tarfile, time
from concurrent.futures import ThreadPoolExecutor

H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
CODE = f"{R}/judge1/code"; PY = f"{R}/judge1/.venv/bin/python"
CAT = f"{R}/judge2/catalogue.tsv"
D = {k: f"{H}/{k}" for k in ("stage", "tables", "cards", "mirror", "logs")}
for p in D.values():
    os.makedirs(p, exist_ok=True)
IDS = sorted(l.split("\t")[0] for l in open(CAT) if l.startswith("ds"))
if os.environ.get("ONLY"):  # testing: a few named datasets
    IDS = [d for d in IDS if d in os.environ["ONLY"].split(",")]
LIMIT = {"fetch": 4 * 3600, "table": 2 * 3600, "card": 1800}
MIN_FREE = 5 * 1024**3  # stop starting new datasets below 5 GB free disk


def done(ds):
    return all(os.path.exists(p) for p in (f"{D['cards']}/{ds}.md", f"{D['tables']}/{ds}.sqlite",
                                             f"{D['mirror']}/{ds}.tar.gz", f"{D['logs']}/{ds}.json"))


def step(name, args, ds):
    r = subprocess.run([PY, "-I", *args], cwd=H, capture_output=True, text=True, timeout=LIMIT[name])
    open(f"{D['stage']}/{ds}.{name}.out", "w").write(r.stdout[-20000:] + r.stderr[-20000:])
    if r.returncode:
        raise RuntimeError(f"{name} exit {r.returncode}: {(r.stderr or r.stdout)[-300:]}")


def one(ds):
    if done(ds):
        return ds, "skip", 0
    if shutil.disk_usage(H).free < MIN_FREE:
        return ds, "disk", 0
    t = time.time(); st = f"{D['stage']}/{ds}"
    shutil.rmtree(st, ignore_errors=True)
    for p in (f"{D['tables']}/{ds}.sqlite", f"{D['cards']}/{ds}.md", f"{D['mirror']}/{ds}.tar.gz"):
        if os.path.exists(p):
            os.remove(p)
    try:
        step("fetch", [f"{CODE}/fetch_meta.py", CAT, st, ds], ds)
        step("table", [f"{CODE}/build_table.py", st, f"{st}.sqlite"], ds)
        step("card", [f"{CODE}/render_card.py", f"{st}.sqlite", f"{st}.cards"], ds)
        card = f"{st}.cards/{ds}.md"
        if not os.path.exists(card):  # no rows at all (e.g. the listing failed): an empty card says so
            open(card, "w").write(f"# {ds}\n\n[no metadata could be read; see the fetch log]\n")
        with tarfile.open(f"{D['mirror']}/{ds}.tar.gz.part", "w:gz") as tf:
            if os.path.isdir(f"{st}/{ds}"):
                tf.add(f"{st}/{ds}", arcname=ds)
        os.replace(f"{D['mirror']}/{ds}.tar.gz.part", f"{D['mirror']}/{ds}.tar.gz")
        shutil.move(f"{st}.sqlite", f"{D['tables']}/{ds}.sqlite")
        shutil.move(card, f"{D['cards']}/{ds}.md")
        shutil.copy(f"{st}/fetch_log.json", f"{D['logs']}/{ds}.json")  # written last: marks the dataset done
    except Exception as e:
        return ds, f"failed: {type(e).__name__}: {e}"[:400], time.time() - t
    finally:
        for p in (st, f"{st}.cards"):
            shutil.rmtree(p, ignore_errors=True)
        for p in (f"{st}.sqlite",):
            if os.path.exists(p):
                os.remove(p)
    return ds, "ok", time.time() - t


def status():
    n = sum(done(d) for d in IDS)
    failed = json.load(open(f"{H}/failed.json")) if os.path.exists(f"{H}/failed.json") else {}
    used = sum(os.path.getsize(os.path.join(dp, f)) for k in ("cards", "tables", "mirror") for dp, _, fs in os.walk(D[k]) for f in fs)
    print(f"{n} of {len(IDS)} datasets done; failed in the last run: {len(failed)}; "
          f"output {used / 1024**3:.1f} GB; disk free {shutil.disk_usage(H).free / 1024**3:.1f} GB")


if "--status" in sys.argv:
    status(); sys.exit()

if "--merge" in sys.argv:
    out = f"{H}/meta.sqlite.part"
    if os.path.exists(out):
        os.remove(out)
    db = sqlite3.connect(out)
    for i, ds in enumerate(d for d in IDS if done(d)):
        db.execute("attach ? as s", (f"{D['tables']}/{ds}.sqlite",))
        for t in ("meta", "truncated", "cut_values"):
            if i == 0:
                db.execute(f"create table {t} as select * from s.{t} where 0")
            db.execute(f"insert into {t} select * from s.{t}")
        db.commit(); db.execute("detach s")
    db.execute("create index meta_ds on meta(dataset)"); db.commit(); db.close()
    os.replace(out, f"{H}/meta.sqlite")
    status(); sys.exit()

W = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
todo = [d for d in IDS if not done(d)]
print(f"{len(IDS) - len(todo)} done, {len(todo)} to build, {W} workers", flush=True)
failed = {}
with ThreadPoolExecutor(W) as ex:
    for k, (ds, s, secs) in enumerate(ex.map(one, todo), 1):
        if s.startswith("failed") or s == "disk":
            failed[ds] = s
            json.dump(failed, open(f"{H}/failed.json", "w"), indent=1)
        print(f"[{k}/{len(todo)}] {ds} {s} {secs:.0f}s", flush=True)
json.dump(failed, open(f"{H}/failed.json", "w"), indent=1)
status()
print("Rerun the same command to retry failures and continue." if failed else "All done; run --merge.")
