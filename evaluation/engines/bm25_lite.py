"""BM25 in plain Python over the cards. No dependency, so it runs anywhere, the tests included.
It is the reference adapter and a sanity check, not the protocol's baseline: it has no stemming and
no stop words, so its numbers differ from Lucene's (bm25-anserini)."""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import List

from . import Corpus, Engine, engine

TOKEN = re.compile(r"[a-z0-9]+")


@engine("bm25-lite")
class BM25Lite(Engine):
    version = "1"
    needs_corpus = True

    def __init__(self, k1: float = 0.9, b: float = 0.4, **config):      # Anserini's defaults
        super().__init__(k1=k1, b=b, **config)
        self.k1, self.b = float(k1), float(b)

    def prepare(self, corpus: Corpus) -> None:
        self.ids = sorted(corpus.docs)
        self.tf = [Counter(TOKEN.findall(corpus.docs[d].lower())) for d in self.ids]
        self.length = [sum(t.values()) for t in self.tf]
        self.mean_length = sum(self.length) / max(len(self.ids), 1)
        df = Counter(term for t in self.tf for term in t)
        n = len(self.ids)
        self.idf = {term: math.log(1 + (n - f + 0.5) / (f + 0.5)) for term, f in df.items()}

    def search(self, query: str, k: int) -> List[str]:
        terms = [t for t in TOKEN.findall(query.lower()) if t in self.idf]
        scored = []
        for i, tf in enumerate(self.tf):
            norm = self.k1 * (1 - self.b + self.b * self.length[i] / (self.mean_length or 1))
            s = sum(self.idf[t] * tf[t] * (self.k1 + 1) / (tf[t] + norm) for t in terms if t in tf)
            if s > 0:
                scored.append((-s, self.ids[i]))
        return [d for _, d in sorted(scored)[:k]]
