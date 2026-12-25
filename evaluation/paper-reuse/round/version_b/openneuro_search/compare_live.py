"""The 20 unrelated searches of test_searches.json on the local copy and on openneuro.org: shared part of the top 10 (pass mark: 90% on average).
    python3 openneuro_search/compare_live.py
Sends only test_searches.json to the live site. Never point it at the queries of the round."""
import json, subprocess, time, urllib.request
from pathlib import Path
H = Path(__file__).resolve().parent; T = json.loads((H / "test_searches.json").read_text()); S = []
L = json.loads(subprocess.run(["node", str(H / "search.mjs"), str(H / "test_searches.json")], capture_output=True, text=True, check=True).stdout)
Q = 'query($q: DatasetSearchInput!) { advancedSearch(query: $q, allDatasets: false, datasetType: "All Public", first: 10) { edges { id } pageInfo { count } } }'
rows = []
for t, l in zip(T, L):
    r = urllib.request.Request("https://openneuro.org/crn/graphql", json.dumps({"query": Q, "variables": {"q": t}}).encode(), {"Content-Type": "application/json", "User-Agent": "dataset-search-research"})
    d = json.load(urllib.request.urlopen(r, timeout=60)); a = (d.get("data") or {}).get("advancedSearch")
    if not a: print("live search failed:", json.dumps(d)[:300]); continue
    live = [e["id"] for e in a["edges"] if e]; n = max(len(live), len(l["ids"])); s = len(set(live) & set(l["ids"])) / n if n else 1.0; S.append(s)
    rows.append({"search": t, "live": live, "local": l["ids"], "count": [a["pageInfo"]["count"], l["count"]], "shared": s}); print(f"{s:.0%} same order {live == l['ids']} found live {a['pageInfo']['count']} local {l['count']}  {json.dumps(t)}"); time.sleep(1)
(H / "runs/compare_live.json").write_text(json.dumps({"at": time.strftime("%FT%TZ", time.gmtime()), "mean": sum(S) / len(S), "rows": rows}, indent=1)); print(f"mean {sum(S) / len(S):.1%} of {len(S)} searches")
