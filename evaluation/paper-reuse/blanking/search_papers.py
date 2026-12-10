"""List open-access papers in Europe PMC whose full text names OpenNeuro or OpenfMRI, or holds a
token starting with "ds0" (an accession number such as ds000030).

The second part matters: Europe PMC's text search doesn't look inside link targets, and many
papers name OpenNeuro only in a link (openneuro.org/datasets/ds003061). In a sample of 30 papers
that matched only "ds0*", 18 reused an OpenNeuro dataset. The rest match other "DS0..." strings;
code drops them later, as a paper without a catalogue dataset stops after blanking.

Usage: search_papers.py out.txt
Writes one PMCID per line, sorted, with the query and the hit count as '#' comments.
"""
import json, sys, time, urllib.parse, urllib.request

URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
QUERY = '("openneuro" OR "openfmri" OR "10.18112/openneuro" OR ds0*) AND OPEN_ACCESS:y AND IN_EPMC:y'


def page(cursor):
    q = urllib.parse.urlencode({"query": QUERY, "format": "json", "pageSize": 1000,
                                "resultType": "idlist", "cursorMark": cursor})
    for i in range(5):
        try:
            return json.load(urllib.request.urlopen(f"{URL}?{q}", timeout=120))
        except Exception as e:
            print("retry", i, e, file=sys.stderr)
            time.sleep(10 * (i + 1))
    raise SystemExit("search failed")


ids, cursor, hits = set(), "*", None
while True:
    d = page(cursor)
    hits = d.get("hitCount")
    ids |= {r["pmcid"] for r in d.get("resultList", {}).get("result", []) if r.get("pmcid")}
    nxt = d.get("nextCursorMark")
    if not nxt or nxt == cursor:
        break
    cursor = nxt
with open(sys.argv[1], "w") as f:
    f.write(f"# Europe PMC query: {QUERY}\n# hits {hits}, with a PMCID {len(ids)}, {time.strftime('%Y-%m-%d')}\n")
    f.write("".join(p + "\n" for p in sorted(ids)))
print(hits, "hits,", len(ids), "PMCIDs")
