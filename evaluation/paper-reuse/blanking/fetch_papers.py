"""Download papers' full text as JATS XML, unchanged.

Usage:
    fetch_papers.py out_dir PMC10006907 PMC9876543 ...
    fetch_papers.py out_dir --from list.txt [--sample 20 --seed 1]

--from reads one PMCID per line ('#' starts a comment). --sample draws from the sorted list,
so the draw doesn't depend on the file's order.

Source: the PMC open-access bucket that NCBI publishes on Amazon S3 (pmc-oa-opendata), latest
version of each article; Europe PMC's REST service only for an article not in the bucket.
The bucket answers in about a second; Europe PMC took up to a minute per article and refused
connections now and then. The two give the same article text; Europe PMC adds headings and
repeats the data availability statement under "Associated Data".

Writes out_dir/<PMCID>.xml and out_dir/papers.tsv: pmcid, status, source, bytes, sha256.
A paper already in out_dir as whole XML is not fetched again.
"""
import hashlib, os, random, re, sys, threading, time, urllib.error, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

S3 = "https://pmc-oa-opendata.s3.amazonaws.com"
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/{}/fullTextXML"


def http(url, tries=3, wait=5):
    """(status, bytes): 'ok', 'missing' (404) or 'failed'."""
    for i in range(tries):
        try:
            return "ok", urllib.request.urlopen(url, timeout=120).read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return "missing", b""
        except Exception:
            pass
        time.sleep(wait * (i + 1))
    return "failed", b""


def from_s3(pmcid):
    st, listing = http(f"{S3}/?list-type=2&delimiter=/&prefix={pmcid}.")
    if st != "ok":
        return st, b"", ""
    versions = re.findall(rf"<Prefix>({pmcid}\.(\d+))/</Prefix>", listing.decode())
    if not versions:
        return "missing", b"", ""
    v = max(versions, key=lambda x: int(x[1]))[0]
    st, data = http(f"{S3}/{v}/{v}.xml")
    return st, data, f"s3:{v}"


def get(pmcid):
    st, data, src = from_s3(pmcid)
    if st == "ok":
        return "ok", data, src
    st2, data = http(EPMC.format(pmcid), wait=10)  # not in the bucket, or the bucket failed
    if st2 == "ok":
        return "ok", data, "europepmc"
    return ("no full text" if st == st2 == "missing" else "failed"), b"", ""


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
    lock = threading.Lock()
    log = open(os.path.join(out, "papers.tsv"), "w")
    log.write("pmcid\tstatus\tsource\tbytes\tsha256\n")

    def one(pmcid):
        path = os.path.join(out, pmcid + ".xml")
        data = open(path, "rb").read() if os.path.exists(path) else b""
        try:  # a file from an earlier, interrupted run is kept if it is whole
            ET.fromstring(data)
            status, src = "ok, fetched earlier", ""
        except ET.ParseError:
            status, data, src = get(pmcid)
            if data:
                open(path, "wb").write(data)
        with lock:
            log.write(f"{pmcid}\t{status}\t{src}\t{len(data)}\t{hashlib.sha256(data).hexdigest() if data else ''}\n")
            log.flush()
            print(pmcid, status, src, len(data), flush=True)

    with ThreadPoolExecutor(8) as ex:
        list(ex.map(one, ids))
    log.close()


main()
