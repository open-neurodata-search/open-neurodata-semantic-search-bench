"""Blank the OpenNeuro datasets a paper reused, before any agent reads the paper.

Usage: blank.py papers_dir meta.sqlite out_dir

papers_dir holds <PMCID>.xml from fetch_papers.py (Europe PMC JATS). meta.sqlite is the metadata
table (METADATA_TABLE.md). For each paper writes:
    out_dir/<PMCID>.text.txt     the paper as plain text, nothing blanked
    out_dir/<PMCID>.blanked.txt  the same text with the reused datasets blanked
and out_dir/blank_log.jsonl, one line per paper: the datasets found, what each rule replaced,
what was skipped and why, and the sha256 of both texts.

The text is the title, abstract, body and back matter. The byline and affiliations are left
out: they say who reused the data, not which data. The blanked text also leaves out the
reference list: it names data papers and lab authors and isn't needed to write the need.

Each reused dataset gets its own placeholder, [DATASET-1], [DATASET-2], ..., numbered in the
order the paper first names them; blank_log.jsonl keeps which number is which dataset, so the
question writer can say which dataset it means without seeing it.

Rules, in this order (PROTOCOL.md, Blanking):
- citation: an in-text citation of a reference that carries an accession number, an OpenNeuro
  or OpenfMRI link, an OpenNeuro DOI or a DOI from the dataset's own description becomes
  [DATASET-n].
- link, doi, accession: OpenNeuro/OpenfMRI dataset links, OpenNeuro DOIs, the DOIs from the
  dataset's description, and accession numbers with or without a version, become [DATASET-n].
- name: the dataset's Name, also without a leading "The" or a trailing "dataset"/"study", and
  the acronym it gives in parentheses, become [DATASET-n] where the paper uses them as a name:
  every word of four or more letters capitalised, or a digit, an inner capital or an
  underscore in the match. "Forrest Gump" and "MyConnectome" go; "visual object recognition"
  in running text stays.
- acronym: an acronym the paper puts in parentheses right after a blanked dataset
  ("[DATASET-1] (LEMON)") becomes [DATASET-n] everywhere.
- institution: every InstitutionName value in the dataset's files, as a whole phrase,
  becomes [INSTITUTION].
- authors: each name in the dataset's Authors, as a full name ("Jane Smith", "J. Smith",
  "Smith J", "Smith, Jane") or in citation form ("Smith et al.", "Smith and Jones"), becomes
  [AUTHORS]. A bare surname stays.
Phrases match with any whitespace between words and case ignored. Nothing else is changed.
"""
import hashlib, json, os, re, sqlite3, sys
import xml.etree.ElementTree as ET
from collections import Counter

XLINK = "{http://www.w3.org/1999/xlink}href"
BLOCK = {"p", "title", "article-title", "caption", "ref", "list-item", "tr", "sec",
         "abstract", "table-wrap", "fig", "disp-quote", "def-item", "statement", "boxed-text",
         "trans-abstract", "supplementary-material", "fn", "ack", "app"}
CELL = {"td", "th"}
CITATION = {"element-citation", "mixed-citation", "citation", "person-group", "name", "string-name"}

ACC = re.compile(r"\bds\d{6}(?:(?::|\.v|_v|\s+v(?:ersion)?\s*)\d+(?:\.\d+)+)?\b", re.I)
LINK = re.compile(r"(?:https?://)?(?:www\.)?(?:openneuro|openfmri)\.org/\S*?ds\d{6}[^\s)\]>,;]*", re.I)
NEURO_DOI = re.compile(r"(?:(?:https?://)?(?:dx\.)?doi\.org/|doi:\s*)?10\.18112/openneuro\.ds\d{6}"
                       r"(?:\.v\d+(?:\.\d+)*)?", re.I)
ID_IN = re.compile(r"(?:\bds|openneuro\.ds)(\d{6})", re.I)
DOI_IN = re.compile(r"10\.\d{4,9}/[^\s\"<>,;]+")
JUNK = {"", "n/a", "na", "none", "unknown", "not available", "untitled", "null", "-"}
DEGREES = re.compile(r"\b(?:Dr|Prof|PhD|Ph\.D|MD|M\.D|MSc|BSc|MA|BA)\b\.?", re.I)
PARTICLES = {"van", "von", "de", "der", "den", "da", "di", "del", "della", "le", "la", "ten", "ter", "du"}


