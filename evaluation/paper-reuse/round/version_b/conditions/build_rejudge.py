"""The pairs that are judged again for version 6 of the conditions, sealed for the workflow. Prints counts only. No model call.

    python3 conditions/build_rejudge.py build SCRATCH OUT.age    SCRATCH: labels.jsonl, reuse.json, reasons.json, after.json

Three groups; a question id carries the group, so that every pair keeps its own list of conditions:
  open    pairs whose label the stored answers do not settle: asked are only the used conditions still unknown
  reason  40 of the pairs settled by the judges' written reasons, drawn by the seed: asked is every used condition, from scratch
  same    100 of the pairs settled by stored answers alone, drawn by the seed: asked is every used condition, from scratch
The judges see the sentence of version 6 and are not told the group, the earlier answers or the label. Core conditions come first, as before.
"""
import collections, hashlib, json, os, subprocess, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_support as cs, reuse_answers as ra
R = ra.R; SEAL = R.parent / "bench-second-version/evaluation/paper-reuse/round/seal.sh"
sent = {r["question"]: r["sentence"] for r in ra.rd(R / "sentences/runs/sentences_v6.jsonl")}; paper = {q["id"]: q for q in ra.rd(R / "questions_pool/pool_257.jsonl")}
draw = lambda ps, n, g: sorted(ps, key=lambda p: hashlib.sha256((cs.SEED + g + " ".join(p)).encode()).hexdigest())[:n]


def build(D, out):
    D = Path(D); reuse, after = (json.loads((D / f).read_text()) for f in ("reuse.json", "after.json")); Q, pairs, c = {}, [], collections.Counter()

    def add(group, q, d, ns):
        parts = sorted((p for p in ra.V6[q] if p["used"] and p["n"] in ns), key=lambda p: (p["result"] != "core", p["n"])); k = f"{q}-{group}-" + "-".join(str(p["n"]) for p in parts)
        Q[k] = {"id": k, "paper": paper[q]["paper"], "sentence": sent[q], "conditions": [{"text": p["text"], "level": p["result"], "n": p["n"]} for p in parts], "used": []}
        pairs.append([k, d]); c[group] += 1; c[group, "conditions"] += len(parts)
    for x in after["open"]: add("open", x["question"], x["dataset"], set(x["unknown"]))
    every = lambda q: {p["n"] for p in ra.V6[q] if p["used"]}
    for q, d in draw([x[:2] for x in after["labels"]], 40, "reason"): add("reason", q, d, every(q))
    for q, d in draw([x[:2] for x in reuse["labels"]], 100, "same"): add("same", q, d, every(q))
    assert all(q["conditions"] for q in Q.values()) and len({tuple(p) for p in pairs}) == len(pairs)
    shard = collections.Counter(int(hashlib.sha256(d.encode()).hexdigest(), 16) % 8 for _, d in pairs)
    with tempfile.TemporaryDirectory(dir=D) as t:
        Path(t, "questions.jsonl").write_text("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in Q.values())); Path(t, "listed.json").write_text(json.dumps(sorted(pairs)))
        subprocess.run(["bash", str(SEAL), "seal", t, out], check=True)
    print(dict(c), "| lists of conditions", len(Q), "| datasets", len({d for _, d in pairs}), "| pairs per shard", [shard[i] for i in range(8)])


if __name__ == "__main__": build(*sys.argv[2:4])
