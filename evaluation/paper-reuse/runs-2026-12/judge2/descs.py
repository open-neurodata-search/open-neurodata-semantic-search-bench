"""Name and README of every catalogue dataset at its pinned tag, from OpenNeuro's API (for the sample draw only)."""
import json, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
URL = "https://openneuro.org/crn/graphql"
Q = "query($d:ID!,$t:String!){snapshot(datasetId:$d,tag:$t){description{Name} readme}}"
rows = [l.rstrip("\n").split("\t") for l in open("catalogue.tsv") if l.strip() and not l.startswith("#")]
def get(r):
    for i in range(5):
        try:
            b = json.dumps({"query": Q, "variables": {"d": r[0], "t": r[1]}}).encode()
            req = urllib.request.Request(URL, b, {"Content-Type": "application/json"})
            s = json.load(urllib.request.urlopen(req, timeout=60))["data"]["snapshot"]
            return r[0], {"name": (s.get("description") or {}).get("Name") or "", "readme": s.get("readme") or ""}
        except Exception as e:
            err = str(e); time.sleep(2 * (i + 1))
    return r[0], {"error": err}
with ThreadPoolExecutor(8) as ex:
    res = dict(ex.map(get, rows))
json.dump(res, open("descs.json", "w"))
print(len(res), "datasets,", sum("error" in v for v in res.values()), "errors")
