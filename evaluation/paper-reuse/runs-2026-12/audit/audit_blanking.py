"""Step 3: over-blanking audit of the 45 big2 papers. No model calls.

For each paper:
  text.txt     the paper, nothing blanked
  blanked.txt  after blank.py (rules: citations, links, DOIs, accessions, names, acronyms, institutions, authors)
  PMCID.checked.txt  after apply_check.py applied the two checkers' passages (what writer and reviewer read)

Outputs (in this folder):
  replacements.tsv   every replacement, its stage, category and 80 characters of context each side
  flags_vs_blanking.tsv  every v1 "invented" flag with the detail's terms and where they occur
  report.md          the numbers

Categories are assigned by fixed word lists and patterns below, not by a model. A checker passage is
  name    if it holds a name-like token (proper name, acronym, DOI, "et al.", initials, institution word)
  id      else if it holds an identifier or citation (URL, accession-like or subject ids, long numbers, [n] citations)
  else descriptive, split by what it holds:
    a  counts, devices or site details only (digits, manufacturer or scanner model)
    b  population, modality, task or group words only
    ab both
    other  neither (e.g. a phrase with no listed word)
Usage: python3 audit_blanking.py
"""
import json, os, random, re
from collections import Counter, defaultdict
from difflib import SequenceMatcher

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.dirname(HERE)
BIG = f"{RUNS}/big2"
PH = re.compile(r"\[(?:DATASET(?:-\d+)?|AUTHORS|INSTITUTION)\]")

DEVICE = re.compile(r"\b(siemens|philips|general electric|GE (?:healthcare|medical|signa|discovery)|nihon kohden|brain ?products|"
                    r"brainamp|biosemi|neuroscan|egi|geodesic|elekta|neuromag|megin|ctf|compumedics|g\.tec|ant neuro|bruker|"
                    r"prisma|trio|tim trio|skyra|verio|avanto|achieva|ingenia|discovery|signa|allegra|magnetom|actichamp|"
                    r"curry|natus|micromed|grass|blackrock|ripple|neuralynx|tdt|eyelink)\b", re.I)
SITE = re.compile(r"\b(universit\w*|institut\w*|hospital|cent(?:er|re)|college|clinic|laborator\w*|ethics committee|"
                  r"school of|department|faculty)\b", re.I)
NEED = re.compile(
    r"\b(healthy|controls?|patients?|adults?|child(?:ren)?|adolescents?|older|young(?:er)?|elderly|infants?|neonat\w*|"
    r"males?|females?|wom[ae]n|m[ae]n|speaking|native|bilinguals?|monolinguals?|diseases?|disorders?|dementia|"
    r"alzheimer\w*|frontotemporal|schizophreni\w*|psychos\w*|bipolar|depress\w*|adhd|attention-deficit|hyperactivity|"
    r"autis\w*|asd|epilep\w*|seizures?|parkinson\w*|stroke|tumou?rs?|glioma\w*|cancer|mci|impairment|diagnos\w*|"
    r"medicat\w*|unmedicated|drug-naive|typical\w*|resting|rest|task\w*|fmri|mri|eeg|meg|ieeg|ecog|seeg|pet|dti|dwi|"
    r"diffusion|t1\w*|t2\w*|flair|bold|structural|functional|anatomical|multi-echo|movies?|films?|watching|listening|"
    r"stor(?:y|ies)|narratives?|music\w*|images?|stimul\w*|visual|auditory|motor|memory|n-back|attention|sleep|"
    r"anesthe\w*|anaesthe\w*|sedation|propofol|lsd|psilocybin|eyes|longitudinal|sessions?|scans?|recordings?|"
    r"cohorts?|groups?|volunteers?|smokers?|athletes?|twins?|bilingual\w*|reading|dyslexi\w*|ad|ftd|hc|cn|sz|mdd|"
    r"german|english|spanish|chinese|dutch|french|italian|japanese|korean|american|british|european)\b", re.I)