def local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def flat(el):
    """All text of an element, with link targets, on one line."""
    parts = [t for t in el.itertext()] + [e.get(XLINK) or "" for e in el.iter()]
    return " ".join(" ".join(parts).split())


def clean_doi(d):
    return d.rstrip(".)]}").lower()


# ---------- the datasets and what identifies them ----------

def dataset_facts(db, ds):
    """Name, authors, institutions and description DOIs of one dataset, from the table."""
    rows = db.execute("select field, value from meta where dataset=? and path='dataset_description.json'",
                      (ds,)).fetchall()
    desc = {}
    for f, v in rows:
        desc.setdefault(f, v)
    inst = sorted({v for (v,) in db.execute(
        "select distinct value from meta where dataset=? and field='InstitutionName'", (ds,))})
    authors = desc.get("Authors", "")
    try:
        authors = json.loads(authors)
    except (ValueError, TypeError):
        authors = [a for a in re.split(r";|,(?!\s*[A-Z]\.?(?:\s|,|$))", authors or "")]
    if isinstance(authors, str):
        authors = [authors]
    dois = set()
    for f in ("DatasetDOI", "ReferencesAndLinks", "HowToAcknowledge"):
        for d in DOI_IN.findall(desc.get(f, "") or ""):
            dois.add(clean_doi(d))
    return {"name": (desc.get("Name") or "").strip(), "authors": [str(a) for a in authors if a],
            "institutions": inst, "dois": sorted(d for d in dois if "openneuro" not in d),
            "in_table": bool(rows) or bool(inst)}


def phrase(text):
    """A regex for a whole phrase: any whitespace between words, no word character around it."""
    words = text.split()
    return r"(?<!\w)" + r"\s+".join(re.escape(w) for w in words) + r"(?!\w)"


NAME_END = re.compile(r"\s+(?:dataset|data\s+set|data|study|database|cohort)$", re.I)


def name_variants(name):
    """The name as given, without a leading 'The' or a trailing 'dataset'/'study', and the
    acronym it gives in parentheses: "The Midnight Scan Club (MSC) dataset" -> "The Midnight
    Scan Club (MSC) dataset", "Midnight Scan Club", "MSC"."""
    out = {name}
    acr = re.findall(r"\(([^()]{2,20})\)", name)
    base = re.sub(r"\s*\([^()]*\)\s*", " ", name).strip()
    base = NAME_END.sub("", re.sub(r"^the\s+", "", base, flags=re.I)).strip()
    out |= {base, *acr}
    return {v for v in out if v.lower() not in JUNK and len(re.sub(r"\W", "", v)) >= 2}


def used_as_name(m):
    """A match counts only where the paper uses it as a name: every word of four or more
    letters capitalised, or a digit, an inner capital or an underscore in it.
    'Forrest Gump', 'MyConnectome', 'AOMIC-PIOP1' count; 'visual object recognition' doesn't."""
    if re.search(r"\d|_|\w[A-Z]", m):
        return True
    long = [w for w in re.findall(r"[^\W\d_]+", m) if len(w) >= 4]
    return bool(long) and all(w[0].isupper() for w in long) or (not long and m.isupper())


