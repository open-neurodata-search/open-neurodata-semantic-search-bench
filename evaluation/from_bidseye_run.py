"""Convert a BIDS-Eye benchmark result file (record_run.py / replay_run.py) to a run file.

    python3 evaluation/from_bidseye_run.py RESULT.json --set openneuro-demand-2026-11 > run.jsonl

BIDS-Eye's result files have {"results": [{"id": ..., "returned": [accession, ...]}]}.
Ids must be the question ids of the set (BIDS-Eye's demand runs use them as is).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("result", type=Path)
    p.add_argument("--set", required=True)
    p.add_argument("--archive", default="openneuro")
    a = p.parse_args()
    for r in json.loads(a.result.read_text())["results"]:
        ranking = [d if ":" in d else f"{a.archive}:{d}" for d in r.get("returned", [])]
        print(json.dumps({"set": a.set, "question": r["id"], "ranking": ranking}))


if __name__ == "__main__":
    main()
    sys.stdout.flush()
