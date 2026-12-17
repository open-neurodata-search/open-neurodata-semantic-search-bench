"""The round's steps (evaluation/paper-reuse/round) end to end on made-up papers, with a stand-in for Claude."""
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

ROUND = Path(__file__).resolve().parent.parent / "evaluation" / "paper-reuse" / "round"
sys.path.insert(0, str(ROUND))
import agent  # noqa: E402
import label  # noqa: E402

SECRET = ("PMC900", "sleep EEG", "ds0000")  # nothing of this may reach a public log


def run(script, *args, ok=True, **env):
    e = {**os.environ, "CLAUDE_BIN": str(ROUND / "testing" / "fake_claude.py"), "RETRY_WAIT": "0", "PAR": "2", **env}
    r = subprocess.run([sys.executable, str(ROUND / script), *map(str, args)], capture_output=True, text=True, env=e)
    assert (r.returncode == 0) == ok, r.stdout + r.stderr
    assert not any(s in r.stdout + r.stderr for s in SECRET), r.stdout + r.stderr
    return r.stdout


@pytest.fixture
def world(tmp_path):
    (tmp_path / "in").mkdir()
    (tmp_path / "in" / "FORMATS.md").write_text((ROUND / "FORMATS.md").read_text())
    run("instructions.py", tmp_path / "in", tmp_path / "A")
    b = tmp_path / "blanked"
    b.mkdir()
    facts = {"name": "N", "authors": ["A B"], "institutions": []}
    log = []
    for n, ds in ((1, "ds000001"), (2, "ds000002"), (3, None)):
        p = f"PMC900000{n}"
        (b / f"{p}.blanked.txt").write_text(f"We needed sleep data.\nWe analysed EEG from [DATASET-1] of the Alpha{n} cohort.\n")
        log.append({"pmcid": p, "datasets": [ds] if ds else [], "placeholders": {"[DATASET-1]": ds} if ds else {},
                    "facts": {ds: facts} if ds else {}})
    (b / "blank_log.jsonl").write_text("".join(json.dumps(x) + "\n" for x in log))
    data = tmp_path / "data"
    (data / "cards").mkdir(parents=True)
    db = sqlite3.connect(data / "meta.sqlite")
    db.execute("create table meta(dataset, source, path, field, value, n_files)")
    for n, v in enumerate(("yes", "yes", "no", "split", "yes"), 1):
        (data / "cards" / f"ds00000{n}.md").write_text("card")
        db.execute("insert into meta values(?,'x','x','verdict',?,1)", (f"ds00000{n}", v))
    db.commit()
    (tmp_path / "catalogue.tsv").write_text("# id\n" + "".join(f"ds00000{n}\t1.0.0\n" for n in range(1, 6)))
    return tmp_path


def questions(w, **env):
    out = "".join(run("questions.py", "write", w / "blanked", w / "A", w / "catalogue.tsv", w / f"q{k}", "--seed", "abc", "--papers", "1-300", "--shard", f"{k}/2", **env)
                  for k in (0, 1))
    run("questions.py", "order", w / "pool.jsonl", w / "q0", w / "q1")
    return out, [json.loads(l) for l in open(w / "pool.jsonl")]


def test_questions_from_papers(world):
    out, pool = questions(world)
    assert "1 without a dataset found by code" in out
    assert {q["id"] for q in pool} == {"PMC9000001_q1", "PMC9000002_q1"} and pool[0]["place"] == 1
    assert all("cohort" not in json.dumps(q) for q in pool)          # what the attackers listed is blanked
    assert {tuple(q["used"]) for q in pool} == {("ds000001",), ("ds000002",)}


def test_papers_are_read_down_one_order(world):
    """Range by range gives the same pool as all at once, and a range that is missing is noticed."""
    _, whole = questions(world)
    for r in ("1-1", "2-2"):
        run("questions.py", "write", world / "blanked", world / "A", world / "catalogue.tsv", world / r, "--seed", "abc", "--papers", r)
    run("questions.py", "order", world / "two.jsonl", world / "1-1", world / "2-2")
    assert [json.loads(l) for l in open(world / "two.jsonl")] == whole
    assert "not finished" in subprocess.run([sys.executable, str(ROUND / "questions.py"), "order", str(world / "x.jsonl"),
                                             str(world / "2-2")], capture_output=True, text=True).stderr


def test_a_failed_quote_goes_back_once(world):
    _, pool = questions(world, FAKE_BAD_FIRST="1")
    assert len(pool) == 2 and list((world / "q0" / "calls").glob("*collect_retry*.jsonl"))


