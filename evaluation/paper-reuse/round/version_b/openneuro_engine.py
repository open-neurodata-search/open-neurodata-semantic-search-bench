"""OpenNeuro's own search in the local copy (openneuro_search/), as an engine for run_engine.py. Start the copy first: openneuro_search/start.sh.

    run_engine.py --engine .../openneuro_engine.py:OpenNeuro --query-field request_all --opt catalogue=CATALOGUE.txt ...

The query is a request as JSON (DatasetSearchInput). The search runs over all public datasets, as on the site; results outside the catalogue are taken out afterwards."""
import json, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from engines import Engine
H = Path(__file__).resolve().parent / "openneuro_search"


class OpenNeuro(Engine):
    def __init__(self, catalogue, **config):
        super().__init__(**config); pin = json.loads((H / "pinned.json").read_text())
        self.version = f"{pin['openneuro']['tag']} {pin['openneuro']['commit']}"; self.pinned = pin
        self.catalogue = {l.strip().split(":")[-1] for l in open(catalogue) if l.strip() and not l.startswith("#")}

    def search_many(self, questions, k):
        with tempfile.NamedTemporaryFile("w", suffix=".json") as f:
            json.dump([json.loads(x) for x in questions.values()], f); f.flush()
            out = json.loads(subprocess.run(["node", str(H / "search.mjs"), f.name, "5000"], capture_output=True, text=True, check=True).stdout)
        return {q: [d for d in r["ids"] if d in self.catalogue][:k] for q, r in zip(questions, out)}

    def search(self, query, k): return self.search_many({"q": query}, k)["q"]

    def describe(self): return {**super().describe(), "pinned": self.pinned}
