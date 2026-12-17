"""Engine adapters: one small class per search engine, so that run_engine.py can run any of them
on any question set and write the run file score.py reads.

An adapter subclasses Engine and implements `search`. Everything else has a default:

    from engines import Engine, engine

    @engine("my-engine")
    class MyEngine(Engine):
        version = "1.2.0"

        def prepare(self, corpus):            # optional: build an index over the catalogue's cards
            ...

        def search(self, query, k):           # the question as one sentence -> dataset ids, best first
            return ["dsA", "dsB"]

Ids may be bare ("dsA") or carry the archive ("openneuro:dsA"); the runner adds it.
Built-in adapters are listed in BUILTIN. An adapter outside this package is named on the command
line as FILE.py:Class or package.module:Class. Settings arrive as keyword arguments (`--opt key=value`)
and are stored in `self.config`; `describe()` writes them into the run's manifest, so a run file can
be traced to the exact engine version and settings that made it.
"""

from __future__ import annotations

import importlib
import importlib.util
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Type

BUILTIN = {                       # name -> module in this package (imported only when asked for)
    "bm25-lite": "bm25_lite",     # BM25 in plain Python, no dependency: the reference adapter
    "bm25-anserini": "bm25_anserini",   # Lucene BM25 from the Anserini jar: the protocol's keyword baseline
    "embedding": "embedding",     # an off-the-shelf sentence-embedding model: the protocol's embedding baseline
    "precomputed": "precomputed", # rankings another program already wrote (a run file, a BIDS-Eye result file)
    "command": "command",         # an engine with a command-line search
    "http-json": "http_json",     # an engine with an HTTP search API that answers in JSON
}
REGISTRY: Dict[str, Type["Engine"]] = {}


@dataclass
class Corpus:
    """What a local engine may index: the text of each catalogue dataset (its card)."""
    archive: str
    docs: Dict[str, str] = field(default_factory=dict)        # bare dataset id -> text

    @classmethod
    def from_cards(cls, folder: Path, archive: str, catalogue=None, suffix: str = ".md") -> "Corpus":
        """Cards as files <id><suffix> in one folder; with a catalogue, only its datasets."""
        docs = {}
        for f in sorted(Path(folder).glob(f"*{suffix}")):
            ds = f.name[:-len(suffix)]
            if catalogue is None or f"{archive}:{ds}" in catalogue:
                docs[ds] = f.read_text()
        return cls(archive, docs)


class Engine:
    name = ""            # set by @engine
    version = "0"        # what makes two runs of this adapter comparable: bump it when results can change
    remote = False       # True: queries leave this machine. The runner then needs --allow-remote
    needs_corpus = False # True: prepare() must get the cards

    def __init__(self, **config):
        self.config = config

    def prepare(self, corpus: Corpus) -> None:
        """Build whatever search needs (an index, embeddings). Called once before the first search."""

    def search(self, query: str, k: int) -> List[str]:
        """Dataset ids for one question, best first, at most k."""
        raise NotImplementedError

    def search_many(self, questions: Dict[str, str], k: int) -> Dict[str, List[str]]:
        """Question id -> ranking. Override when the engine answers in batches or by question id."""
        return {qid: self.search(text, k) for qid, text in questions.items()}

    def describe(self) -> dict:
        """Name, version and settings, for the manifest. Add what else pins the engine (model revision...)."""
        return {"name": self.name, "version": str(self.version), "config": dict(self.config)}

    def close(self) -> None:
        """Free what prepare() took."""


def engine(name: str):
    """Class decorator: register an adapter under `name`."""
    def register(cls):
        if name in REGISTRY and REGISTRY[name] is not cls:
            raise ValueError(f"engine {name} is registered twice")
        cls.name = name
        REGISTRY[name] = cls
        return cls
    return register


def load(spec: str) -> Type[Engine]:
    """The adapter class for a built-in name, FILE.py:Class or package.module:Class."""
    if spec in REGISTRY:
        return REGISTRY[spec]
    if spec in BUILTIN:
        importlib.import_module(f"{__name__}.{BUILTIN[spec]}")
        return REGISTRY[spec]
    if ":" not in spec:
        raise ValueError(f"unknown engine {spec!r}: use one of {', '.join(BUILTIN)}, FILE.py:Class or module:Class")
    where, cls_name = spec.rsplit(":", 1)
    if where.endswith(".py"):
        s = importlib.util.spec_from_file_location(f"engine_{Path(where).stem}", where)
        module = importlib.util.module_from_spec(s)
        s.loader.exec_module(module)
    else:
        module = importlib.import_module(where)
    cls = getattr(module, cls_name)
    if not (isinstance(cls, type) and issubclass(cls, Engine)):
        raise ValueError(f"{spec} is not an Engine subclass")
    if not cls.name:
        cls.name = cls_name
    return cls
