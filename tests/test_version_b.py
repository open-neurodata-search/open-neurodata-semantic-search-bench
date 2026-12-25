"""Round 2026-12b: digests 1b and 2b and the analysis, on made-up questions, labels and runs whose results are known."""
import json, os, random, subprocess, sys
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parent.parent; B = ROOT / "evaluation/paper-reuse/round/version_b"; sys.path.insert(0, str(B))
import analyse, make_set  # noqa: E402
N, DS = 24, [f"ds0000{n:02}" for n in range(1, 41)]
put = lambda p, rows: (p.parent.mkdir(parents=True, exist_ok=True), p.write_text("".join(json.dumps(r) + "\n" for r in rows)))


def go(script, *args, ok=True, **env):
    r = subprocess.run([sys.executable, str(B / script), *map(str, args)], capture_output=True, text=True, env={**os.environ, **{k: str(v) for k, v in env.items()}})
    assert (r.returncode == 0) == ok, r.stdout + r.stderr
    return r.stdout + r.stderr


@pytest.fixture
def world(tmp_path):
    """24 questions of 12 papers; questions 0 to 3 come from two papers that used one dataset. Each has 3 relevant and 2 partially relevant datasets; the first is used."""
    w, src = tmp_path, tmp_path / "src"; rng = random.Random(1); ids = [f"PMC900{n // 2:04}_q{n % 2 + 1}" for n in range(N)]
    good = {q: ([DS[0]] if n < 4 else [DS[n // 2]]) + rng.sample(DS[14:], 4) for n, q in enumerate(ids)}
    (w / "cat.tsv").write_text("# id\n" + "".join(f"{d}\t1.0.0\tx\tx\t1\t{'eeg' if d == DS[0] else 'mri'}\n" for d in DS)); (w / "gone.txt").write_text("# id\n")
    put(src / "questions_pool/pool_257.jsonl", [{"id": q, "paper": q.split("_")[0], "used": good[q][:1]} for q in ids])
    part = lambda n, r: {"n": n, "text": f"condition {n}", "result": r, "used": True}
    put(src / "conditions/runs/conditions_v6.jsonl", [{"question": q, "parts": [part(1, "core"), part(2, "secondary")]} for q in ids])
    put(src / "conditions/runs/final.jsonl", [{"question": q, "item": 1, "level": "core", "decision": "remove" if n == 5 else "keep", "too_strict_both": n == 6} for n, q in enumerate(ids)])
    put(src / "conditions/runs/selected.jsonl", [{"question": q, "item": i, "level": "core"} for n, q in enumerate(ids) for i in range(5 if n == 7 else 2)])
    put(src / "conditions/runs/combined.jsonl", [{"question": q, "result": "disputed" if n == 8 else "alone"} for n, q in enumerate(ids)])
    put(src / "sentences/runs/sentences_v6.jsonl", [{"question": q, "sentence": "I need unicorn recordings alpha beta gamma." if n in (10, 11) else f"I need word{n}a word{n}b word{n}c."} for n, q in enumerate(ids)])
    put(src / "keywords/runs/keywords.jsonl", [{"question": q, "query": f"word{n}a"} for n, q in enumerate(ids)])
    put(src / "keywords/runs/filters.jsonl", [{"question": q, "version": v, "request": {"keywords": [f"word{n}a"]}} for n, q in enumerate(ids) for v in ("all", "reliable")])
    go("make_set.py", "info", src, w / "info.json"); go("make_set.py", "one", src, w / "info.json", w / "cat.tsv", w / "one", WITHDRAWN=w / "gone.txt")
    lab = lambda q, d: "relevant" if d in good[q][:3] else "partially_relevant" if d in good[q] else "not_relevant"
    put(w / "labels.jsonl", [{"question": q, "dataset": d, "label": lab(q, d)} for q in ids for d in DS])
    bad = {q: [d for d in DS if d not in good[q]] for q in ids}
    def ranks(k): return {q: good[q][:k] + bad[q][:12] + good[q][k:] for q in ids}      # finds the best k
    runs = {"BIDS-Eye": ranks(5), "embedding": ranks(3), "bm25": ranks(2), "openneuro-all": ranks(1), "openneuro-reliable": ranks(0), "openneuro-plain": {q: ["ds999999", *good[q]] for q in ids}}
    for n, r in runs.items(): put(w / "runs" / f"{n}.jsonl", [{"set": make_set.ID, "question": q, "ranking": [f"openneuro:{d}" for d in x]} for q, x in r.items()])
    return w, ids, good


def bundle(w, *extra):
    go("make_set.py", "two", w / "one", w / "cat.tsv", w / "two", "--labels", w / "labels.jsonl", "--runs", w / "runs", *extra, WITHDRAWN=w / "gone.txt")
    b = w / "bundle"; b.mkdir()
    for d in ("one", "two", "runs"): (w / d).rename(b / d)
    for n, d in ((1, "one"), (2, "two")): (w / f"{d}.txt").rename(b / f"digest-{n}.txt")
    return b


def test_marks_groups_and_digests(world):
    w, ids, good = world; info = json.loads((w / "info.json").read_text())
    assert len({info[q]["linked"] for q in ids[:4]}) == 1 and len({i["linked"] for i in info.values()}) == 11       # two papers with one dataset are one group
    assert info[ids[10]]["similar"] == info[ids[11]]["similar"] and len({i["similar"] for i in info.values()}) == N - 1
    assert [info[ids[n]]["marks"] for n in (5, 6, 7, 8, 9)] == [["lost_core"], ["too_strict"], ["over_4_needs"], ["maybe_several_datasets"], []]
    q = (w / "one/sets" / make_set.ID / "questions" / ids[0] / "question.yaml").read_text()
    assert all(f in q for f in ("keywords:", "request_all:", "request_reliable:", "request_plain:")) and "relevant\t" not in (w / "one/sets" / make_set.ID / "questions" / ids[0] / "answers.tsv").read_text()
    # a pair in a top 10 without a label stops digest 2b, and so does a missing main run
    rows = [json.loads(l) for l in open(w / "labels.jsonl")]; put(w / "few.jsonl", [r for r in rows if not (r["question"] == ids[0] and r["dataset"] == good[ids[0]][1])])
    two = ("make_set.py", "two", w / "one", w / "cat.tsv"); rest = ("--runs", w / "runs")
    assert "1 pairs in a top 10 without a label" in go(*two, w / "x1", "--labels", w / "few.jsonl", *rest, ok=False, WITHDRAWN=w / "gone.txt")
    (w / "runs/bm25.jsonl").rename(w / "bm25.kept")
    assert "4 of 5 main runs" in go(*two, w / "x2", "--labels", w / "labels.jsonl", *rest, ok=False, WITHDRAWN=w / "gone.txt")


def test_analysis_finds_what_was_built_in(world):
    w, ids, good = world
    put(w / "v.jsonl", [{"question": ids[0], "dataset": good[ids[0]][1], "label": None}]); b = bundle(w, "--variants", f"no_disputed_conditions={w / 'v.jsonl'}")
    out = go("analyse.py", b, w / "out"); o = json.loads((w / "out/report.json").read_text()); h = o["headline"]; m = {n: d["mean"] for n, d in h["runs"].items()}
    assert "0." not in out and "bm25" not in out                                    # no score in the log
    assert m["BIDS-Eye"] == 1 and m["BIDS-Eye"] > m["embedding"] > m["bm25"] > m["openneuro-all"] > m["openneuro-reliable"] == 0
    assert len(h["differences"]) == 10 and h["against_openneuro"] == "BIDS-Eye ahead" and h["differences"]["BIDS-Eye minus bm25"]["groups"] == 11
    assert all(d["p_holm"] >= d["p"] for d in h["differences"].values())
    c = o["checks"]; assert c["intervals by paper"]["runs"]["bm25"]["groups"] == 12 and c["questions with nearly the same sentence count as one"]["runs"]["bm25"]["questions"] == N - 1
    assert c["without questions with more than 4 needs before splitting"]["runs"]["bm25"]["questions"] == N - 1
    assert c["right only if every condition is met"]["runs"]["embedding"]["mean"] == 1 > m["embedding"]      # it finds all that meet every condition
    assert c["needs only"]["runs"]["BIDS-Eye"]["mean"] == 1 and c["needs only"]["runs"]["embedding"]["mean"] < m["embedding"]
    assert "missing" in c["without the 7 label corrections from papers"] and c["without the conditions still disputed after step 1c"]["runs"]["bm25"]["mean"] != m["bm25"]
    assert o["secondary"]["order_if_only_used_datasets_count"][-1] == ["openneuro-reliable", 0] and o["secondary"]["used_at_k"]["openneuro-all"]["mean"] == 1
    assert "| BIDS-Eye minus openneuro-all |" in (w / "out/report.md").read_text() and "**BIDS-Eye ahead**" in (w / "out/report.md").read_text()
    f = b / "runs/bm25.jsonl"; f.write_text(f.read_text() + "\n"); assert "not the ones digest 2 names" in go("analyse.py", b, w / "no", ok=False)


def test_verdict_is_the_same_in_both_directions(world):
    w, ids, good = world                                                            # one OpenNeuro run is as good as BIDS-Eye
    (w / "runs/openneuro-reliable.jsonl").write_text((w / "runs/BIDS-Eye.jsonl").read_text()); b = bundle(w); go("analyse.py", b, w / "out"); o = json.loads((w / "out/report.json").read_text())
    d = o["headline"]["differences"]; assert d["BIDS-Eye minus openneuro-all"]["p_holm"] < .05 and d["BIDS-Eye minus openneuro-reliable"]["mean"] == 0
    assert o["headline"]["against_openneuro"] == "no clear difference" and d["BIDS-Eye minus openneuro-all"]["ahead"] == "BIDS-Eye"
    pair = lambda x, y: {f"BIDS-Eye minus {o}": {"mean": m, "p_holm": p} for o, (m, p) in zip(analyse.OPENNEURO, (x, y))}
    assert analyse.verdict(pair((.1, .01), (.1, .01))) == "BIDS-Eye ahead" and analyse.verdict(pair((.1, .01), (.1, .2))) == "no clear difference"
    assert analyse.verdict(pair((.1, .01), (-.1, .01))) == analyse.verdict(pair((-.1, .01), (-.1, .2))) == "OpenNeuro ahead"


def test_live_services_stand_apart(world):
    w, ids, good = world                                                            # only questions 0 to 3 used an EEG dataset
    for n in ("scigantic", "nemar"): (w / f"runs/{n}.jsonl").write_text((w / "runs/bm25.jsonl").read_text())
    go("analyse.py", bundle(w), w / "out"); o = json.loads((w / "out/report.json").read_text())
    assert o["live"]["scigantic"]["run"]["mean"] == o["headline"]["runs"]["bm25"]["mean"] and o["live"]["scigantic"]["run"]["questions"] == N
    assert len(o["headline"]["differences"]) == 10 and o["live"]["nemar"]["run"] is None        # one linked group only: no interval


def test_swapping_two_runs_swaps_the_result(world):
    w, ids, good = world; a, b = w / "runs/BIDS-Eye.jsonl", w / "runs/openneuro-all.jsonl"; x, y = a.read_text(), b.read_text(); a.write_text(y); b.write_text(x)
    go("analyse.py", bundle(w), w / "out"); h = json.loads((w / "out/report.json").read_text())["headline"]
    assert h["differences"]["BIDS-Eye minus openneuro-all"]["ahead"] == "openneuro-all" and h["against_openneuro"] == "OpenNeuro ahead"
