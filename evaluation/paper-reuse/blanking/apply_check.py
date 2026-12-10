"""Apply the checking agents' lists to a blanked paper. The agents never edit the text themselves.

Usage: apply_check.py PMCID.blanked.txt out.txt passages.json [passages.json ...]

Each passages.json is one agent's output: {"guesses": {...}, "passages": [...]}, or the
list alone. Each item is either a passage (a string quoted word for word from the blanked
text) or {"text": passage, "placeholder": "[DATASET-n]", "[AUTHORS]", "[INSTITUTION]" or
null}. The lists are merged. Every occurrence of a passage becomes its placeholder; it
becomes [DATASET] where no placeholder was given, the given one is not of those forms, or
the lists disagree. Longest passages are replaced first; a passage
that doesn't occur is ignored and counted. Prints a JSON log line: each passage, its
replacement, how often it was replaced, and the sha256 of the text before and after.
"""
import hashlib
import json
import re
import sys

PLACEHOLDER = re.compile(r"\[DATASET-\d+\]|\[AUTHORS\]|\[INSTITUTION\]")

if len(sys.argv) < 4:
    sys.exit(__doc__)
src, out, lists = sys.argv[1], sys.argv[2], sys.argv[3:]
text = open(src, encoding="utf-8").read()
before = hashlib.sha256(text.encode()).hexdigest()

given = {}  # passage -> set of placeholders the agents gave (None for none)
for path in lists:
    data = json.load(open(path, encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("passages") or []
    for item in data:
        passage, ph = (item, None) if isinstance(item, str) else (item.get("text", ""), item.get("placeholder"))
        if not isinstance(ph, str) or not PLACEHOLDER.fullmatch(ph):
            ph = None
        given.setdefault(passage, set()).add(ph)

log = []
for passage in sorted(given, key=len, reverse=True):  # longest first
    phs = given[passage]
    token = next(iter(phs)) if len(phs) == 1 and None not in phs else "[DATASET]"
    n = text.count(passage) if passage.strip() else 0
    if n:
        text = text.replace(passage, token)
    log.append({"passage": passage, "replacement": token, "replaced": n})

open(out, "w", encoding="utf-8").write(text)
print(json.dumps({"source": src, "sha256_before": before,
                  "sha256_after": hashlib.sha256(text.encode()).hexdigest(),
                  "passages": log, "not_found": sum(1 for x in log if not x["replaced"])},
                 ensure_ascii=False))
