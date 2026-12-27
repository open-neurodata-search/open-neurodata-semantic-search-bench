"""The random sample of round 2026-12b on made-up data, where every pair's label is known."""
import json, os, random, statistics, subprocess, sys
from pathlib import Path
B = Path(__file__).resolve().parent.parent / "evaluation/paper-reuse/round/version_b"
put = lambda p, rows: p.write_text("".join(json.dumps(r) + "\n" for r in rows))


def test_the_estimates_are_right_on_average(tmp_path):
    w, rng = tmp_path, random.Random(3); DS = [f"d{n:03}" for n in range(300)]; ids = [f"q{n}" for n in range(12)]
    (w / "cat.tsv").write_text("# id\n" + "".join(d + "\n" for d in DS + ["dgone", "dlate"])); (w / "gone.txt").write_text("dgone\n"); (w / "late.txt").write_text("dlate\n")
    put(w / "q.jsonl", [{"id": q, "paper": f"p{n // 2}", "used": [DS[n]]} for n, q in enumerate(ids)])
    good = {(q, d) for n, q in enumerate(ids) for d in {DS[n], *rng.sample(DS, 25)}}; run = {}
    for e, power in (("a", 60), ("b", 20), ("x", 5)):
        run[e] = {q: sorted(DS, key=lambda d: rng.random() * 100 - power * ((q, d) in good)) for q in ids}
        put(w / f"{e}.jsonl", [{"question": q, "ranking": ["openneuro:elsewhere", "openneuro:dgone", "openneuro:dlate", *(f"openneuro:{d}" for d in r[:120])]} for q, r in run[e].items()])
    lab = lambda k: {"question": k[0], "dataset": k[1], "label": "relevant" if k in good else "not_relevant"}
    judged = {(q, d) for e in "ab" for q in ids for d in run[e][q][:10]} | {(q, DS[n]) for n, q in enumerate(ids)}; put(w / "old.jsonl", map(lab, sorted(judged)))
    env = {**os.environ, "WITHDRAWN": str(w / "gone.txt")}
    def go(cmd, out, seed, *more, old="old.jsonl", ok=True):
        r = subprocess.run([sys.executable, B / "random_sample.py", cmd, w / "q.jsonl", w / "cat.tsv", w / out, "--runs", w / "a.jsonl", w / "b.jsonl", "--extra", w / "x.jsonl", "--judged", w / old,
                            "--sizes", "40,40,60,80,40,120", "--seed", seed, "--late", w / "late.txt", *more], capture_output=True, text=True, env=env); assert (r.returncode == 0) == ok, r.stderr; return r.stdout + r.stderr
    est = []
    for n in range(12):
        go("draw", "p.json", f"s{n}"); pairs = [tuple(p) for p in json.loads((w / "p.json").read_text())]
        assert len(pairs) == len(set(pairs)) == 380 and not set(pairs) & judged and {d for _, d in pairs} <= set(DS)
        put(w / "new.jsonl", map(lab, pairs)); said = go("estimate", "o.json", f"s{n}", "--labels", w / "old.jsonl", "--sample", w / "new.jsonl", "--resamples", "50"); assert "0." not in said
        est.append(json.loads((w / "o.json").read_text())["relevant"])
    for e in "ab":
        for k in (10, 50, 100):
            top = {(q, d) for q in ids for d in run[e][q][:k]}; hit = len(top & good); r = [x["runs"][e][f"@{k}"] for x in est]
            assert abs(statistics.mean(x["precision"]["value"] for x in r) - hit / len(top)) < .03 and abs(statistics.mean(x["recall"]["value"] for x in r) - hit / len(good)) < .06
        assert all(x["runs"][e]["@10"]["precision"]["sampling"][0] == x["runs"][e]["@10"]["precision"]["sampling"][1] for x in est)        # fully judged: no sampling error
    put(w / "new.jsonl", map(lab, pairs[1:])); assert "not finished" in go("estimate", "o.json", "s11", "--labels", w / "old.jsonl", "--sample", w / "new.jsonl", ok=False)
    put(w / "few.jsonl", [r for r in map(lab, sorted(judged)) if (r["question"], r["dataset"]) != ("q1", run["a"]["q1"][0])]) ; go("draw", "p.json", "s", old="few.jsonl", ok=run["a"]["q1"][0] == DS[1])
