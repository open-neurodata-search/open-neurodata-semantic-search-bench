"""Apply the checking agents' lists to a blanked paper. The agents never edit the text themselves.

Usage: apply_check.py PMCID.blanked.txt out.txt passages.json [passages.json ...]

Each passages.json is one agent's output: {"guesses": {...}, "passages": [...]}, or the
list alone. Each item is either a passage (a string quoted word for word from the blanked
text) or {"text": passage, "placeholder": P, "blank": part}, where P is
  - "[DATASET-n]", "[AUTHORS]" or "[INSTITUTION]": what the passage gives away;
  - "NEW-k": a reused dataset the code did not number (it has no accession number in the
    paper), labelled by the agent; one label per such dataset;
  - null: the agent can't tell.
and part, if given, is the shortest piece of the passage that gives the dataset away (a name, number,
device, site); only that piece is replaced, in every occurrence of the passage, so words that say what
the data is (diagnosis, population, modality, task) stay readable. A part that is not in its passage
counts as none. If any agent gives a passage without a part, the whole passage is replaced.
The lists are merged. NEW labels of different agents that share a passage are taken as the
same dataset, and each such dataset gets the next free number, [DATASET-n], in the order the
text first names it. Every occurrence of a passage then becomes the one placeholder the agents
gave it, or [DATASET] where they gave none or disagree. Longest passages are replaced first;
a passage that doesn't occur is ignored and counted. Prints a JSON log line: each passage, its
replacement, how often it was replaced, the new numbers with their passages, and the sha256 of
the text before and after.
"""
import hashlib
import json
import re
import sys

PLACEHOLDER = re.compile(r"\[DATASET-\d+\]|\[AUTHORS\]|\[INSTITUTION\]")
NEW = re.compile(r"NEW-\d+")

if len(sys.argv) < 4:
    sys.exit(__doc__)
src, out, lists = sys.argv[1], sys.argv[2], sys.argv[3:]
text = open(src, encoding="utf-8").read()
before = hashlib.sha256(text.encode()).hexdigest()

given = {}  # passage -> set of placeholders or ("new", list index, label)
parts = {}  # passage -> set of parts to blank inside it; None in the set means the whole passage
for i, path in enumerate(lists):
    data = json.load(open(path, encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("passages") or []
    for item in data:
        passage, ph = (item, None) if isinstance(item, str) else (item.get("text", ""), item.get("placeholder"))
        if not isinstance(passage, str) or not passage.strip():
            continue
        if isinstance(ph, str) and PLACEHOLDER.fullmatch(ph.strip()):
            ph = ph.strip()
        elif isinstance(ph, str) and NEW.fullmatch(ph.strip()):
            ph = ("new", i, ph.strip())
        else:
            ph = None
        given.setdefault(passage, set()).add(ph)
        part = None if isinstance(item, str) else item.get("blank")
        parts.setdefault(passage, set()).add(part if isinstance(part, str) and part.strip() and part in passage else None)

# NEW labels that share a passage are one dataset (union-find)
parent = {}
def find(k):
    parent.setdefault(k, k)
    while parent[k] != k:
        parent[k] = parent[parent[k]]
        k = parent[k]
    return k
for phs in given.values():
    news = [p for p in phs if isinstance(p, tuple)]
    for a, b in zip(news, news[1:]):
        parent[find(a)] = find(b)
groups = {}
for passage, phs in given.items():
    for p in phs:
        if isinstance(p, tuple):
            groups.setdefault(find(p), set()).add(passage)
used_numbers = [int(n) for n in re.findall(r"\[DATASET-(\d+)\]", text)]
next_n = max(used_numbers, default=0) + 1
first_seen = lambda ps: min((text.find(p) for p in ps if p in text), default=len(text))
new_tokens, new_log = {}, {}
for root, ps in sorted(groups.items(), key=lambda kv: (first_seen(kv[1]), sorted(kv[1]))):
    if first_seen(ps) == len(text):
        continue  # none of its passages occurs
    new_tokens[root] = f"[DATASET-{next_n}]"
    new_log[f"[DATASET-{next_n}]"] = sorted(ps)
    next_n += 1

log = []
for passage in sorted(given, key=len, reverse=True):  # longest first
    tokens = set()
    for p in given[passage]:
        if isinstance(p, tuple):
            tokens.add(new_tokens.get(find(p), "[DATASET]"))
        elif p is not None:
            tokens.add(p)
    token = next(iter(tokens)) if len(tokens) == 1 else "[DATASET]"
    n = text.count(passage)
    whole = None in parts[passage]
    new = token
    if not whole:
        new = passage
        for part in sorted(parts[passage], key=len, reverse=True):
            new = new.replace(part, token)
    if n:
        text = text.replace(passage, new)
    log.append({"passage": passage, "replacement": new, "parts": None if whole else sorted(parts[passage]),
                "replaced": n})

open(out, "w", encoding="utf-8").write(text)
print(json.dumps({"source": src, "sha256_before": before,
                  "sha256_after": hashlib.sha256(text.encode()).hexdigest(),
                  "passages": log, "new_placeholders": new_log,
                  "not_found": sum(1 for x in log if not x["replaced"])},
                 ensure_ascii=False))
