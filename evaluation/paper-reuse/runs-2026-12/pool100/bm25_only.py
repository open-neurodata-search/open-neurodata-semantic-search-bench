"""BM25 run alone, without Pyserini's Python package (which pulls in torch): the same Lucene BM25, called from
Anserini's jar directly. Pyserini 2.5.0 wraps Anserini 2.4.0; this uses that jar (jar/anserini-2.4.0-fatjar.jar,
from Maven Central, sha1 41d4e0def3751c0163327c1d0b38a5778f260e55).

Same collection, index settings and query as baselines.py: JsonCollection, DefaultLuceneDocumentGenerator, default
BM25 (k1 0.9, b 0.4), default English analyzer, the sentence unchanged as the query, top 100.
Writes runs/bm25.jsonl in baselines.py's format; baselines.py then keeps it and only adds the embedding run.
An existing run file is never overwritten. Local only (question ids name papers).
Usage: python3 bm25_only.py
"""
import glob, json, os, subprocess, sys

import yaml

H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
CARDS = f"{R}/cards_all/cards"
JAR = f"{H}/jar/anserini-2.4.0-fatjar.jar"
K = 100
os.makedirs(f"{H}/runs", exist_ok=True)
OUT = f"{H}/runs/bm25.jsonl"
if os.path.exists(OUT):
    sys.exit(f"{OUT} exists, kept")

RERUN = set(open(f"{R}/rulestest5b/sample.txt").read().split())
QS = []
for p in open(f"{R}/rulestest5/sample.txt").read().split():
    f = f"{R}/{'rulestest5b' if p in RERUN else 'rulestest5'}/{p}/final.yaml"
    if os.path.exists(f"{R}/rulestest6/{p}/final.yaml"):  # edited questions (rulestest6/apply.py)
        f = f"{R}/rulestest6/{p}/final.yaml"
    if os.path.exists(f):
        for n, q in enumerate(yaml.safe_load(open(f)).get("questions") or [], 1):
            QS.append((f"{p} q{n}", q["sentence"]))
DOCS = {os.path.basename(c)[:-3]: open(c).read() for c in sorted(glob.glob(f"{CARDS}/*.md"))}
print(f"{len(QS)} questions, {len(DOCS)} cards", flush=True)

coll, idx = f"{H}/bm25_collection", f"{H}/bm25_index"
os.makedirs(coll, exist_ok=True)
with open(f"{coll}/docs.jsonl", "w") as fh:
    for d, t in DOCS.items():
        fh.write(json.dumps({"id": d, "contents": t}) + "\n")
java = ["java", "-cp", JAR]
if not os.path.exists(idx):
    subprocess.run(java + ["io.anserini.index.IndexCollection", "-collection", "JsonCollection", "-input", coll,
                           "-index", idx, "-generator", "DefaultLuceneDocumentGenerator", "-threads", "4"], check=True)
topics, trec = f"{H}/bm25_topics.tsv", f"{H}/bm25_run.trec"
with open(topics, "w") as fh:  # numeric topic ids: the question ids hold spaces
    for n, (_, q) in enumerate(QS, 1):
        fh.write(f"{n}\t{' '.join(q.split())}\n")
subprocess.run(java + ["io.anserini.search.SearchCollection", "-index", idx, "-topics", topics, "-topicReader", "TsvString",
                       "-output", trec, "-bm25", "-hits", str(K)], check=True)
rank = {n: [] for n in range(1, len(QS) + 1)}
for line in open(trec):  # topic Q0 docid rank score tag, in rank order per topic
    t, _, doc, r, _, _ = line.split()
    rank[int(t)].append((int(r), doc))
with open(OUT + ".part", "w") as fh:
    for n, (qid, _) in enumerate(QS, 1):
        fh.write(json.dumps({"question": qid, "ranking": [d for _, d in sorted(rank[n])]}) + "\n")
os.replace(OUT + ".part", OUT)
json.dump({"bm25": "Anserini 2.4.0 SearchCollection -bm25 (defaults k1 0.9, b 0.4), the jar Pyserini 2.5.0 wraps",
           "jar_sha1": "41d4e0def3751c0163327c1d0b38a5778f260e55", "cards": len(DOCS), "questions": len(QS)},
          open(f"{H}/runs/bm25.settings.json", "w"), indent=1)
print("wrote", OUT, "; shortest ranking:", min(len(v) for v in rank.values()), flush=True)