def test_budget_stops_and_the_next_run_goes_on(world):
    args = ("questions.py", "write", world / "blanked", world / "A", world / "catalogue.tsv", world / "q", "--seed", "abc", "--papers", "1-2")
    assert "budget" in run(*args, ok=False, MAXUSD="0.02", PAR="1")
    assert "reused" in run(*args)


def test_another_model_stops_the_run(world):
    out = run("questions.py", "write", world / "blanked", world / "A", world / "catalogue.tsv", world / "q",
              "--seed", "abc", "--papers", "1-2", ok=False, FAKE_MODEL="other")
    assert "another model" in out


def test_labels_and_set(world):
    _, pool = questions(world)
    w, cat = world, world / "catalogue.tsv"
    run("label.py", "known", w / "pool.jsonl", cat, w / "known.json")
    run("label.py", "judge", w / "pool.jsonl", w / "known.json", w / "data", w / "A", w / "L0", "--known")
    ranking = [f"openneuro:ds00000{n}" for n in (1, 2, 3, 4, 9)]
    (w / "run.jsonl").write_text("".join(json.dumps({"question": q["id"], "ranking": ranking}) + "\n" for q in pool))
    run("label.py", "pool", w / "pool.jsonl", cat, w / "pairs.json", "--runs", w / "run.jsonl", "--labels", w / "L0" / "labels.jsonl")
    pairs = json.loads((w / "pairs.json").read_text())
    assert len(pairs) == 6 and not any(d == "ds000009" for _, d in pairs)   # no label yet, inside the catalogue
    run("label.py", "judge", w / "pool.jsonl", w / "pairs.json", w / "data", w / "A", w / "L1")
    rows = [json.loads(l) for l in open(w / "L1" / "labels.jsonl")]
    got = {r["dataset"]: (r["label"], r["decided_by"]) for r in rows}
    assert got["ds000003"] == ("not_relevant", "first_judge_rejects") and got["ds000004"] == ("relevant", "decider")
    assert not list((w / "L1" / "calls").glob("*ds000003.judge2*"))          # the second model saw no rejected pair
    run("label.py", "sample", w / "rej.json", "--labels", w / "L1" / "labels.jsonl", "--n", "100", "--seed", "s", "--rejected")
    run("label.py", "judge", w / "pool.jsonl", w / "rej.json", w / "data", w / "A", w / "L2", "--both")
    both = [json.loads(l) for l in open(w / "L2" / "labels.jsonl")]
    assert len(both) == 2 and all(r["judges"] == ["not_relevant"] * 2 for r in both)
    run("label.py", "set", w / "pool.jsonl", cat, w / "sets" / "test-set", "--labels", w / "L0" / "labels.jsonl", w / "L1" / "labels.jsonl")
    r = subprocess.run([sys.executable, str(ROUND.parent.parent / "score.py"), "validate", "--sets", str(w / "sets")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_a_refused_lookup_stops_the_run(world):
    questions(world)
    run("label.py", "known", world / "pool.jsonl", world / "catalogue.tsv", world / "k.json")
    out = run("label.py", "judge", world / "pool.jsonl", world / "k.json", world / "data", world / "A", world / "L", "--known",
              ok=False, FAKE_REFUSED="1")
    assert "refused" in out


def test_lookup_tools_stay_in_the_dataset(world):
    import lookup
    (world / "data" / "mirror" / "ds000001").mkdir(parents=True)
    (world / "data" / "mirror" / "ds000001" / "participants.tsv").write_text("id\tage\nsub-01\t20\nsub-02\t30\n")
    (world / "data" / "secret.txt").write_text("secret")
    d = lookup.Dataset(str(world / "data"), "ds000001")
    assert d.query_table("select count(*) from meta") == "1"
    assert all("error" in d.query_table(q) for q in ("attach 'x.db' as y", "delete from meta", "select 1; select 2"))
    assert d.read_file("../../secret.txt") == "no such file"
    assert d.read_file("participants.tsv", "sub-02") == "id\tage\nsub-02\t30"
    assert d.list_files(contains="PART") == "participants.tsv"


def test_label_rule():
    c = [{"level": "core"}, {"level": "core"}, {"level": "secondary"}]
    assert label.label(c, {0: "met", 1: "met", 2: "met"}) == "relevant"
    assert label.label(c, {0: "met", 1: "met", 2: "cant_tell"}) == "partially_relevant"
    assert label.label(c, {0: "cant_tell", 1: "not_met"}) == "not_relevant"
    assert label.label(c, {0: "met", 1: "cant_tell", 2: "met"}) == "unsure"


def test_last_json_takes_the_corrected_copy():
    assert agent.last_json('{"conditions": [1], broken} then {"conditions": [2]}', "conditions") == {"conditions": [2]}
