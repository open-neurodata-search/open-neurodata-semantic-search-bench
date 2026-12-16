"""Lucene BM25 from the Anserini fat jar (the jar Pyserini wraps), called with java directly, so no
torch is needed. The protocol's keyword baseline: default analyzer, the sentence unchanged as the query.

    --opt jar=/path/anserini-2.4.0-fatjar.jar [--opt work=DIR] [--opt k1=0.9] [--opt b=0.4] [--opt java=java]

`work` holds the collection, the index and the topic files (default: a temporary folder)."""

from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List

from . import Corpus, Engine, engine


@engine("bm25-anserini")
class BM25Anserini(Engine):
    needs_corpus = True

    def __init__(self, jar: str, work: str = "", k1: float = 0.9, b: float = 0.4, java: str = "java",
                 threads: int = 4, **config):
        super().__init__(jar=str(jar), k1=k1, b=b, **config)
        self.jar, self.java, self.threads = Path(jar), java, int(threads)
        self.k1, self.b = float(k1), float(b)
        self._tmp = None if work else tempfile.TemporaryDirectory(prefix="anserini_")
        self.work = Path(work or self._tmp.name)
        self.version = self.jar.stem

    def _run(self, *args: str) -> None:
        subprocess.run([self.java, "-cp", str(self.jar), *args], check=True, stdout=subprocess.DEVNULL)

    def prepare(self, corpus: Corpus) -> None:
        coll, self.index = self.work / "collection", self.work / "index"
        coll.mkdir(parents=True, exist_ok=True)
        text = "".join(json.dumps({"id": d, "contents": t}) + "\n" for d, t in sorted(corpus.docs.items()))
        docs = coll / "docs.jsonl"
        if not (docs.exists() and docs.read_text() == text and self.index.exists()):
            docs.write_text(text)
            self._run("io.anserini.index.IndexCollection", "-collection", "JsonCollection", "-input", str(coll),
                      "-index", str(self.index), "-generator", "DefaultLuceneDocumentGenerator",
                      "-threads", str(self.threads))
        self.docs = len(corpus.docs)

    def search_many(self, questions: Dict[str, str], k: int) -> Dict[str, List[str]]:
        qids = list(questions)                 # numeric topic ids: question ids may hold spaces
        topics, trec = self.work / "topics.tsv", self.work / "run.trec"
        topics.write_text("".join(f"{n}\t{' '.join(questions[q].split())}\n" for n, q in enumerate(qids, 1)))
        self._run("io.anserini.search.SearchCollection", "-index", str(self.index), "-topics", str(topics),
                  "-topicReader", "TsvString", "-output", str(trec), "-bm25", "-bm25.k1", str(self.k1),
                  "-bm25.b", str(self.b), "-hits", str(k))
        rank: Dict[int, list] = {n: [] for n in range(1, len(qids) + 1)}
        for line in trec.read_text().splitlines():        # topic Q0 docid rank score tag
            t, _, doc, r, _, _ = line.split()
            rank[int(t)].append((int(r), doc))
        return {q: [d for _, d in sorted(rank[n])] for n, q in enumerate(qids, 1)}

    def search(self, query: str, k: int) -> List[str]:
        return self.search_many({"q": query}, k)["q"]

    def describe(self) -> dict:
        d = super().describe()
        d["jar_sha1"] = hashlib.sha1(self.jar.read_bytes()).hexdigest()
        d["docs"] = getattr(self, "docs", None)
        return d

    def close(self) -> None:
        if self._tmp:
            self._tmp.cleanup()