def author_patterns(a):
    """Regexes for one author: full names and citation forms; None if it isn't a person's name."""
    a = DEGREES.sub(" ", re.sub(r"\(.*?\)|<.*?>|\S+@\S+", " ", a))
    a = " ".join(a.replace(",", " , ").split()).strip(" ,")
    if "," in a:  # "Smith, Jane" / "Smith, J."
        last, given = [p.strip() for p in a.split(",", 1)]
        given = given.replace(",", " ").split()
        last = last.split()
    else:
        toks = a.split()
        i = len(toks) - 1
        while i > 1 and toks[i - 1].lower() in PARTICLES:
            i -= 1
        given, last = toks[:i], toks[i:]
    if not last or not given or len(re.sub(r"\W", "", "".join(last))) < 2:
        return None
    sur = r"\s+".join(f"(?i:{re.escape(w)})" if w.lower() in PARTICLES else re.escape(w) for w in last)
    initials = [g[0] for g in given if g[0].isalpha()]
    if not initials:
        return None
    full = r"\s+".join(re.escape(g) for g in given)
    first = re.escape(given[0])
    ini = r"\.?\s*".join(re.escape(i) for i in initials) + r"\.?"
    ini1 = re.escape(initials[0]) + r"\.?(?:\s*[A-Z]\.?)*"
    giv = rf"(?:{full}|{first}(?:\s+[A-Z]\.?)*|{ini1}|{ini})"
    other = r"[A-Z][\w'’-]+"
    return [
        rf"(?<!\w){giv}\s+{sur}(?!\w)",                      # Jane Smith, J. Smith, J.M. Smith
        rf"(?<!\w){sur},?\s+{giv}(?![a-z])",                 # Smith J, Smith, Jane, Smith JM
        rf"(?<!\w){sur}\s+et\s+al\.?",                       # Smith et al.
        rf"(?<!\w){sur}\s+(?:and|&)\s+{other}",              # Smith and Jones
        rf"(?<!\w){other}\s+(?:and|&)\s+{sur}(?!\w)",        # Jones and Smith
    ]


# ---------- the paper as text ----------

def flat_ws(s):
    return s.replace("\n", " ") if s else s


def render(el, blanked, out):
    """blanked: None for the plain text, else {reference id: placeholder} for the blanked text."""
    tag = local(el.tag)
    rids = [r for r in (el.get("rid") or "").split() if blanked and r in blanked]
    if tag == "xref" and el.get("ref-type") == "bibr" and rids:
        out.append(", ".join(dict.fromkeys(blanked[r] for r in rids)))
    elif tag == "ref-list" and blanked is not None:
        pass  # the blanked text leaves the reference list out
    else:
        if el.text:
            out.append(flat_ws(el.text))
        for c in el:
            render(c, blanked, out)
            if tag in CITATION:  # the parts of a reference are separate elements
                out.append(" ")
            if c.tail:
                out.append(flat_ws(c.tail))
        href = el.get(XLINK) if tag in ("ext-link", "uri", "self-uri") else None
        if href and href not in "".join(el.itertext()):
            out.append(f" ({href})")
    if tag in BLOCK:
        out.append("\n\n")
    elif tag in CELL:
        out.append(" | ")
    elif tag == "label":
        out.append(" ")


