"""The protocol's two baselines over the full-catalogue cards (cards_all/cards), on the 20 v4 questions.

- bm25:  Pyserini Lucene BM25 with its default settings, the sentence unchanged as the query.
- embed: an off-the-shelf embedding model with no tuning (MODEL; the loaded revision is recorded), cosine over the card text
         (cut by the model to its maximum input length), the model's documented query prefix.
Writes runs/<name>.jsonl, one line per question: {"question", "ranking": [top 100 accessions]}.
An existing run file is never overwritten. Local only (question ids name papers).
Usage: .venv/bin/python baselines.py
"""
import glob, json, os, subprocess, sys

H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
CARDS = f"{R}/cards_all/cards"
os.makedirs(f"{H}/runs", exist_ok=True)
MODEL = "BAAI/bge-base-en-v1.5"  # the revision actually loaded is recorded in runs/settings.json
QPREFIX = "Represent this sentence for searching relevant passages: "
K = 100

sys.path.insert(0, f"{R}/judge4")
import yaml
RERUN = set(open(f"{R}/rulestest5b/sample.txt").read().split())
QS = []
for p in open(f"{R}/rulestest5/sample.txt").read().split():
    f = f"{R}/{'rulestest5b' if p in RERUN else 'rulestest5'}/{p}/final.yaml"
    if os.path.exists(f):
        for n, q in enumerate(yaml.safe_load(open(f)).get("questions") or [], 1):
            QS.append((f"{p} q{n}", q["sentence"]))
DOCS = {os.path.basename(c)[:-3]: open(c).read() for c in sorted(glob.glob(f"{CARDS}/*.md"))}
print(f"{len(QS)} questions, {len(DOCS)} cards", flush=True)


def write(name, rows):
    path = f"{H}/runs/{name}.jsonl"
    if os.path.exists(path):
        print(f"{path} exists, kept"); return
    with open(path + ".part", "w") as fh:
        for qid, ranking in rows:
            fh.write(json.dumps({"question": qid, "ranking": ranking}) + "\n")
    os.replace(path + ".part", path)
    print("wrote", path, flush=True)


if not os.path.exists(f"{H}/runs/bm25.jsonl"):
    coll, idx = f"{H}/bm25_collection", f"{H}/bm25_index"
    os.makedirs(coll, exist_ok=True)
    with open(f"{coll}/docs.jsonl", "w") as fh:
        for d, t in DOCS.items():
            fh.write(json.dumps({"id": d, "contents": t}) + "\n")
    if not os.path.exists(idx):
        subprocess.run([sys.executable, "-m", "pyserini.index.lucene", "--collection", "JsonCollection",
                        "--input", coll, "--index", idx, "--generator", "DefaultLuceneDocumentGenerator",
                        "--threads", "4"], check=True)
    from pyserini.search.lucene import LuceneSearcher
    s = LuceneSearcher(idx)  # default BM25 (k1 0.9, b 0.4)
    write("bm25", [(qid, [h.docid for h in s.search(q, k=K)]) for qid, q in QS])

if not os.path.exists(f"{H}/runs/embed.jsonl"):
    import numpy as np
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(MODEL)
    from huggingface_hub import scan_cache_dir
    REV = [r.commit_hash for repo in scan_cache_dir().repos if repo.repo_id == MODEL for r in repo.revisions]
    ids = list(DOCS)
    E = m.encode([DOCS[d] for d in ids], batch_size=16, normalize_embeddings=True, show_progress_bar=True)
    rows = []
    for qid, q in QS:
        v = m.encode([QPREFIX + q], normalize_embeddings=True)[0]
        order = np.argsort(-(E @ v))[:K]
        rows.append((qid, [ids[i] for i in order]))
    write("embed", rows)
json.dump({"bm25": "pyserini default BM25", "embed": {"model": MODEL, "revision": globals().get("REV"), "query_prefix": QPREFIX},
           "cards": len(DOCS)}, open(f"{H}/runs/settings.json", "w"), indent=1)
