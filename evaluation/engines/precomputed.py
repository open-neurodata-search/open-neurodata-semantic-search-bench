"""Rankings another program already wrote. For an engine that cannot be called from here: its team
runs it on the questions and hands over a file.

    --opt file=RUN.jsonl      one JSON object per line with "question" and "ranking" (a run file)
    --opt file=RESULT.json    {"results": [{"id": <question id>, "returned": [...]}]} (BIDS-Eye's record_run.py)
    --opt engine_name=BIDS-Eye --opt engine_version=5221a86      what the manifest should say made it

Rankings are looked up by question id; the question text is not used."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Dict, List

from . import Engine, engine


@engine("precomputed")
class Precomputed(Engine):
    def __init__(self, file: str, engine_name: str = "", engine_version: str = "", **config):
        super().__init__(file=str(file), **config)
        self.file = Path(file)
        if engine_name:
            self.name = engine_name
        self.version = engine_version or "unknown"
        text = self.file.read_text()
        try:
            whole = json.loads(text)
        except json.JSONDecodeError:
            whole = None                      # several lines of JSON: a run file
        if isinstance(whole, dict) and "results" in whole:
            self.rankings = {str(r["id"]): list(r.get("returned") or []) for r in whole["results"]}
        else:
            rows = [json.loads(l) for l in text.splitlines() if l.strip()]
            self.rankings = {str(r["question"]): list(r["ranking"]) for r in rows}

    def search(self, query: str, k: int) -> List[str]:
        raise NotImplementedError("precomputed rankings are looked up by question id")

    def search_many(self, questions: Dict[str, str], k: int) -> Dict[str, List[str]]:
        return {q: self.rankings.get(q, [])[:k] for q in questions}

    def describe(self) -> dict:
        d = super().describe()
        d["file_sha256"] = hashlib.sha256(self.file.read_bytes()).hexdigest()
        return d
