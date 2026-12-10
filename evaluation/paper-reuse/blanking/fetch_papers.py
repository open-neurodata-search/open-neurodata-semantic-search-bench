"""Download papers' full text from Europe PMC as JATS XML, unchanged.

Usage:
    fetch_papers.py out_dir PMC10006907 PMC9876543 ...
    fetch_papers.py out_dir --from list.txt [--sample 20 --seed 1]

--from reads one PMCID per line ('#' starts a comment). --sample draws from the sorted list,
so the draw doesn't depend on the file's order.
Writes out_dir/<PMCID>.xml and out_dir/papers.tsv: pmcid, status, bytes, sha256.
A paper already in out_dir as whole XML is not fetched again.
"""
import hashlib, os, random, sys, time, urllib.error, urllib.request
import xml.etree.ElementTree as ET

URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/{}/fullTextXML"


def get(pmcid):
    for i in range(3):
        try:
            return "ok", urllib.request.urlopen(URL.format(pmcid), timeout=120).read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return "no full text", b""
        except Exception:
            pass
        time.sleep(10 * (i + 1))  # Europe PMC refuses connections now and then
    return "failed", b""


def main():
    out, *rest = sys.argv[1:]
    if rest[:1] == ["--from"]:
        ids = sorted({l.split("#")[0].strip() for l in open(rest[1])} - {""})
        if "--sample" in rest:
            n = int(rest[rest.index("--sample") + 1])
            seed = int(rest[rest.index("--seed") + 1]) if "--seed" in rest else 1
            ids = random.Random(seed).sample(ids, n)
    else:
        ids = rest
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "papers.tsv"), "w") as log:
        log.write("pmcid\tstatus\tbytes\tsha256\n")
        for pmcid in ids:
            path = os.path.join(out, pmcid + ".xml")
            data = open(path, "rb").read() if os.path.exists(path) else b""
            try:  # a file from an earlier, interrupted run is kept if it is whole
                ET.fromstring(data)
                status = "ok, fetched earlier"
            except ET.ParseError:
                status, data = get(pmcid)
                if data:
                    open(path, "wb").write(data)
            log.write(f"{pmcid}\t{status}\t{len(data)}\t{hashlib.sha256(data).hexdigest() if data else ''}\n")
            print(pmcid, status, len(data), flush=True)
            log.flush()
            if not status.endswith("earlier"):
                time.sleep(0.5)  # be gentle with the server


main()