NAME_EXTRA = re.compile(r"https?://|www\.|doi|10\.\d{4,}/|\bet al\b|\b[A-Z]\.[A-Z]\.", re.I)
ID = re.compile(r"[\w-]+\.(?:org|edu|com|net|gov|il|de|uk|html?)\b|/|\b[a-z]+[-_]?\d+\w*|\b\d{5,}\b|"
                r"\[\s*\d+(?:\s*[,–-]\s*\d+)*\s*\]|^\s*\d+\s*[–-]\s*\d+\s*$|\[DATASET|[a-z]\d{2,}$|\b\w+-\w+\d|\b\d{4}\b\)?$")
COMMON_CAPS = {"the", "a", "an", "in", "we", "this", "these", "our", "data", "all", "for", "from", "of", "and", "with",
               "first", "second", "each", "both", "using", "table", "figure", "fig", "participants", "subjects"}


def has_name(p):
    if NAME_EXTRA.search(p) or SITE.search(p):
        return True
    words = re.findall(r"[A-Za-z][\w'-]*", p)
    for i, w in enumerate(words):
        if NEED.fullmatch(w) or DEVICE.fullmatch(w):
            continue
        if re.fullmatch(r"[A-Z]{2,}\d*s?|[A-Z]+\d+\w*|[a-z]+[A-Z]\w*|[A-Z][a-z]+[A-Z]\w*", w):  # acronym, CamelCase
            return True
        if w[0].isupper() and w.lower() not in COMMON_CAPS and (i > 0 or len(words) <= 3):
            return True
    return False


def category(p):
    if has_name(p):
        return "name"
    if ID.search(p):
        return "id"
    a = bool(re.search(r"\d", p) or DEVICE.search(p))
    b = bool(NEED.search(p))
    return {(True, True): "ab", (True, False): "a", (False, True): "b", (False, False): "other"}[(a, b)]


def ctx(text, i, j, w=80):
    return text[max(0, i - w):i].replace("\n", " ").replace("\t", " "), text[j:j + w].replace("\n", " ").replace("\t", " ")


def blank_py_replacements(orig, blanked):
    """Replacements blank.py made: aligned word runs where the blanked side holds a placeholder."""
    a, b = orig.split(), blanked.split()
    out = []
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "replace" and any(PH.search(x) for x in b[j1:j2]) and i2 - i1 <= 40:
            out.append((" ".join(a[i1:i2]), " ".join(b[j1:j2])))
    return out


def load_review(path, log):
    s = open(path, encoding="utf-8").read()
    s = s[s.find("{"):s.rfind("}") + 1]
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        pass
    # lenient repair: drop a stray "}" closing an object too early (the one known case); logged
    t = re.sub(r'"\]\},(\s*"identifying")', r'"],\1', s)
    d = json.loads(t)
    log.append(f"{path}: repaired stray '}}' before \"identifying\"")
    return d


STOP = set("""the a an and or of in on at to for with from by as is are was were be been that this these those it its
their there which what when not only also than then into over under such any some more most less very each both other
paper dataset data authors chosen used state states stated never says said criterion criteria selection requirement
requirement need needs needed relevant partially_if relevant_if sentence describes describe property choosing chose
applied after already analysis study""".split())


def terms(flag):
    quoted = re.findall(r"[\"'‘“]([^\"'’”]{3,80})[\"'’”]", flag)
    src = quoted[0] if quoted else flag.split(":")[0]
    ws = [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z-]{3,}|\d+(?:[.,–-]\d+)*", src)]
    return src, [w for w in ws if w not in STOP][:6]


def found(term, text):
    return re.search(r"(?<![A-Za-z])" + re.escape(term) + r"(?![A-Za-z])", text, re.I) is not None


