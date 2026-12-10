"""Apply the checking agent's list to a blanked paper. The agent never edits the text itself.

Usage: apply_check.py PMCID.blanked.txt passages.json out.txt

passages.json is the agent's output: a JSON list of passages, each quoted word for word from
the blanked text. Every occurrence of a passage found in the text becomes [DATASET]; a passage
that doesn't occur is ignored. Prints a JSON log line: each passage, how often it was replaced,
and the sha256 of the text before and after.
"""
import hashlib, json, sys

src, passages, out = sys.argv[1:4]
text = open(src).read()
before = hashlib.sha256(text.encode()).hexdigest()
log = []
for p in sorted(set(json.load(open(passages))), key=len, reverse=True):  # longest first
    n = text.count(p) if p.strip() else 0
    if n:
        text = text.replace(p, "[DATASET]")
    log.append({"passage": p, "replaced": n})
open(out, "w").write(text)
print(json.dumps({"source": src, "sha256_before": before,
                  "sha256_after": hashlib.sha256(text.encode()).hexdigest(),
                  "passages": log, "not_found": sum(1 for x in log if not x["replaced"])}))
