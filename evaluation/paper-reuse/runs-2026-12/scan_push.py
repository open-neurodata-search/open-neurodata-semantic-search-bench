"""Scan the added lines of every unpushed commit (git log -p @{u}..HEAD) for accession numbers, PMC IDs,
names of used or drawn datasets, and six-word overlaps with question or condition text. Run from the repo.
Allowed PMC IDs (already public development papers) are listed with --allow-pmc; accessions already public
and used by no question with --allow-acc (refused for a used one). Local only."""
import glob, json, os, re, subprocess, sys, yaml
L = os.path.dirname(os.path.abspath(__file__))
def opt(name):
    """Values after a flag, up to the next flag."""
    if name not in sys.argv:
        return set()
    out = []
    for a in sys.argv[sys.argv.index(name) + 1:]:
        if a.startswith("--"):
            break
        out.append(a)
    return set(out)
allow = opt("--allow-pmc")
allow_acc = opt("--allow-acc")  # accessions already public and not used by any question
d = subprocess.run(["git", "log", "-p", "--no-color", "@{u}..HEAD"], capture_output=True, text=True).stdout
added = "\n".join(l[1:] for l in d.splitlines() if l.startswith("+") and not l.startswith("+++"))
used, texts = set(), []
for f in glob.glob(f"{L}/**/*.yaml", recursive=True):
    try: y = yaml.safe_load(open(f))
    except Exception: continue
    if not isinstance(y, dict): continue
    for q in y.get("questions") or []:
        if not isinstance(q, dict): continue
        used |= set(q.get("used_accessions") or [])
        texts += [q["sentence"]] if q.get("sentence") else []
        texts += [c["text"] for c in q.get("conditions") or [] if isinstance(c, dict) and c.get("text")]
for f in glob.glob(f"{L}/judge*/datasets.tsv") + glob.glob(f"{L}/judge*/draw.tsv") + glob.glob(f"{L}/judge*/used_datasets.txt"):
    used |= set(re.findall(r"ds\d{6}", open(f).read()))
descs = json.load(open(f"{L}/judge2/descs.json"))
low = added.lower(); bad = []
if allow_acc & used:
    sys.exit(f"refused: --allow-acc names datasets a question used: {sorted(allow_acc & used)}")
bad += [("accession", a) for a in sorted(set(re.findall(r"ds\d{6}", added)) - allow_acc)]
bad += [("pmc", a) for a in sorted(set(re.findall(r"PMC\d{5,}", added)) - allow)]
for ds in used:
    n = ((descs.get(ds) or {}).get("name") or "").strip()
    if len(n) >= 6 and n.lower() in low: bad.append(("name", f"{ds} {n}"))
    for tok in re.findall(r"[A-Za-z][A-Za-z0-9\-]{4,}", n):
        if re.search(r"[A-Z]{2,}|\d", tok) and re.search(r"(?<![A-Za-z0-9])" + re.escape(tok) + r"(?![A-Za-z0-9])", added):
            bad.append(("name token", f"{ds} {tok}"))
w = lambda t: re.findall(r"[a-z0-9\-]+", t.lower())
aw = w(added); grams = {tuple(aw[i:i + 6]) for i in range(len(aw) - 5)}
bad += [("text", " ".join(g)) for t in texts for g in {tuple(w(t)[i:i + 6]) for i in range(len(w(t)) - 5)} if g in grams]
print(f"{len(added.splitlines())} added lines, {len(used)} datasets, {len(texts)} texts")
for b in sorted(set(bad)): print("HIT", *b)
sys.exit(1 if bad else 0)