def main():
    rows = [l.split() for l in open(f"{BIG}/sample.txt") if l.strip()]
    rep, flags, repairs = [], [], []
    per_paper = {}
    for p, kind in rows:
        d = f"{BIG}/{p}"
        orig = open(f"{d}/text.txt", encoding="utf-8").read()
        blanked = open(f"{d}/blanked.txt", encoding="utf-8").read()
        checked = open(f"{d}/{p}.checked.txt", encoding="utf-8").read()
        for o, b in blank_py_replacements(orig, blanked):
            i = orig.find(o)
            l, r = ctx(orig, i, i + len(o)) if i >= 0 else ("", "")
            rep.append([p, "blank.py", o, b, "name/id (rule)", l, r])
        log = json.load(open(f"{d}/apply_log.json"))
        desc = Counter()
        for x in log["passages"]:
            if not x["replaced"]:
                continue
            c = category(x["passage"])
            desc[c] += x["replaced"]
            i = blanked.find(x["passage"])
            l, r = ctx(blanked, i, i + len(x["passage"])) if i >= 0 else ("", "")
            rep.append([p, "checker", x["passage"], x["replacement"], c, l, r, x["replaced"]])
        rev = load_review(f"{d}/review.raw", repairs)
        nq = ninv = 0
        for run in ("run1", "run2"):
            for q in rev.get(run) or []:
                nq += 1
                ninv += bool(q.get("invented"))
                for f in q.get("invented") or []:
                    src, ts = terms(f)
                    where = {t: ("checked" if found(t, checked) else "blanked_only" if found(t, blanked)
                                 else "original_only" if found(t, orig) else "nowhere") for t in ts}
                    flags.append({"pmcid": p, "run": run, "flag": f, "detail": src, "terms": where})
        per_paper[p] = {"kind": kind, "desc_replacements": sum(v for k, v in desc.items() if k not in ("name", "id")),
                        "by_cat": dict(desc), "questions": nq, "invented": ninv}
    return rep, flags, repairs, per_paper


def spearman(x, y):
    def rank(v):
        s = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
        while i < len(s):
            j = i
            while j + 1 < len(s) and v[s[j + 1]] == v[s[i]]:
                j += 1
            for k in range(i, j + 1):
                r[s[k]] = (i + j) / 2
            i = j + 1
        return r
    rx, ry = rank(x), rank(y); n = len(x); mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    return num / (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** .5


if __name__ == "__main__":
    rep, flags, repairs, per_paper = main()
    with open(f"{HERE}/replacements.tsv", "w", encoding="utf-8") as f:
        f.write("pmcid\tstage\toriginal\treplacement\tcategory\tleft\tright\ttimes\n")
        for r in rep:
            f.write("\t".join(str(x) for x in r + ([""] if len(r) == 7 else [])) + "\n")
    with open(f"{HERE}/flags_vs_blanking.tsv", "w", encoding="utf-8") as f:
        f.write("pmcid\trun\tdetail\tterms\tflag\n")
        for x in flags:
            f.write(f"{x['pmcid']}\t{x['run']}\t{x['detail']}\t{json.dumps(x['terms'])}\t{x['flag']}\n")
    json.dump({"per_paper": per_paper, "repairs": repairs}, open(f"{HERE}/audit.json", "w"), indent=1)
    # numbers for the report
    chk = [r for r in rep if r[1] == "checker"]
    cat_pass = Counter(r[4] for r in chk)
    cat_times = Counter()
    for r in chk:
        cat_times[r[4]] += r[7]
    nflag = len(flags)
    hidden_any = [x for x in flags if "blanked_only" in x["terms"].values()]
    hidden_all = [x for x in hidden_any if all(v in ("blanked_only", "nowhere") for v in x["terms"].values())
                  and "checked" not in x["terms"].values()]
    visible = [x for x in flags if x["terms"] and all(v == "checked" for v in x["terms"].values())]
    papers = [p for p, v in per_paper.items() if v["questions"]]
    rho = spearman([per_paper[p]["desc_replacements"] for p in papers],
                   [per_paper[p]["invented"] / per_paper[p]["questions"] for p in papers])
    print(json.dumps({"blank.py replacements": sum(1 for r in rep if r[1] == "blank.py"),
                      "checker passages applied": len(chk), "checker passages by category": cat_pass,
                      "checker replacements by category": cat_times, "flags": nflag,
                      "flags with a term only in blanked text": len(hidden_any),
                      "flags whose found terms are all hidden": len(hidden_all),
                      "flags whose terms are all visible in checked text": len(visible),
                      "flags with no terms": sum(1 for x in flags if not x["terms"]),
                      "papers with questions": len(papers), "spearman desc vs invented share": round(rho, 3),
                      "json repairs": repairs}, indent=1, default=dict))
