"""The round's steps (evaluation/paper-reuse/round) end to end on made-up papers, with a stand-in for Claude."""
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

ROUND = Path(__file__).resolve().parent.parent / "evaluation" / "paper-reuse" / "round"
sys.path.insert(0, str(ROUND))
import agent  # noqa: E402
import files  # noqa: E402
import human  # noqa: E402
import inputs  # noqa: E402
import label  # noqa: E402

SECRET = ("PMC900", "sleep EEG", "ds0000")  # nothing of this may reach a public log


def run(script, *args, ok=True, **env):
    e = {**os.environ, "CLAUDE_BIN": str(ROUND / "testing" / "fake_claude.py"), "RETRY_WAIT": "0", "PAR": "2", **env}
    r = subprocess.run([sys.executable, str(ROUND / script), *map(str, args)], capture_output=True, text=True, env=e)
    assert (r.returncode == 0) == ok, r.stdout + r.stderr
    assert not any(s in r.stdout + r.stderr for s in SECRET), r.stdout + r.stderr
    return r.stdout


def failing(script, *args):
    """What a step that has to stop says."""
    r = subprocess.run([sys.executable, str(ROUND / script), *map(str, args)], capture_output=True, text=True)
    assert r.returncode and "Traceback" not in r.stderr and not any(s in r.stdout + r.stderr for s in SECRET), r.stdout + r.stderr
    return r.stdout + r.stderr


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


def test_a_resumed_run_stays_within_the_budget(world):
    """Calls kept from an earlier attempt count against the budget, so restarting does not give a fresh one."""
    args = ("questions.py", "write", world / "blanked", world / "A", world / "catalogue.tsv", world / "q", "--seed", "abc", "--papers", "1-2")
    first = run(*args, ok=False, MAXUSD="0.02", PAR="1")
    assert "budget" in first
    again = run(*args, ok=False, MAXUSD="0.02", PAR="1")
    assert "0 calls made" in again and "budget" in again


def test_a_usage_limit_stops_at_once(world):
    args = ("questions.py", "write", world / "blanked", world / "A", world / "catalogue.tsv", world / "q", "--seed", "abc", "--papers", "1-2")
    assert "usage limit" in run(*args, ok=False, FAKE_LIMIT="1", PAR="1")
    assert len(list((world / "q" / "calls").glob("*.try1"))) == 1 and not list((world / "q" / "calls").glob("*.try2"))
    assert "calls made" in run(*args)


@pytest.mark.parametrize("fallback", ["", "1"])
def test_a_refused_paper_gives_no_question_and_the_rest_goes_on(world, fallback):
    """The refusal is counted, the pool is built without the paper, and another model's answer is not taken."""
    args = ("questions.py", "write", world / "blanked", world / "A", world / "catalogue.tsv", world / "q", "--seed", "abc", "--papers", "1-2")
    out = run(*args, FAKE_DECLINE="[DATASET-1]", FAKE_FALLBACK=fallback, PAR="1")
    assert "'no question, model refused': 2" in out
    assert "'no question, model refused': 2" in run("questions.py", "order", world / "none.jsonl", world / "q")
    for f in (world / "q" / "papers").glob("*.json"):  # as after a stop on an older version: the tries are there, the paper is not
        f.unlink()
    again = run(*args)
    assert "0 calls made" in again and "'no question, model refused': 2" in again


