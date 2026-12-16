"""An off-the-shelf sentence-embedding model with no tuning: cosine between the question and each
card (cut by the model to its maximum input length). The protocol's embedding baseline.

    --opt model=BAAI/bge-base-en-v1.5 [--opt query_prefix="Represent this sentence for searching relevant passages: "]
    [--opt revision=<commit>] [--opt batch_size=16] [--opt device=cpu]
    [--opt vectors=FILE.sqlite]

Needs sentence-transformers (and with it torch). The model revision actually loaded goes into the
manifest; pass it back as `revision` to repeat a run exactly.

With `vectors`, each card's vector is stored in that file as soon as it is computed: an interrupted run
continues where it stopped, and a later run embeds only new or changed cards. It needs `revision`, because
vectors of two model versions must not mix."""

from __future__ import annotations

import hashlib
import sqlite3
import sys
from typing import Dict, List

from . import Corpus, Engine, engine


@engine("embedding")
class Embedding(Engine):
    version = "1"
    needs_corpus = True

    def __init__(self, model: str, query_prefix: str = "", revision: str = "", batch_size: int = 16,
                 device: str = "", vectors: str = "", **config):
        if vectors and not revision:
            raise ValueError("embedding: `vectors` needs `revision`")
        super().__init__(model=model, query_prefix=query_prefix, **config)
        self.model_name, self.query_prefix, self.revision = model, query_prefix, revision or None
        self.batch_size, self.device = int(batch_size), device or None
        self.vectors = vectors

    def prepare(self, corpus: Corpus) -> None:
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(self.model_name, revision=self.revision, device=self.device)
        self.ids = sorted(corpus.docs)
        self.matrix = self.embed_cards([corpus.docs[d] for d in self.ids])
        try:
            from huggingface_hub import scan_cache_dir
            self.loaded = sorted(r.commit_hash for repo in scan_cache_dir().repos if repo.repo_id == self.model_name
                                 for r in repo.revisions)
        except Exception:
            self.loaded = None

    def embed_cards(self, texts: List[str]):
        import numpy as np
        encode = lambda batch: self.model.encode(batch, batch_size=self.batch_size, normalize_embeddings=True,
                                                 show_progress_bar=False)
        if not self.vectors:
            return encode(texts)
        pin = f"{self.model_name}\n{self.revision}\n{self.model.max_seq_length}\n"
        keys = [hashlib.sha256((pin + t).encode()).hexdigest() for t in texts]
        db = sqlite3.connect(self.vectors)
        try:
            db.execute("create table if not exists vectors (key text primary key, vector blob)")
            have = {k: np.frombuffer(v, dtype="<f4") for k, v in db.execute("select key, vector from vectors")}
            todo = {k: t for k, t in zip(keys, texts) if k not in have}
            order, total = list(todo), len(set(keys))
            for i in range(0, len(order), self.batch_size):
                part = order[i:i + self.batch_size]
                new = np.asarray(encode([todo[k] for k in part]), dtype="<f4")
                with db:                                  # one commit per batch: what is stored survives a stop
                    db.executemany("insert or replace into vectors values (?, ?)",
                                   [(k, v.tobytes()) for k, v in zip(part, new)])
                have.update(zip(part, new))
                print(f"embedded {total - len(order) + i + len(part)} of {total} cards", file=sys.stderr, flush=True)
        finally:
            db.close()
        return np.stack([have[k] for k in keys])

    def search_many(self, questions: Dict[str, str], k: int) -> Dict[str, List[str]]:
        import numpy as np
        qids = list(questions)
        vectors = self.model.encode([self.query_prefix + questions[q] for q in qids], batch_size=self.batch_size,
                                    normalize_embeddings=True, show_progress_bar=False)
        scores = vectors @ self.matrix.T
        return {q: [self.ids[i] for i in np.argsort(-scores[n], kind="stable")[:k]] for n, q in enumerate(qids)}

    def search(self, query: str, k: int) -> List[str]:
        return self.search_many({"q": query}, k)["q"]

    def describe(self) -> dict:
        d = super().describe()
        d["revision_asked"] = self.revision
        d["revisions_in_cache"] = getattr(self, "loaded", None)
        d["max_seq_length"] = getattr(getattr(self, "model", None), "max_seq_length", None)
        return d
