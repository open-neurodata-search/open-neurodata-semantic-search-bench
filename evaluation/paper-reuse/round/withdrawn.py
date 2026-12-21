"""Which datasets of the catalogue OpenNeuro no longer serves.

    withdrawn.py CATALOGUE.tsv OUT.txt

Asks OpenNeuro's public API for every dataset of the catalogue at its pinned version, not only for the judged ones, so
the list does not show which datasets are in the pool. Writes one line per dataset that is refused or gone:
id <tab> pinned version <tab> what OpenNeuro answered. It stops without writing if a request fails three times: a
dataset that could not be asked about is not listed as withdrawn.
The round reads the committed withdrawn.txt (label.py): a pair with one of these datasets is not judged, and a label
it got earlier does not enter the set.
"""
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

URL = "https://openneuro.org/crn/graphql"
QUERY = "query($d:ID!,$t:String!){snapshot(datasetId:$d,tag:$t){id}}"


def ask(row):
    ds, tag = row[0], row[1]
    body = json.dumps({"query": QUERY, "variables": {"d": ds, "t": tag}}).encode()
    for _ in range(3):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(URL, body, {"content-type": "application/json"}), timeout=120))
        except Exception:
            continue
        if r.get("errors"):
            return ds, tag, str(r["errors"][0].get("message"))[:120]
        return ds, tag, None if (r.get("data") or {}).get("snapshot") else "no such snapshot"
    return ds, tag, False


def main(catalogue, out):
    rows = [l.rstrip("\n").split("\t") for l in open(catalogue) if l.strip() and not l.startswith("#")]
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(ask, rows))
    if any(why is False for *_, why in res):
        sys.exit(f"{sum(why is False for *_, why in res)} datasets could not be asked about: run it again")
    gone = [(ds, tag, why) for ds, tag, why in res if why]
    with open(out, "w") as f:
        f.writelines(f"{ds}\t{tag}\t{why}\n" for ds, tag, why in sorted(gone))
    print(f"{len(rows)} datasets asked, {len(gone)} no longer served")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
