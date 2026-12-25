"""The top-10 results without a label, sealed for the stage `listed` of round-labels. Prints counts only. No model call, no score.

    python3 conditions/build_top10.py SCRATCH OUT.age RUN...      RUN: a run file of round 2026-12b (jsonl); SCRATCH from tools/top10_list.sh

SCRATCH/labels/*.jsonl: every label so far. SCRATCH/kept/RUNID/*.json: the pairs whose dataset files that run keeps, first run first.
Every pair is asked with the sentence and all used conditions of version 6, core ones first, as in build_rejudge.py. kept/K.json in the sealed
folder says for file part K which run keeps which dataset (files.py: LIST.json), so that no run has to read or copy the kept files to find out.
"""
import collections, hashlib, json, os, subprocess, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True; R = Path(__file__).resolve().parent.parent; B = R.parent / "bench-files-direct/evaluation/paper-reuse"
sys.path[:0] = [str(B / "round"), str(B.parent)]
import files, label
rd = lambda p: [json.loads(l) for l in open(p) if l.strip()]
SKIP = {5: 1}  # file part 5 is 31 GB in both runs: read it from the first run only, and fetch what else is needed


def main(D, out, *runs):
    D = Path(D); V6 = {r["question"]: [p for p in r["parts"] if p["used"]] for r in rd(R / "conditions/runs/conditions_v6.jsonl")}
    sent = {r["question"]: r["sentence"] for r in rd(R / "sentences/runs/sentences_v6.jsonl")}; paper = {q["id"]: q for q in rd(R / "questions_pool/pool_257.jsonl")}
    cat = label.catalogue(D / "catalogue.tsv"); have = {(r["question"], r["dataset"]) for f in (D / "labels").glob("*.jsonl") for r in rd(f)} | {(q, d) for q in V6 for d in paper[q]["used"]}
    pairs, asked = label.unlabelled(runs, set(V6), cat, have, 1, 10); need = {d for _, d in pairs}; assert asked == set(V6)
    Q = [{"id": q, "paper": paper[q]["paper"], "sentence": sent[q], "used": [],
          "conditions": [{"text": p["text"], "level": p["result"], "n": p["n"]} for p in sorted(V6[q], key=lambda p: (p["result"] != "core", p["n"]))]} for q in sorted({q for q, _ in pairs})]
    sha = hashlib.sha256((D / "catalogue.tsv").read_bytes()).hexdigest(); order = sorted((D / "kept").iterdir()); left = collections.Counter()
    with tempfile.TemporaryDirectory(dir=D) as t:
        os.mkdir(f"{t}/kept")
        for k in range(8):
            seen, layers = set(), []
            for r in order[:SKIP.get(k, 99)]:
                ids = {d for f in r.glob("*.json") for _, d in json.loads(f.read_text()) if files.part_of(d, 8) == k} - seen - label.withdrawn()  # their files were dropped
                seen |= ids; layers.append({"run": r.name.split("-")[1], "ids": sorted(ids)}); print(f"part {k}: run {r.name.split('-')[1]} keeps {len(ids)}, needed {len(ids & need)}")
            Path(t, "kept", f"{k}.json").write_text(json.dumps({"catalogue": sha, "layers": [x for x in layers if set(x["ids"]) & need]})); left[k] = len({d for d in need if files.part_of(d, 8) == k} - seen)
        Path(t, "questions.jsonl").write_text("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in Q)); Path(t, "listed.json").write_text(json.dumps(pairs))
        subprocess.run(["bash", str(B / "round/seal.sh"), "seal", t, out], check=True)
    print(len(pairs), "pairs,", len(Q), "questions,", len(need), "datasets; pairs per shard", [sum(files.part_of(d, 8) == k for _, d in pairs) for k in range(8)], "| datasets to fetch per part", [left[k] for k in range(8)])


if __name__ == "__main__": main(*sys.argv[1:])
