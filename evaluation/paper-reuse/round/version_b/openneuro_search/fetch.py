"""Downloads what OpenNeuro's indexer puts into its search index, for all public datasets, from the public API.
    python3 openneuro_search/fetch.py        resumable; runs/docs.jsonl (one dataset per line) and runs/fetched.json (time, counts, errors)
Same fields as upstream/index-query.ts (commit e5884bc), without `permissions`, which the public can't read and the search of public datasets doesn't use."""
import json, re, sys, time, urllib.request
from pathlib import Path
H = Path(__file__).resolve().parent; O = H / "runs"; O.mkdir(exist_ok=True); PART = O / "docs.part.jsonl"; CUR = O / "cursor.txt"
src = (H / "upstream/index-query.ts").read_text(); frag = re.search(r"INDEX_DATASET_FRAGMENT = gql`(.*?)`", src, re.S)[1]
frag = re.sub(r"\n    permissions \{.*?\n    \}(?=\n    analytics)", "", frag, flags=re.S); assert "permissions" not in frag and "analytics" in frag
Q = "query getDatasets($cursor: String) { datasets(first: 25, after: $cursor, orderBy: {created: descending}, filterBy: {public: true}) { edges { node { ...DatasetIndex } } pageInfo { endCursor hasNextPage count } } }" + frag
def post(v):
    for k in range(6):
        try:
            r = urllib.request.Request("https://openneuro.org/crn/graphql", json.dumps({"query": Q, "variables": v}).encode(), {"Content-Type": "application/json", "User-Agent": "dataset-search-research"})
            d = json.load(urllib.request.urlopen(r, timeout=180))
            if d.get("data") and d["data"].get("datasets"): return d
            err = json.dumps(d.get("errors"))[:300]
        except Exception as e: err = repr(e)
        print("retry", k, err, flush=True); time.sleep(5 * 2 ** k)
    sys.exit("gave up; run again to go on")
cur = CUR.read_text() or None if CUR.exists() else None; errs = 0
if not cur: PART.write_text("")
while True:
    d = post({"cursor": cur}); D = d["data"]["datasets"]; errs += len(d.get("errors") or [])
    with open(PART, "a") as f: f.writelines(json.dumps(e["node"], ensure_ascii=False) + "\n" for e in D["edges"] if e and e.get("node"))
    cur = D["pageInfo"]["endCursor"]; CUR.write_text(cur or "")
    if not D["pageInfo"]["hasNextPage"]: break
    time.sleep(0.5)
rows = {}
for l in open(PART): r = json.loads(l); rows[r["id"]] = r
(O / "docs.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows.values())); CUR.unlink(); PART.unlink()
i = {"ended": time.strftime("%FT%TZ", time.gmtime()), "datasets": len(rows), "count_by_api": D["pageInfo"]["count"], "field_errors": errs, "without_snapshot": sum(not r.get("latestSnapshot") for r in rows.values()), "without_metadata": sum(not r.get("metadata") for r in rows.values())}
(O / "fetched.json").write_text(json.dumps(i, indent=1)); print(i)
