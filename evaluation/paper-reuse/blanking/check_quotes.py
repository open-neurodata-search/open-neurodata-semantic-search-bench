"""Check the question writer's quotes against the blanked paper and fill `used`.

Usage: check_quotes.py PMCID.blanked.txt questions.yaml blank_log.jsonl out.yaml

questions.yaml is what the writer returns:

    questions:
      - sentence: ...
        relevant_if: ...
        partially_if: ...
        used: ["[DATASET-1]"]
        evidence: ["quote naming [DATASET-1]", "quote showing the analysis"]
        why_this_need: ...
    no_question: reason          # instead of, or as well as, questions

A quote counts if it occurs in the blanked text after both are normalised:
Unicode NFKC, one form for quote marks and dashes, whitespace collapsed. An
ellipsis ("...") in a quote splits it into parts that must occur in order.
A placeholder stays in `used` only if a found quote names it; a question with
an unfound quote or with no placeholder left is dropped. Kept questions get
`used_accessions` from the blank log. A placeholder the checking agents added
(a dataset with no accession number in the paper, see apply_check.py) is kept
and listed in `used_without_accession`; it takes no part in the known-item check.
Prints a JSON report to stdout; a dropped question's reasons go back to the
writer once (PROTOCOL.md, Questions).
"""
import json
import re
import sys
import unicodedata

import yaml

QUOTES = {"‘": "'", "’": "'", "‚": "'", "‛": "'",
          "“": '"', "”": '"', "„": '"', "‟": '"',
          "′": "'", "″": '"'}
DASHES = dict.fromkeys(map(ord, "‐‑‒–—―−"), "-")
PLACEHOLDER = re.compile(r"\[DATASET-\d+\]")


def norm(text):
    text = unicodedata.normalize("NFKC", text)
    text = text.translate(str.maketrans(QUOTES)).translate(DASHES)
    text = text.replace("…", "...")
    return re.sub(r"\s+", " ", text).strip()


def found(quote, text):
    """True if the quote's parts (split at '...') occur in order in text."""
    pos = 0
    for part in [p.strip(" .") for p in norm(quote).split("...")]:
        if not part:
            continue
        i = text.find(part, pos)
        if i < 0:
            return False
        pos = i + len(part)
    return True


def main(blanked_path, questions_path, log_path, out_path):
    text = norm(open(blanked_path, encoding="utf-8").read())
    pmcid = blanked_path.rsplit("/", 1)[-1].split(".")[0]
    placeholders = {}
    for line in open(log_path, encoding="utf-8"):
        entry = json.loads(line)
        if entry["pmcid"] == pmcid:
            placeholders = entry.get("placeholders", {})
    doc = yaml.safe_load(open(questions_path, encoding="utf-8")) or {}
    kept, report = [], []
    for i, q in enumerate(doc.get("questions") or []):
        quotes = q.get("evidence") or []
        missing = [x for x in quotes if not found(x, text)]
        named = {p for x in quotes if x not in missing for p in PLACEHOLDER.findall(x)}
        used = [p for p in q.get("used") or [] if p in named]
        dropped_used = [p for p in q.get("used") or [] if p not in named]
        unknown = [p for p in used if p not in placeholders and p not in text]
        ok = bool(quotes) and not missing and bool(used) and not unknown
        report.append({"question": i, "kept": ok, "quotes": len(quotes),
                       "quotes_not_found": missing, "used_without_quote": dropped_used,
                       "unknown_placeholders": unknown})
        if ok:
            q = dict(q, used=used, used_accessions=[placeholders[p] for p in used if p in placeholders],
                     used_without_accession=[p for p in used if p not in placeholders])
            kept.append(q)
    out = {"pmcid": pmcid, "questions": kept}
    if doc.get("no_question"):
        out["no_question"] = doc["no_question"]
    with open(out_path, "w", encoding="utf-8") as f:
        yaml.safe_dump(out, f, allow_unicode=True, sort_keys=False, width=100)
    print(json.dumps({"pmcid": pmcid, "written": len(doc.get("questions") or []),
                      "kept": len(kept), "details": report}, ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