def paper_text(root, blanked):
    parts = []
    front = root.find(".//front/article-meta")
    for path in ("title-group/article-title", "abstract", "trans-abstract"):
        for el in (front.findall(path) if front is not None else []):
            render(el, blanked, parts)
    for path in ("body", "back", "floats-group"):
        for el in root.findall(path):
            render(el, blanked, parts)
    text = "".join(parts)
    text = re.sub(r"[ \t ]+", " ", text)
    text = re.sub(r" ([,.;:)])", r"\1", text)
    text = re.sub(r" *\n *", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


# ---------- blanking ----------

def sub(rx, token, text, counts, rule, flags=re.I):
    if isinstance(rx, str):
        rx = re.compile(rx, flags)
    text, n = rx.subn(token, text)
    counts[rule] += n
    return text


def blank_paper(xml, db):
    root = ET.fromstring(xml)
    raw = xml.decode("utf-8", "replace")
    first = {}
    for m in ID_IN.finditer(raw):
        first.setdefault("ds" + m.group(1), m.start())
    found = sorted(first, key=first.get)  # numbered in order of first appearance
    num = {ds: i + 1 for i, ds in enumerate(found)}
    tok = lambda ds: f"[DATASET-{num[ds]}]"
    facts = {ds: dataset_facts(db, ds) for ds in found}
    doi_ds = {d: ds for ds, f in facts.items() for d in f["dois"]}

    def ds_of(t):
        """The dataset a piece of text points to: its accession number, else a description DOI."""
        m = ID_IN.search(t)
        if m:
            return "ds" + m.group(1)
        for d in DOI_IN.findall(t):
            if clean_doi(d) in doi_ds:
                return doi_ds[clean_doi(d)]
        return None

    # reference entries that point to a reused dataset: their in-text citations are blanked
    blanked = {}
    for ref in root.iter():
        if local(ref.tag) == "ref" and ref.get("id"):
            ds = ds_of(flat(ref))
            if ds in num:
                blanked[ref.get("id")] = tok(ds)

    text = paper_text(root, None)
    out = paper_text(root, blanked)
    counts = Counter()
    counts["citation"] = len(blanked)
    def by_id(m):
        # an id that only forms when the text is rendered (e.g. "DS0508<break/>28") is left alone
        ds = ds_of(m.group(0))
        return tok(ds) if ds in num else m.group(0)
    out = sub(LINK, by_id, out, counts, "link")
    out = sub(NEURO_DOI, by_id, out, counts, "doi")
    for d in sorted(doi_ds, key=len, reverse=True):
        out = sub(r"(?:(?:https?://)?(?:dx\.)?doi\.org/|doi:\s*)?" + re.escape(d), tok(doi_ds[d]),
                  out, counts, "doi")
    out = sub(ACC, by_id, out, counts, "accession")

    skipped = []
    names = sorted({(v, ds) for ds, f in facts.items() if f["name"] for v in name_variants(f["name"])},
                   key=lambda x: (-len(x[0]), x))
    for name, ds in names:
        kept = Counter()
        def repl(m, t=tok(ds)):
            if used_as_name(m.group(0)):
                counts["name"] += 1
                return t
            kept[m.group(0)] += 1
            return m.group(0)
        out = re.sub(phrase(name), repl, out, flags=re.I)
        for k, n in kept.items():
            skipped.append({"rule": "name", "value": k, "times": n, "why": "not used as a name"})

    # an acronym the paper gives right after a blanked dataset: "[DATASET-1] (LEMON)"
    acrs = {}
    for n, acr in re.findall(r"\[DATASET-(\d+)\]\)?\s*\(([A-Z][A-Za-z0-9-]*[A-Z0-9][A-Za-z0-9-]*)\)", out):
        if sum(ch.isupper() for ch in acr) >= 2:
            acrs.setdefault(acr, n)
    for acr, n in sorted(acrs.items()):
        out = sub(r"(?<!\w)" + re.escape(acr) + r"(?!\w)", f"[DATASET-{n}]", out, counts, "acronym", flags=0)

    insts = sorted({i for f in facts.values() for i in f["institutions"]}, key=len, reverse=True)
    for inst in insts:
        if inst.strip().lower() in JUNK or len(re.sub(r"\W", "", inst)) < 3:
            skipped.append({"rule": "institution", "value": inst, "why": "empty or under 3 letters"})
            continue
        out = sub(phrase(inst), "[INSTITUTION]", out, counts, "institution")

    for a in sorted({a for f in facts.values() for a in f["authors"]}):
        pats = author_patterns(a)
        if pats is None:
            skipped.append({"rule": "authors", "value": a, "why": "not a given name and a surname"})
            continue
        for p in pats:
            out = sub(p, "[AUTHORS]", out, counts, "authors", flags=0)
    out = re.sub(r"\[AUTHORS\](?:(?:\s*(?:,|;|and|&)\s*)\[AUTHORS\])+", "[AUTHORS]", out)

    return text, out, {
        "datasets": found,
        "placeholders": {tok(ds): ds for ds in found},
        "not_in_table": [ds for ds in found if not facts[ds]["in_table"]],
        "replaced": dict(counts),
        "skipped": skipped,
        "facts": facts,
    }


def main():
    papers, table, out = sys.argv[1:4]
    db = sqlite3.connect(table)
    os.makedirs(out, exist_ok=True)
    sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
    with open(os.path.join(out, "blank_log.jsonl"), "w") as log:
        for fn in sorted(f for f in os.listdir(papers) if f.endswith(".xml")):
            pmcid = fn[:-4]
            xml = open(os.path.join(papers, fn), "rb").read()
            try:
                text, blanked, info = blank_paper(xml, db)
            except ET.ParseError as e:
                log.write(json.dumps({"pmcid": pmcid, "error": str(e)}) + "\n")
                continue
            open(os.path.join(out, pmcid + ".text.txt"), "w").write(text)
            open(os.path.join(out, pmcid + ".blanked.txt"), "w").write(blanked)
            info = {"pmcid": pmcid, "xml_sha256": hashlib.sha256(xml).hexdigest(),
                    "text_sha256": sha(text), "blanked_sha256": sha(blanked), **info}
            log.write(json.dumps(info) + "\n")
            print(pmcid, info["datasets"], info["replaced"], flush=True)


main()
