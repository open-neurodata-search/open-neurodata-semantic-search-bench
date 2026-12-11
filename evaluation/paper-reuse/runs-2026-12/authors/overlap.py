"""Author overlap between each test paper and the OpenNeuro datasets it cites. Code only, no model calls.
Paper authors: JATS <contrib contrib-type="author"> (surname + given names). Dataset authors: Authors in
dataset_description.json at the catalogue's pinned tag (OpenNeuro API). Match: same normalised surname and
same first initial. Compared with the writer's verdicts in rulestest2 (used datasets, no_question reasons)."""
import json, re, sys, time, unicodedata, urllib.request, xml.etree.ElementTree as ET
import yaml
R = "/home/paul_johannssen/Desktop/paper-reuse-runs"
XML = "/home/paul_johannssen/Desktop/open-neurodata-semantic-search-bench/evaluation/paper-reuse/blanking/papers"
cat = {l.split("\t")[0]: l.split("\t")[1] for l in open(f"{R}/judge2/catalogue.tsv") if l.startswith("ds")}
norm = lambda s: re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower())

def paper_authors(p):
    t = ET.parse(f"{XML}/{p}.xml"); out = set()
    for c in t.iter("contrib"):
        if c.get("contrib-type") != "author": continue
        s, g = c.find(".//surname"), c.find(".//given-names")
        if s is not None and s.text:
            out.add((norm(s.text), norm(g.text or "")[:1] if g is not None else ""))
    return out, ET.tostring(t.getroot(), encoding="unicode", method="text") + " ".join(
        e.get("{http://www.w3.org/1999/xlink}href", "") for e in t.iter())

def ds_authors(ds):
    q = "query($d:ID!,$t:String!){snapshot(datasetId:$d,tag:$t){description{Authors}}}"
    for i in range(4):
        try:
            b = json.dumps({"query": q, "variables": {"d": ds, "t": cat[ds]}}).encode()
            s = json.load(urllib.request.urlopen(urllib.request.Request("https://openneuro.org/crn/graphql", b, {"Content-Type": "application/json"}), timeout=60))
            return s["data"]["snapshot"]["description"].get("Authors") or []
        except Exception:
            time.sleep(2 * (i + 1))
    return None

def split_name(a):
    a = a.strip()
    if "," in a:
        last, first = a.split(",", 1)
    else:
        parts = a.split(); last, first = (parts[-1], " ".join(parts[:-1])) if parts else ("", "")
    return norm(last), norm(first)[:1]

rows = []
for line in open(f"{R}/rulestest3/sample.txt"):
    p = line.split("\t")[0]
    pa, text = paper_authors(p)
    cited = sorted({d for d in re.findall(r"ds\d{6}", text) if d in cat})
    import os; fp = f"{R}/rulestest2/{p}/final.yaml"; y = yaml.safe_load(open(fp if os.path.exists(fp) else f"{R}/rulestest2/{p}/final_r1.yaml")) or {}
    used = sorted({d for q in y.get("questions") or [] for d in q.get("used_accessions") or []})
    nq = (y.get("no_question") or "")
    own_said = bool(re.search(r"\bown\b|recruited|their (lab|institution)", nq, re.I))
    for d in cited:
        da = ds_authors(d)
        hits = sorted({f"{l}" for l, f in map(split_name, da or []) if l and any(l == s and (not f or not g or f == g) for s, g in pa)})
        rows.append({"paper": p, "dataset": d, "in_used": d in used, "n_questions": len(y.get("questions") or []),
                     "writer_says_own_somewhere": own_said, "dataset_authors_found": da is not None,
                     "overlap": hits})
json.dump(rows, open("overlap.json", "w"), indent=1)
papers = sorted({r["paper"] for r in rows})
print(f"{len(papers)} papers with cited catalogue datasets, {len(rows)} paper-dataset pairs")
print(f"dataset author lists missing: {sum(not r['dataset_authors_found'] for r in rows)}")
ov = [r for r in rows if r["overlap"]]
print(f"pairs with author overlap: {len(ov)}")
for r in rows:
    print(r["paper"], r["dataset"], "USED" if r["in_used"] else "-", "q=%d" % r["n_questions"],
          "own-in-reason" if r["writer_says_own_somewhere"] else "", "OVERLAP " + ",".join(r["overlap"]) if r["overlap"] else "")
