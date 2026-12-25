"""Loads runs/docs.jsonl into the local index with OpenNeuro's mapping (upstream/datasets-mapping.json). Called by start.sh."""
import json, urllib.request
from pathlib import Path
H = Path(__file__).resolve().parent; U = "http://localhost:9209/"
def call(m, p, b, t="application/json"): return json.load(urllib.request.urlopen(urllib.request.Request(U + p, b.encode(), {"Content-Type": t}, method=m), timeout=300))
call("PUT", "datasets", json.dumps({"mappings": json.loads((H / "upstream/datasets-mapping.json").read_text())}))
R = [json.loads(l) for l in open(H / "runs/docs.jsonl")]; bad = []
for i in range(0, len(R), 50):
    a = call("POST", "_bulk", "".join(json.dumps({"index": {"_index": "datasets", "_id": r["id"]}}) + "\n" + json.dumps(r) + "\n" for r in R[i:i + 50]), "application/x-ndjson")
    bad += [(x["index"]["_id"], x["index"]["error"]["reason"][:150]) for x in a["items"] if x["index"].get("error")]
call("POST", "datasets/_refresh", ""); print(call("GET", "datasets/_count", "")["count"], "loaded of", len(R), "| refused:", bad)