def test_known_item_check_goes_on_where_it_stopped(world):
    """Pairs an earlier known-item check labelled are not judged again; labels of other questions are refused."""
    questions(world)
    q, cat = world / "pool.jsonl", world / "catalogue.tsv"
    run("label.py", "known", q, cat, world / "k1.json", "--labels")
    every = json.load(open(world / "k1.json"))
    (world / "had.jsonl").write_text(json.dumps({"question": every[0][0], "dataset": every[0][1], "label": "relevant"}) + "\n")
    run("label.py", "known", q, cat, world / "k2.json", "--labels", world / "had.jsonl")
    assert json.load(open(world / "k2.json")) == every[1:]
    (world / "other.jsonl").write_text(json.dumps({"question": "x", "dataset": "y", "label": "relevant"}) + "\n")
    run("label.py", "known", q, cat, world / "k3.json", "--labels", world / "other.jsonl", ok=False)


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
    # checks of the judges: the pairs a decider settled, judged again with a second decider; and conditions last to first
    run("label.py", "sample", w / "dec.json", "--labels", w / "L1" / "labels.jsonl", "--n", "100", "--seed", "s", "--decided")
    assert {d for _, d in json.loads((w / "dec.json").read_text())} == {"ds000004"}
    run("label.py", "judge", w / "pool.jsonl", w / "dec.json", w / "data", w / "A", w / "L3", "--deciders", "claude-sonnet-5-5", "claude-opus-5-5")
    again = [json.loads(l) for l in open(w / "L3" / "labels.jsonl")]
    assert all(r["label"] == "relevant" and r["deciders"] == {"claude-opus-5-5": "relevant", "claude-sonnet-5-5": "relevant"} for r in again)
    assert len(list((w / "L3" / "calls").glob("*.decide.claude-sonnet-5-5.*"))) == len(again)
    run("label.py", "judge", w / "pool.jsonl", w / "pairs.json", w / "data", w / "A", w / "L4", "--reverse")
    back = {(r["question"], r["dataset"]): r for r in map(json.loads, open(w / "L4" / "labels.jsonl"))}
    assert {k: r["decided_by"] for k, r in back.items()} == {(r["question"], r["dataset"]): r["decided_by"] for r in rows}
    # a sealed list: withdrawn datasets and pairs judged in an earlier run of the list are left out
    (w / "listed.json").write_text(json.dumps([[pool[0]["id"], "ds000003"], [pool[0]["id"], "ds000004"], [pool[0]["id"], "ds000002"]]))
    run("label.py", "listed", w / "listed.json", w / "l.json", "--labels", w / "L3" / "labels.jsonl")
    assert json.loads((w / "l.json").read_text()) == [[pool[0]["id"], "ds000002"], [pool[0]["id"], "ds000003"]]
    run("label.py", "set", w / "pool.jsonl", cat, w / "sets" / "test-set", "--labels", w / "L0" / "labels.jsonl", w / "L1" / "labels.jsonl")
    r = subprocess.run([sys.executable, str(ROUND.parent.parent / "score.py"), "validate", "--sets", str(w / "sets")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_a_refused_lookup_stops_the_run(world):
    questions(world)
    run("label.py", "known", world / "pool.jsonl", world / "catalogue.tsv", world / "k.json")
    out = run("label.py", "judge", world / "pool.jsonl", world / "k.json", world / "data", world / "A", world / "L", "--known",
              ok=False, FAKE_REFUSED="1")
    assert "refused" in out


def test_a_refused_pair_does_not_hold_up_the_sample(world):
    """With --refused-unsure (stage deep) it gets a row and the run ends well; without it the pair stays open. No fourth try either way."""
    _, pool = questions(world)
    good, blocked = (f"ds00000{n}" for n in (2, 5))
    (world / "p.json").write_text(json.dumps([[pool[0]["id"], good], [pool[0]["id"], blocked]]))
    args = ("label.py", "judge", world / "pool.jsonl", world / "p.json", world / "data", world / "A", world / "L")
    env = {"FAKE_DECLINE": f"THE DATASET: {blocked}", "FAKE_DECLINE_IN": "JUDGE"}
    assert "1 of 2 pairs labelled" in run(*args, ok=False, **env)
    out = run(*args, "--refused-unsure")                                     # the model would answer now, but its three tries are kept
    assert "2 of 2 pairs labelled" in out and "'refused': 1" in out and "0 calls made" in out
    rows = {r["dataset"]: r for r in map(json.loads, open(world / "L" / "labels.jsonl"))}
    assert (rows[blocked]["label"], rows[blocked]["decided_by"], rows[blocked]["judges"]) == ("unsure", "refused", [])
    assert rows[good]["label"] == "relevant"


def test_a_new_run_goes_on_with_a_half_judged_pair(world):
    """What round-labels does with continue_run: only the folder calls/ is taken over, and just the open pair's calls are read and counted."""
    _, pool = questions(world)
    pairs = [[pool[0]["id"], f"ds00000{n}"] for n in (3, 4)]                  # one call, then a disputed pair with three
    (world / "p.json").write_text(json.dumps(pairs))
    args = ("label.py", "judge", world / "pool.jsonl", world / "p.json", world / "data", world / "A")
    out = run(*args, world / "L", ok=False, MAXUSD="0.025", PAR="1")
    assert "1 of 2 pairs labelled" in out and "3 calls made" in out and "budget" in out
    (world / "p.json").write_text(json.dumps(pairs[1:]))
    shutil.copytree(world / "L" / "calls", world / "N" / "calls")
    out = run(*args, world / "N", MAXUSD="0.025", PAR="1")
    assert "1 of 1 pairs labelled" in out and "1 calls made, 2 reused" in out and "$0.03" in out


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


def test_reverse_numbers_the_conditions_last_to_first(tmp_path, monkeypatch):
    (tmp_path / "judge.md").write_text("JUDGE")
    seen = []

    def ask(self, name, model, q, order, ds, only=None, extra=""):
        seen.append(order)
        return {i: {"answer": "met"} for i in order}
    monkeypatch.setattr(label.Judge, "ask", ask)
    q = {"id": "q", "conditions": [{"text": t, "level": l} for t, l in (("a", "core"), ("b", "secondary"), ("c", "core"), ("d", "secondary"))]}
    cfg = {"effort": "medium", "judge": ["m1", "m2"], "decide": "m2"}
    plain = label.Judge(tmp_path, tmp_path, tmp_path / "o1", cfg).pair(q, "ds1")
    back = label.Judge(tmp_path, tmp_path, tmp_path / "o2", cfg, reverse=True).pair(q, "ds1")
    assert seen == [[0, 2, 1, 3]] * 2 + [[2, 0, 3, 1]] * 2
    assert plain == back and plain["answers"] == {str(n): "met" for n in range(1, 5)}     # answers stay under the conditions' own numbers


def test_label_rule():
    c = [{"level": "core"}, {"level": "core"}, {"level": "secondary"}]
    assert label.label(c, {0: "met", 1: "met", 2: "met"}) == "relevant"
    assert label.label(c, {0: "met", 1: "met", 2: "cant_tell"}) == "partially_relevant"
    assert label.label(c, {0: "cant_tell", 1: "not_met"}) == "not_relevant"
    assert label.label(c, {0: "met", 1: "cant_tell", 2: "met"}) == "unsure"


def test_last_json_takes_the_corrected_copy():
    assert agent.last_json('{"conditions": [1], broken} then {"conditions": [2]}', "conditions") == {"conditions": [2]}


def judged(w, pairs, out, *flags):
    run("label.py", "judge", w / "pool.jsonl", pairs, w / "data", w / "A", w / out, *flags)
    return w / out / "labels.jsonl"


def test_hashes_engines_and_reveal(world):
    """Steps 8 to 13: digest 1, a BIDS-Eye run with a failed send, pooling, digest 2, scores."""
    w, cat = world, world / "catalogue.tsv"
    cat.write_text("# id\n" + "".join(f"ds00000{n}\t1.0.0\tx\tx\t1\t{'eeg' if n == 1 else 'mri'}\n" for n in range(1, 6)))
    _, pool = questions(w)
    run("label.py", "known", w / "pool.jsonl", cat, w / "known.json")
    known = judged(w, w / "known.json", "L0", "--known")
    one = ("digest.py", "one", w / "pool.jsonl", cat)
    (w / "empty.tsv").write_text("# question\tdecision\twhy\n")
    (w / "dropped.tsv").write_text("".join(f"{q['id']}\tdrop\ttoo vague\n" for q in pool))
    half = [json.loads(l) for l in open(known)]
    half[0]["not_met_or_unclear"] = [1]
    (w / "half.jsonl").write_text("".join(json.dumps(r) + "\n" for r in half))
    assert "not settled" in failing(*one, w / "x1", "--count", 2, "--known", w / "half.jsonl", "--check", w / "empty.tsv")
    assert "holds only 2" in failing(*one, w / "x2", "--count", 3, "--known", known, "--check", w / "empty.tsv")
    run(*one, w / "one", "--count", 2, "--known", known, "--check", w / "empty.tsv")
    run("digest.py", "check", w / "one", w / "one.txt")
    the_set = w / "one" / "sets" / "openneuro-paper-reuse-2026-12"
    assert "ephys" in (the_set / "questions" / "PMC9000001_q1" / "question.yaml").read_text()
    assert "ephys" not in (the_set / "questions" / "PMC9000002_q1" / "question.yaml").read_text()

    be = w / "be"
    be.mkdir()
    run("runs.py", "ask", the_set, be)
    assert "PMC" not in (be / "questions.yaml").read_text()          # the ids of the set name the papers
    ok, bad = {"returned": ["ds000001", "ds000002", "ds000003"]}, {"returned": [], "error": "timeout"}
    (be / "run.json").write_text(json.dumps({"meta": {"started": "t"}, "results": [{"id": "q001", **ok}, {"id": "q002", **bad}]}))
    run("runs.py", "take", the_set, be, ok=False)
    run("runs.py", "ask", the_set, be)
    assert "q001" not in (be / "questions.yaml").read_text() and "q002" in (be / "questions.yaml").read_text()
    (be / "run.json").write_text(json.dumps({"meta": {"started": "t"}, "results": [{"id": "q002", **ok}]}))
    run("runs.py", "take", the_set, be)
    assert len((be / "answers.jsonl").read_text().splitlines()) == 2

    ev = ROUND.parent.parent
    engine = lambda out, *opt: subprocess.run([sys.executable, str(ev / "run_engine.py"), "--set", the_set.name, "--sets", str(the_set.parent),
                                               "--cards", str(w / "data" / "cards"), "--out", str(w / out), *opt], check=True, capture_output=True)
    engine("rb", "--engine", "precomputed", "--opt", f"file={be / 'ranking.jsonl'}", "--opt", "engine_name=BIDS-Eye")
    engine("rk", "--engine", "bm25-lite")
    run("runs.py", "gather", w / "runs", f"BIDS-Eye={w / 'rb'}", f"bm25={w / 'rk'}")
    runs = sorted((w / "runs").glob("*.jsonl"))
    assert [r.name for r in runs] == ["BIDS-Eye.jsonl", "bm25.jsonl"]

    two = ("digest.py", "two", w / "one", cat, "--seed", "s")
    run("label.py", "pool", w / "pool.jsonl", cat, w / "pairs.json", "--runs", *runs, "--labels", known)
    labels = judged(w, w / "pairs.json", "L1")
    rows = [json.loads(l) for l in open(labels)]
    # a dataset OpenNeuro no longer serves: in no pair, and a label it got before is left out of digest 2
    gone = sorted({r["dataset"] for r in rows})[0]
    (w / "gone.txt").write_text(f"# id\n{gone}\t1.0.0\tno access\n")
    run("label.py", "pool", w / "pool.jsonl", cat, w / "fewer.json", "--runs", *runs, "--labels", known, WITHDRAWN=w / "gone.txt")
    fewer = json.loads((w / "fewer.json").read_text())
    assert fewer == [p for p in json.loads((w / "pairs.json").read_text()) if p[1] != gone] and len(fewer) < len(rows)
    run("label.py", "sample", w / "s.json", "--labels", labels, "--n", 100, "--seed", "s", WITHDRAWN=w / "gone.txt")
    assert sorted(json.loads((w / "s.json").read_text())) == sorted(fewer)
    (w / "human-fewer.tsv").write_text("".join(f"{r['question']}\t{r['dataset']}\t{r['label']}\n" for r in rows if r["dataset"] != gone))
    out = run(*two, w / "two-fewer", "--pool", labels, "--runs", w / "runs", "--human", w / "human-fewer.tsv", WITHDRAWN=w / "gone.txt")
    assert f"{len(rows) - len(fewer)} labels of datasets that are no longer served left out" in out
    assert gone not in (w / "two-fewer" / "pool_labels.jsonl").read_text()
    (w / "human.tsv").write_text("".join(f"{r['question']}\t{r['dataset']}\t{r['label']}\n" for r in rows))
    (w / "some.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows[1:]))
    (w / "h0.tsv").write_text("")
    assert "without a label" in failing(*two, w / "x3", "--pool", w / "some.jsonl", "--runs", w / "runs", "--human", w / "h0.tsv")
    assert "each pair the seed draws" in failing(*two, w / "x4", "--pool", labels, "--runs", w / "runs", "--human", w / "h0.tsv")
    run("label.py", "sample", w / "rej.json", "--labels", labels, "--n", 100, "--seed", "s", "--rejected")
    rejected = judged(w, w / "rej.json", "L2", "--both")
    run(*two, w / "two", "--pool", labels, "--runs", w / "runs", "--human", w / "human.tsv", "--checks", f"rejected={rejected}",
        f"sensitivity={labels}")

    b = w / "bundle"
    b.mkdir()
    for d in ("one", "two", "runs"):
        (w / d).rename(b / d)
    (w / "one.txt").rename(b / "digest-1.txt")
    (w / "two.txt").rename(b / "digest-2.txt")
    cov = w / "coverage.yaml"   # BIDS-Eye declares an index without the fifth dataset; bm25 declares nothing
    cov.write_text("BIDS-Eye:\n  archives: [openneuro]\n  datasets: [" + ", ".join(f"ds00000{n}" for n in range(1, 5)) + "]\n")
    args = ("reveal.py", b, w / "out", "--cards", w / "data" / "cards", "--bm25-all", b / "runs" / "bm25.jsonl", "--coverage", cov)
    run(*args)
    rep = json.loads((w / "out" / "report.json").read_text())
    assert rep["human_check"]["all"]["agree"] == 1 and rep["prompt_a_against_prompt_b"]["agree"] == 1
    assert rep["first_judges_rejections_again"] == {"pairs": len(rows) - sum(r["label"] != "not_relevant" for r in rows),
                                                    "second_judge_agrees": sum(r["label"] == "not_relevant" for r in rows)}
    assert list(rep["comparisons"]) == ["BIDS-Eye minus bm25"] and "PMC" not in (w / "out" / "report.md").read_text()
    # all questions, no split by the papers an engine's team had seen
    assert "ndcg" in rep["comparisons"]["BIDS-Eye minus bm25"] and "new papers" not in (w / "out" / "report.md").read_text()
    summary = json.loads((w / "out" / "scores" / "BIDS-Eye.summary.json").read_text())
    assert list(rep["scored_within_declared_index"]) == ["BIDS-Eye"] and summary["receipt"]["coverage_sha256"]
    assert "coverage_sha256" not in json.loads((w / "out" / "scores" / "bm25.summary.json").read_text())["receipt"]
    assert summary["receipt"]["paper_groups"] is False and all("paper_groups" not in b for b in summary["breakdowns"].values())

    # the same scores again, and under other label sets
    out = run("rescore.py", b, w / "rescored.json", "--coverage", cov)
    again = json.loads((w / "rescored.json").read_text())
    assert "0." not in out and "bm25" not in out and "as_published 0" in out
    pub = again["as_published"]
    assert {m: v for m, v in pub["differences"]["BIDS-Eye minus bm25"].items() if "at_10" not in m} == rep["comparisons"]["BIDS-Eye minus bm25"]
    for n in ("BIDS-Eye", "bm25"):
        shown = json.loads((w / "out" / "scores" / f"{n}.summary.json").read_text())["sets"][the_set.name]
        assert {m: pub["runs"][n][m] for m in shown} == shown and 0 <= pub["runs"][n]["recall_at_10"]["mean"] <= 1
    # a judge of another provider: it rejects one pair that two judges accepted, and is missing for none
    twice = [r for r in rows if len(r["judges"]) == 2]
    theirs = [{**r, "label": "not_relevant" if n == 0 else r["label"]} for n, r in enumerate(twice)]
    (w / "outside.jsonl").write_text("".join(json.dumps(r) + "\n" for r in theirs))
    run("rescore.py", b, w / "with.json", "--coverage", cov, "--outside", w / "outside.jsonl")
    more = json.loads((w / "with.json").read_text())
    assert more["outside_judge"]["labels_changed"] == {f"{twice[0]['label']} to not_relevant": 1} and more["as_published"] == pub
    assert more["outside_agreement"]["all"]["n"] == len(twice)
    (w / "outside.jsonl").write_text("".join(json.dumps(r) + "\n" for r in theirs[1:]))
    assert "has not judged every pair" in failing("rescore.py", b, w / "no.json", "--outside", w / "outside.jsonl")
    # two questions from two papers: by paper is the same as by question
    d, p = pub["differences"]["BIDS-Eye minus bm25"]["ndcg"], pub["by_paper"]["differences"]["BIDS-Eye minus bm25"]["ndcg"]
    assert (d["diff"], d["ci95"], d["p"], d["p"]) == (p["mean"], p["ci95"], p["p"], p["p_holm"]) and p["papers"] == 2
    assert pub["by_paper"]["runs"]["bm25"]["ndcg"]["ci95"] == pub["runs"]["bm25"]["ndcg"]["ci95"] and "p" not in pub["by_paper"]["runs"]["bm25"]["ndcg"]
    split = [r for r in rows if r["judges"][0] != r["label"]]
    assert sum(again["first_judge"]["labels_changed"].values()) == len(split)

    f = b / "runs" / "bm25.jsonl"
    f.write_text(f.read_text() + "\n")
    assert "not the ones digest 2 names" in failing("rescore.py", b, w / "no.json") and not (w / "no.json").exists()
    assert "not the ones digest 2 names" in failing(*args)
    a = next((b / "two" / "sets").rglob("answers.tsv"))
    a.write_text(a.read_text().replace("not_relevant", "relevant"))
    assert "not the ones that were hashed" in failing(*args)


def test_engine_is_frozen_before_the_seed(tmp_path):
    base = tmp_path / "evaluation" / "paper-reuse"
    (base / "round").mkdir(parents=True)
    shutil.copy(ROUND / "check_freeze.sh", base / "round")
    git = lambda *a: subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false",
                                     "-c", "core.hooksPath=/dev/null", *a], check=True, capture_output=True, text=True).stdout.strip()

    def commit():
        git("add", "-A"), git("commit", "-qm", "x")
        return git("rev-parse", "HEAD")

    def check(seed):
        r = subprocess.run([str(base / "round" / "check_freeze.sh"), seed], capture_output=True, text=True)
        return r.returncode, r.stdout

    git("init", "-q")
    (base / "seen_papers.txt").write_text("# none\n")
    (base / "round" / "bidseye.env").write_text("SAVED_SQL=false\n")
    early = commit()
    (base / "round" / "bidseye_freeze.txt").write_text(f"commit {'a' * 40}\nindex_sha256 {'b' * 64}\n")
    seed = commit()
    assert check(seed)[0] == 0
    assert "did not exist" in check(early)[1]
    (base / "round" / "bidseye.env").write_text("SAVED_SQL=true\n")
    commit()
    assert "changed after" in check(seed)[1]


def test_paper_texts_are_kept_apart(world):
    """What is sealed for the published key holds no checked text, only its hash; a stopped run gets the texts back."""
    questions(world)
    q, t = world / "q0", world / "texts"
    texts = {f.name: f.read_bytes() for f in (q / "checked").glob("*.checked.txt")}
    assert texts
    sh = lambda what: subprocess.run([str(ROUND / "texts.sh"), what, str(q), str(t)], check=True, capture_output=True)
    sh("out")
    assert not list(q.rglob("*.checked.txt")) and {f.name for f in t.iterdir()} == set(texts)
    want = {n: hashlib.sha256(b).hexdigest() for n, b in texts.items()}
    assert {l.split()[1]: l.split()[0] for l in (q / "checked" / "checked.sha256").read_text().splitlines()} == want
    sh("back")
    assert {f.name: f.read_bytes() for f in (q / "checked").glob("*.checked.txt")} == texts


def test_human_page_shows_no_label(world):
    _, pool = questions(world)
    rows = [{"question": q["id"], "dataset": f"ds00000{n}", "label": l, "decided_by": "SECRET-HOW"}
            for q in pool for n, l in ((3, "not_relevant"), (4, "relevant"))]
    (world / "labels.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (world / "data" / "cards" / "ds000003.md").write_text("</script><script>alert(1)</script>")
    args = ("human.py", world / "pool.jsonl", world / "labels.jsonl", world / "data" / "cards", world / "page.html", "--seed", "s")
    assert "4 pairs, 2 questions, 2 datasets" in run(*args)
    data = json.loads((world / "page.html").read_text().split('type="application/json">')[1].split("</script>")[0])
    assert {(p["question_id"], p["dataset"]) for p in data["pairs"]} == {(r["question"], r["dataset"]) for r in rows}
    assert "SECRET-HOW" not in json.dumps(data) and all(set(p) == {"id", "question_id", "dataset", "question", "conditions"} for p in data["pairs"])


def test_human_pairs_spread_over_labels_and_questions():
    pooled = {(f"q{q}", f"d{d}"): {"label": "relevant" if d == 0 else "unsure" if (q, d) == (0, 1) else "not_relevant"}
              for q in range(50) for d in range(10)}
    got = human.pairs(pooled, "s")
    count = lambda l: sum(pooled[p]["label"] == l for p in got)
    assert len(set(got)) == 100 and (count("relevant"), count("unsure"), count("not_relevant")) == (50, 1, 49)
    assert got == human.pairs(dict(reversed(pooled.items())), "s") != human.pairs(pooled, "t")
    assert max(sum(q == f"q{n}" for q, _ in got) for n in range(50)) <= 3


def test_guidelines_become_text(tmp_path, monkeypatch, capsys):
    import io
    import zipfile
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("word/document.xml", "<w:p><w:r>Rele</w:r><w:r>vant &amp; not</w:r></w:p><w:p>next</w:p>" + "<w:p>x</w:p>" * 200)
    pages = {"https://a.org/g.docx": z.getvalue(), "https://a.org/p": b"<head><title>T</title></head><p>One <b>wo</b>rd.</p><script>no</script>" + b"<p>y</p>" * 200,
             "https://a.org/empty": b"<p>gone</p>"}
    monkeypatch.setattr(inputs, "fetch", pages.__getitem__)
    (tmp_path / "l.tsv").write_text("# c\ng.docx\thttps://a.org/g.docx\np.html\thttps://a.org/p\n")
    inputs.main(tmp_path / "l.tsv", tmp_path / "in")
    assert (tmp_path / "in" / "g.txt").read_text().startswith("Relevant & not\nnext\n")
    assert (tmp_path / "in" / "p.txt").read_text().startswith("One word.\ny\n")
    (tmp_path / "l.tsv").write_text("e.html\thttps://a.org/empty\n")
    with pytest.raises(SystemExit, match="only"):
        inputs.main(tmp_path / "l.tsv", tmp_path / "in2")


def small_table(path, datasets):
    db = sqlite3.connect(path)
    for t, cols in files.TABLES.items():
        db.execute(f"create table {t}({cols})")
    for i in range(3):  # rows of a dataset are not next to each other
        for ds in datasets:
            db.execute("insert into meta values (?,?,?,?,?,?)", (ds, "s", f"p{i}", "f", f"{ds}-{i}", 1))
    db.execute("insert into truncated values (?,?,?,?)", (datasets[0], "p", "f", 9))
    db.execute("create index i_field on meta(field)")
    db.commit()


def test_files_are_fetched_once_and_a_shard_needs_its_part_only(tmp_path):
    ids = [f"ds{990000 + i}" for i in range(40)]
    todo = [[f"q{q}", ids[(q * 7 + i) % 40]] for q in range(12) for i in range(10)]
    first, cat = tmp_path / "first.json", tmp_path / "catalogue.tsv"
    first.write_text(json.dumps([p for p in todo if p[1] < ids[30]]))
    everything = tmp_path / "all.json"
    everything.write_text(json.dumps(todo))
    cat.write_text("a catalogue\n")
    fetched = []
    for name, wanted in (("run1", first), ("run2", everything), ("run3", everything)):
        for k in range(3):
            store, new = tmp_path / f"store{k}", tmp_path / f"new-{name}-{k}"
            run("files.py", "missing", wanted, cat, store, f"{k}/3")
            need = (store / "ids.txt").read_text().split()
            fetched += need
            if name == "run3":
                assert not need  # a later run fetches nothing again
            for d in need:
                (new / "mirror" / d).mkdir(parents=True)
                (new / "mirror" / d / "README").write_text(d)
            if need:
                small_table(new / "meta.sqlite", need)
                (new / "mirror" / "fetch_log.json").write_text(json.dumps({d: {"failed": ["a.json"] * (d == need[0])} for d in need}))
                assert f"could not be downloaded: 1, in 1 of the {len(need)} datasets" in run("files.py", "add", new, store, name)
                assert (store / "logs" / f"{name}.json").exists() and not (store / "mirror" / "fetch_log.json").exists()
            else:
                run("files.py", "add", new, store, name)
    assert sorted(fetched) == ids  # each dataset once
    seen = []
    for shard in range(3):
        data = tmp_path / f"data{shard}"
        run("files.py", "check", everything, data, f"{shard}/3", ok=False)  # its part is still missing
        shutil.copytree(tmp_path / f"store{shard}", tmp_path / "part")
        run("files.py", "take", everything, tmp_path / "part", data, f"{shard}/3")
        shutil.rmtree(tmp_path / "part")
        run("files.py", "check", everything, data, f"{shard}/3")
        mine = files.of_shard(todo, shard, 3)  # as label.py judge cuts it
        seen += mine
        want = {d for _, d in mine}
        assert want == {d for d in ids if files.part_of(d, 3) == shard}
        db = sqlite3.connect(data / "meta.sqlite")
        assert {r[0] for r in db.execute("select distinct dataset from meta")} == want == set(os.listdir(data / "mirror"))
        for d in want:
            assert [r[0] for r in db.execute("select value from meta where dataset = ?", (d,))] == [f"{d}-{i}" for i in range(3)]
    assert sorted(seen) == sorted(map(tuple, todo))  # every pair is judged by one shard
    cat.write_text("another catalogue\n")
    run("files.py", "missing", everything, cat, tmp_path / "store0", "0/3", ok=False)


def test_a_later_run_reads_the_kept_files_where_they_are(tmp_path):
    """Run 1 is from before the lists, runs 2 and 3 keep only what they fetched. The shard gets what one big store would give it."""
    ids = [f"ds{990000 + i}" for i in range(12)]
    cat = tmp_path / "catalogue.tsv"
    cat.write_text("a catalogue\n")
    pairs = lambda name, some: (tmp_path / f"{name}.json").write_text(json.dumps([["q", d] for d in some])) and tmp_path / f"{name}.json"
    listed = tmp_path / "list.json"
    for name, wanted, new_ids in (("1", ids[:6], ids[:6]), ("2", ids[3:9], ids[6:9]), ("3", ids[:2] + ids[9:], ids[9:]), ("4", ids, [])):
        store, new = tmp_path / f"store{name}", tmp_path / f"new{name}"
        run("files.py", "missing", pairs("p", wanted), cat, store, "0/1", *([listed] if listed.exists() else []))
        assert (store / "ids.txt").read_text().split() == new_ids  # nothing twice
        for d in new_ids:
            (new / "mirror" / d).mkdir(parents=True)
            (new / "mirror" / d / "README").write_text(d)
        if new_ids:
            small_table(new / "meta.sqlite", new_ids)
        run("files.py", "add", new, store, name)
        if name == "1":
            tar = subprocess.run(["tar", "-C", store, "-czf", "-", "."], capture_output=True, check=True).stdout
            subprocess.run([sys.executable, ROUND / "files.py", "index", listed, "1"], input=tar, check=True, capture_output=True)
        else:
            run("files.py", "layer", listed, name, store)
    assert [(x["run"], x["ids"]) for x in json.loads(listed.read_text())["layers"]] == [("1", ids[:6]), ("2", ids[6:9]), ("3", ids[9:])]
    assert run("files.py", "layers", pairs("p", ids[7:8]), listed, "0/1").split() == ["2"]
    want, data = pairs("p", ids[4:]), tmp_path / "data"
    twice = tmp_path / "store3b"  # another run kept a dataset of run 3 as well
    shutil.copytree(tmp_path / "store3", twice)
    for r in run("files.py", "layers", want, listed, "0/1").split():
        run("files.py", "take", want, tmp_path / f"store{r}", data, "0/1")
    run("files.py", "take", want, twice, data, "0/1")
    run("files.py", "check", want, data, "0/1")
    db = sqlite3.connect(data / "meta.sqlite")
    for d in ids[4:]:
        assert [r[0] for r in db.execute("select value from meta where dataset = ?", (d,))] == [f"{d}-{i}" for i in range(3)]
    assert not db.execute("select 1 from meta where dataset = ?", (ids[0],)).fetchall()
    cat.write_text("another catalogue\n")
    run("files.py", "missing", want, cat, tmp_path / "other", "0/1", listed, ok=False)


def test_deep_sample_estimates_recall(tmp_path):
    """The draw leaves out labelled pairs and nests; a full sample gives the true recall; a part of it is right on average."""
    import random
    rng, w = random.Random(1), tmp_path
    ids = [f"q{i}" for i in range(12)]
    sets = [f"ds{n:06d}" for n in range(1, 121)]
    (w / "cat.tsv").write_text("dataset\n" + "".join(d + "\n" for d in sets))
    (w / "q.jsonl").write_text("".join(json.dumps({"id": q, "paper": f"p{i // 2}", "used": [sets[0]], "conditions": []}) + "\n" for i, q in enumerate(ids)))
    order = {(e, q): rng.sample(sets, 100 if e else 15) for e in (0, 1) for q in ids}
    for e in (0, 1):
        (w / f"r{e}.jsonl").write_text("".join(json.dumps({"question": q, "ranking": [f"openneuro:{d}" for d in order[e, q]]}) + "\n" for q in ids))
    truth = {(q, d): "relevant" if rng.random() < .15 else "not_relevant" for q in ids for d in sets}
    row = lambda k: json.dumps({"question": k[0], "dataset": k[1], "label": truth[k], "decided_by": "x"}) + "\n"
    pool = {(q, d) for (e, q), r in order.items() for d in r[:10]}
    (w / "pool.jsonl").write_text("".join(map(row, sorted(pool))))
    common = ["--runs", w / "r0.jsonl", w / "r1.jsonl", "--labels", w / "pool.jsonl"]

    def sample(sizes, seed, *more):
        run("deep.py", "draw", w / "q.jsonl", w / "cat.tsv", w / "p.json", *common, "--sizes", sizes, "--seed", seed, *more)
        return {tuple(p) for p in json.loads((w / "p.json").read_text())}

    def estimate(sizes, seed, ok=True):
        run("deep.py", "estimate", w / "q.jsonl", w / "cat.tsv", w / "e.json", *common, "--sizes", sizes, "--seed", seed, "--deep", w / "deep.jsonl",
            "--resamples", 50, ok=ok)
        return json.loads((w / "e.json").read_text())["relevant"] if ok else None
    every = sample("11-30:9999,31-100:9999", "s")
    seen = {(q, d) for (e, q), r in order.items() for d in r}
    assert every == seen - pool
    small, large = sample("11-30:20,31-100:40", "s"), sample("11-30:40,31-100:80", "s")
    assert len(small) == 60 and small < large and not small & pool
    (w / "done.jsonl").write_text("".join(map(row, sorted(small))))
    assert sample("11-30:40,31-100:80", "s", "--done", w / "done.jsonl") == large - small     # an unfinished run goes on with the same draw
    draw = ("deep.py", "draw", w / "q.jsonl", w / "cat.tsv", w / "p.json", *common, "--sizes", "11-30:40,31-100:80", "--done", w / "done.jsonl", "--seed")
    assert "not in this draw" in failing(*draw, "another seed")
    (w / "done.jsonl").write_text("".join(map(row, sorted(small) + sorted(small)[:1])))
    assert "labelled twice" in failing(*draw, "s")
    (w / "done.jsonl").write_text("".join(map(row, sorted(small))))
    (w / "deep.jsonl").write_text((w / "done.jsonl").read_text())
    estimate("11-30:40,31-100:80", "s", ok=False)                    # drawn pairs without a label
    (w / "deep.jsonl").write_text("".join(map(row, sorted(every))))
    good = {k for k in seen if truth[k] == "relevant"} | {(q, sets[0]) for q in ids}
    true = [sum(d in order[e, q] for q, d in good) / len(good) for e in (0, 1)]
    full = estimate("11-30:9999,31-100:9999", "s")
    assert [full["runs"][f"r{e}"]["recall_corrected"] for e in (0, 1)] == pytest.approx(true, abs=1e-3)
    assert full["runs"]["r0"]["recall_of_known"] > true[0]           # the short list looks better than it is
    part = []
    for n in range(25):
        (w / "deep.jsonl").write_text("".join(map(row, sorted(sample("11-30:40,31-100:150", f"s{n}")))))
        part.append(estimate("11-30:40,31-100:150", f"s{n}")["runs"]["r0"]["recall_corrected"])
    assert abs(sum(part) / len(part) - true[0]) < .03


def test_analysis_prints_totals_only(tmp_path):
    w, names = tmp_path, ["first-engine", "second-engine"]
    sets = [f"ds9{n:05d}" for n in range(1, 61)]      # ids that OpenNeuro does not have
    qs = [{"id": f"q{i}", "paper": f"PMC900{i}", "sentence": "sleep EEG", "used": [sets[0]], "conditions": []} for i in range(8)]
    (w / "q.jsonl").write_text("".join(json.dumps(q) + "\n" for q in qs))
    (w / "cat.tsv").write_text("".join(d + "\n" for d in sets))
    (w / "cards").mkdir()
    for n, d in enumerate(sets):
        (w / "cards" / f"{d}.md").write_text("x" * (n + 1))
    for k, e in enumerate(names):
        (w / f"{e}.jsonl").write_text("".join(json.dumps({"question": q["id"], "ranking": sets[k:][:50]}) + "\n" for q in qs))
    row = lambda q, d, l, by, judges: json.dumps({"question": q, "dataset": d, "label": l, "decided_by": by, "judges": judges}) + "\n"
    r, n = "relevant", "not_relevant"
    (w / "known.jsonl").write_text("".join(row(q["id"], sets[0], r, "judges_agree", [r, r]) for q in qs))
    (w / "pool.jsonl").write_text("".join(
        row(q["id"], sets[1], r, "decider", [n, r]) + row(q["id"], sets[2], n, "first_judge_rejects", [n]) + row(q["id"], sets[3], r, "judges_agree", [r, r])
        for q in qs))
    out = {c: run("analysis.py", c, w / "q.jsonl", w / "cat.tsv", "--pool", w / "pool.jsonl", "--known", w / "known.jsonl", "--rounds", 5,
                  "--runs", *(w / f"{e}.jsonl" for e in names), "--cards", w / "cards") for c in ("judges", "relevant", "depth", "recall")}
    assert "{'second': 8}" in out["judges"] and "'second higher': 8" in out["judges"]
    assert "8 questions from 8 papers" in out["relevant"] and "relevant, with used: mean 3.0" in out["relevant"]
    assert "11-20: 80" in out["recall"]                                        # by best rank: 10 datasets for each of 8 questions
    assert not any(e in text or "q1" in text for e in names for text in out.values())


def test_other_label_sets_and_recall_at_10():
    """Run apart: importing rescore adds its metrics to score.py's list."""
    code = """
import rescore, score
from rescore import relabel, with_labels
S = rescore.SETS
row = lambda label, *judges: [relabel(s, label, judges) for s in S]
assert row("not_relevant", "not_relevant") == ["not_relevant"] * 5                       # the first judge alone rejected it
assert row("relevant", "partially_relevant", "relevant") == ["relevant", "partially_relevant", "relevant", "relevant", "relevant"]
assert row("unsure", "unsure", "not_relevant") == ["unsure", "unsure", "not_relevant", "relevant", "not_relevant"]
d = [f"a:d{n}" for n in range(30)]
q = score.Question("q", {"used": ["d0"]}, {d[0]: "relevant", d[1]: "unsure", d[11]: "relevant", d[3]: "partially_relevant"})
qs = score.QuestionSet("s", {"archive": "a", "unlisted": "unjudged"}, set(d), {"q": q})
pool = {("q", x): {"label": l, "judges": [l, l]} for x, l in (("d1", "unsure"), ("d11", "relevant"), ("d3", "partially_relevant"))}
new, changed = with_labels(qs, "unsure_relevant", pool)
assert new.questions["q"].labels[d[1]] == "relevant" and changed == {"unsure to relevant": 1} and q.labels[d[1]] == "unsure"
s = score.score_run({("s", "q"): d}, {"s": qs}, 10, 100)[0]
from rescore import by_paper, holm
import random
rng = random.Random(3)
v = {f"q{i:02d}": rng.gauss(.1, .4) for i in range(40)}
one = by_paper(v, {q: q for q in v})
assert tuple(one["ci95"]) == score.bootstrap_ci([v[q] for q in sorted(v)]) and one["papers"] == 40       # one question per paper: as score.py
twice = by_paper({**v, **{q + "b": x for q, x in v.items()}}, {q + s: q for q in v for s in ("", "b")})
assert twice == {**one, "questions": 80}                                                 # each question asked twice adds no certainty
assert holm({"a": .01, "b": .04, "c": .03}) == {"a": .03, "c": .06, "b": .06} and holm({"a": .9, "b": .8}) == {"b": 1.0, "a": 1.0}
assert s.recall_at_10 == 1 / 2 and s.recall_at_10_lenient == 2 / 3 and s.recall == 1    # the relevant one at rank 12 is not in the top 10
"""
    r = subprocess.run([sys.executable, "-c", code], cwd=ROUND, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


@pytest.fixture
def openai_like():
    """A local stand-in for the Responses API: asks for the table first, then answers from what it was given."""
    import http.server
    import threading
    seen = []

    class H(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append((self.headers["Authorization"], body))
            usage = {"input_tokens": 1000, "input_tokens_details": {"cached_tokens": 500}, "output_tokens": 100}
            code, last = 200, body["input"][-1]
            if self.headers["Authorization"] == "Bearer empty":
                code, r = 429, {"error": {"code": "insufficient_quota"}}
            elif last.get("type") != "function_call_output":
                r = {"status": "completed", "usage": usage, "output": [
                    {"type": "reasoning", "id": "rs", "encrypted_content": "x", "summary": []},
                    {"type": "function_call", "call_id": "c1", "name": "query_table", "arguments": json.dumps({"sql": "select value from meta where field='verdict'"})},
                    {"type": "function_call", "call_id": "c2", "name": "list_files", "arguments": json.dumps({"prefix": None, "contains": None})}]}
            else:
                got = body["input"][-2]["output"]
                r = {"status": "completed", "usage": usage, "output": [{"type": "message", "content": [{"type": "output_text", "text": json.dumps(
                    {"conditions": [{"condition": n, "answer": "not_met" if got == "no" else "met"} for n in (1, 2)]})}]}]}
            self.send_response(code)
            self.end_headers()
            self.wfile.write(json.dumps(r).encode())

        def log_message(self, *_):
            pass
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield {"OUTSIDE_URL": f"http://127.0.0.1:{server.server_port}/", "OPENAI_API_KEY": "k", "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"}, seen
    server.shutdown()


def test_outside_judge(world, openai_like):
    env, seen = openai_like
    _, pool = questions(world)
    w = world
    pairs = [[q["id"], f"ds00000{n}"] for q in pool for n in (3, 4)]                # the table says no for the third, split for the fourth
    (w / "p.json").write_text(json.dumps(pairs))
    args = ("label.py", "judge", w / "pool.jsonl", w / "p.json", w / "data", w / "A")
    out = run(*args, w / "O", "--outside", **env)
    rows = [json.loads(l) for l in open(w / "O" / "labels.jsonl")]
    assert {(r["dataset"][-1], r["label"], r["decided_by"]) for r in rows} == {("3", "not_relevant", "outside_judge"), ("4", "relevant", "outside_judge")}
    assert "4 calls made" in out and "8 lookups" in out
    first, second = seen[0][1], next(b for _, b in seen if len(b["input"]) > 1)
    assert first["store"] is False and first["model"] == "gpt-6.2-sol" and [t["name"] for t in first["tools"]] == ["query_table", "list_files", "read_file"]
    assert all(t["strict"] and t["parameters"]["required"] == list(t["parameters"]["properties"]) for t in first["tools"])
    assert first["input"][0]["content"].startswith("JUDGE") and [x.get("type") for x in second["input"]] == [
        None, "reasoning", "function_call", "function_call", "function_call_output", "function_call_output"]
    n = len(seen)
    assert "4 reused" in run(*args, w / "O", "--outside", **env) and len(seen) == n        # finished calls are not paid for again
    assert "budget of $0.00 reached" in run(*args, w / "O2", "--outside", ok=False, MAXUSD="0.001", PAR="1", **env)
    assert "no credit left" in run(*args, w / "O3", "--outside", ok=False, **{**env, "OPENAI_API_KEY": "empty"})
    assert not any("k" == json.loads(l).get("key") or "Bearer" in l for f in (w / "O" / "calls").glob("*") for l in open(f))


def test_resume_only_after_the_usage_limit(tmp_path):
    """resume.sh with a made-up gh: which runs it re-runs, and whether there is anything left to watch."""
    (tmp_path / "gh").write_text("""#!/usr/bin/env python3
import json, os, sys
runs, a = json.load(open(os.environ["RUNS_FILE"])), sys.argv[1:]
if a[:2] == ["run", "rerun"]: open(os.environ["RUNS_FILE"] + ".rerun", "a").write(a[2] + "\\n")
elif "jobs" in a: print("\\n".join(f"{j} judge" for j in runs[a[2]][1]))
else: print(runs[a[2]][0])
""")
    (tmp_path / "curl").write_text("""#!/usr/bin/env python3
import sys
assert sys.stdin.read().startswith("Authorization: Bearer t")
job = sys.argv[-1].split("/")[-2]
if job == "13": sys.exit("no answer")
print("\\x1b[36;1m" + "x" * 300 + "\\x1b[0m\\n2026-12-26T00:00:00.0000000Z 9 calls made, 0 reused; stopped: " + {"11": "the plan's usage limit is reached", "12": "budget of $50 reached"}[job])
""")
    (tmp_path / "gh").chmod(0o755), (tmp_path / "curl").chmod(0o755)
    old, new = "2026-01-01T00:00:00Z", "2099-01-01T00:00:00Z"
    limit, budget = ["11"], ["12"]
    cases = {"1": (f"in_progress none 1 {old}", []), "2": (f"completed success 2 {old}", []), "3": (f"completed failure 1 {old}", budget + limit),
             "4": (f"completed failure 1 {old}", budget), "5": (f"completed failure 1 {new}", limit), "6": (f"completed failure 40 {old}", limit),
             "7": (f"completed failure 1 {old}", ["13"])}
    (tmp_path / "runs.json").write_text(json.dumps(cases))
    env = {**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}", "GH_TOKEN": "t", "RUNS_FILE": str(tmp_path / "runs.json"), "GITHUB_REPOSITORY": "o/r"}
    look = lambda *r: subprocess.run([ROUND / "resume.sh", *r], env=env, capture_output=True, text=True)
    assert [look(r).returncode for r in "1234567"] == [0, 3, 0, 3, 0, 3, 0]  # 7: a log nobody can read is no reason to stop watching
    assert (tmp_path / "runs.json.rerun").read_text() == "3\n"
    assert look("2", "4").returncode == 3 and look("2", "1").returncode == 0
