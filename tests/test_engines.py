"""Engine adapters and the runner, on a tiny hand-made set and corpus."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "evaluation"))
import engines  # noqa: E402
import run_engine  # noqa: E402
import score  # noqa: E402
from test_score import make_set  # noqa: E402

CARDS = {
    "a": "resting state EEG from adults with depression and healthy controls",
    "b": "EEG during a visual oddball task in healthy adults",
    "c": "functional MRI of children watching a movie",
    "d": "MEG recordings of auditory tones",
    "e": "resting state fMRI in adults with depression",
}


@pytest.fixture
def bench(tmp_path):
    root = make_set(tmp_path / "sets", {
        "q1": [("arc:a", "relevant", "yes"), ("arc:e", "partially_relevant", "yes"), ("arc:b", "not_relevant", "yes")],
        "q2": [("arc:c", "relevant", "yes")],
    })
    for qid, text in (("q1", "resting state EEG depression"), ("q2", "children movie fMRI")):
        f = root / "toy" / "questions" / qid / "question.yaml"
        f.write_text(f.read_text().replace("question: q\n", f"question: {text}\n"))
    cards = tmp_path / "cards"
    cards.mkdir()
    for ds, text in CARDS.items():
        (cards / f"{ds}.md").write_text(text)
    (cards / "zz.md").write_text("resting state EEG depression, but not in the catalogue")
    return root, cards, tmp_path / "out"


def go(bench, spec="bm25-lite", options=None, **kw):
    root, cards, out = bench
    qs = score.load_set(root / "toy")
    lines = []
    path = run_engine.run(spec, options or {}, qs, root / "toy", out, cards=cards, log=lines.append, **kw)
    return path, score.read_run(path), lines


def test_bm25_lite_ranks_the_matching_card_first(bench):
    path, run, _ = go(bench, k=3)
    assert run[("toy", "q1")][0] == "arc:a"
    assert run[("toy", "q2")][0] == "arc:c"
    assert all(len(r) <= 3 for r in run.values())
    assert not any("zz" in d for r in run.values() for d in r)             # outside the catalogue: not indexed
    scores = score.score_run(run, score.load_sets(bench[0]), 10, 100)
    assert all(s.ndcg > 0.9 for s in scores)


def test_manifest_names_engine_settings_set_and_cards(bench):
    path, _, _ = go(bench, options={"k1": 1.2})
    m = json.loads((bench[2] / "toy.manifest.json").read_text())
    assert m["engine"] == {"name": "bm25-lite", "version": "1", "config": {"k1": 1.2, "b": 0.4}}
    assert m["set_sha256"] == score.set_digest(bench[0] / "toy") and m["cards"] == 5
    assert m["run_sha256"] == score.sha256(path.read_bytes())
    assert score.manifest_engine(path) == "bm25-lite"


def test_cache_resumes_and_notices_a_changed_question(bench):
    _, first, lines = go(bench)
    assert "0 from the cache, 2 to ask" in lines[1]
    _, again, lines = go(bench)
    assert "2 from the cache, 0 to ask" in lines[1] and again == first
    f = bench[0] / "toy" / "questions" / "q2" / "question.yaml"
    f.write_text(f.read_text().replace("children movie fMRI", "auditory tones MEG"))
    _, changed, lines = go(bench)
    assert "1 from the cache, 1 to ask" in lines[1]
    assert changed[("toy", "q2")][0] == "arc:d" and changed[("toy", "q1")] == first[("toy", "q1")]
    _, _, lines = go(bench, options={"b": 0.75})                            # other settings: nothing reused
    assert "0 from the cache, 2 to ask" in lines[1]


def test_unjudged_results_are_listed_for_the_judges(bench):
    f = bench[0] / "toy" / "set.yaml"
    f.write_text(f.read_text() + "unlisted: unjudged\n")
    go(bench, pool_depth=2)
    rows = [l.split("\t") for l in (bench[2] / "toy.unjudged.tsv").read_text().splitlines()[1:]]
    # q1's first two results are a and e (both judged); q2's are c (judged) and one card with no row
    assert [r[0] for r in rows] == ["q2"] and rows[0][2] == "2"


def test_precomputed_reads_run_files_and_bidseye_results(bench, tmp_path):
    f = tmp_path / "theirs.jsonl"
    f.write_text(json.dumps({"question": "q1", "ranking": ["e", "arc:a"]}) + "\n")
    _, run, _ = go(bench, "precomputed", {"file": str(f), "engine_name": "Theirs", "engine_version": "9"})
    assert run[("toy", "q1")] == ["arc:e", "arc:a"] and run[("toy", "q2")] == []
    assert json.loads((bench[2] / "toy.manifest.json").read_text())["engine"]["name"] == "Theirs"
    g = tmp_path / "result.json"
    g.write_text(json.dumps({"results": [{"id": "q2", "returned": ["c"]}]}, indent=1))
    _, run, _ = go(bench, "precomputed", {"file": str(g)})
    assert run[("toy", "q2")] == ["arc:c"]


def test_command_adapter_passes_the_question_without_a_shell(bench):
    code = "import json, sys; q = sys.argv[1]; print(json.dumps({'hits': [{'acc': 'a'}, {'acc': 'b' if ';' in q else 'c'}]}))"
    f = bench[0] / "toy" / "questions" / "q1" / "question.yaml"
    f.write_text(f.read_text().replace("resting state EEG depression", "'EEG; echo x'"))
    _, run, _ = go(bench, "command", {"argv": [sys.executable, "-c", code, "{query}"], "path": "hits", "id_field": "acc"})
    assert run[("toy", "q1")] == ["arc:a", "arc:b"]                         # the ; arrived as text
    assert run[("toy", "q2")] == ["arc:a", "arc:c"]


def test_remote_engine_needs_allow_remote(bench):
    with pytest.raises(SystemExit) as e:
        go(bench, "http-json", {"url": "http://127.0.0.1:9/search?q={query}"})
    assert "--allow-remote" in str(e.value)


def test_http_adapter_fills_query_and_k(monkeypatch):
    from engines import http_json
    seen = {}

    class Answer:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return json.dumps({"data": {"results": [{"id": "ds1"}, {"id": "ds2"}, {"id": "ds3"}]}}).encode()

    def fake(request, timeout):
        seen["url"], seen["body"], seen["headers"] = request.full_url, request.data, dict(request.header_items())
        return Answer()
    monkeypatch.setattr(http_json.urllib.request, "urlopen", fake)
    e = engines.load("http-json")(url="https://x.example/s?q={query}&n={k}", path="data.results")
    assert e.search("EEG & sleep", 2) == ["ds1", "ds2"] and seen["url"] == "https://x.example/s?q=EEG%20%26%20sleep&n=2"
    e = engines.load("http-json")(url="https://x.example/s", body={"query": "{query}", "top": "{k}"}, path="data.results",
                                  headers={"Authorization": "Bearer secret"})
    e.search("EEG", 5)
    assert json.loads(seen["body"]) == {"query": "EEG", "top": 5}
    assert "secret" not in json.dumps(e.describe())                          # headers stay out of the manifest


def test_adapter_from_a_file_of_its_own(bench, tmp_path):
    f = tmp_path / "mine.py"
    f.write_text("from engines import Engine\n\nclass Mine(Engine):\n    version = '3'\n"
                 "    def search(self, query, k):\n        return ['arc:b', 'a'][:k]\n")
    _, run, _ = go(bench, f"{f}:Mine")
    assert run[("toy", "q1")] == ["arc:b", "arc:a"]
    assert json.loads((bench[2] / "toy.manifest.json").read_text())["engine"]["name"] == "Mine"
    with pytest.raises(ValueError):
        engines.load("no-such-engine")


def test_command_line_runs_and_scores(bench, capsys):
    root, cards, out = bench
    code = run_engine.main(["--engine", "bm25-lite", "--set", "toy", "--sets", str(root), "--cards", str(cards),
                            "--out", str(out), "--score"])
    assert code == 0 and (out / "toy.summary.json").exists()
    printed = capsys.readouterr().out
    assert "nDCG@10" in printed and "has not seen (headline)" in printed
    assert score.verify(out / "toy.summary.json", out / "toy.jsonl", root) == []


def test_embedding_vectors_survive_a_stop(tmp_path):
    np = pytest.importorskip("numpy")
    cls = engines.load("embedding")

    class Model:
        max_seq_length = 8

        def __init__(self, stop_after=None):
            self.seen, self.stop_after = [], stop_after

        def encode(self, texts, **_):
            if self.stop_after is not None and len(self.seen) >= self.stop_after:
                raise KeyboardInterrupt
            self.seen += texts
            return np.array([[len(t), 1.0] for t in texts], dtype="float32")

    def make(model, revision="r1"):
        e = cls(model="m", revision=revision, batch_size=2, vectors=str(tmp_path / "v.sqlite"))
        e.model = model
        return e

    texts = list(CARDS.values())
    with pytest.raises(KeyboardInterrupt):
        make(Model(stop_after=2)).embed_cards(texts)
    second = Model()
    got = make(second).embed_cards(texts)
    assert second.seen == texts[2:]                                   # the first two were kept
    assert got.tolist() == [[len(t), 1.0] for t in texts]             # in the order of the cards
    other = Model()
    make(other, revision="r2").embed_cards(texts)
    assert other.seen == texts                                        # another model version shares nothing
    with pytest.raises(ValueError):
        cls(model="m", vectors="v.sqlite")


def test_option_values_stay_text_unless_number_flag_or_brackets():
    v = run_engine.option_value
    assert v("Represent this sentence: ") == "Represent this sentence: "
    assert (v("0.9"), v("16"), v("true"), v("a: b"), v('["x", "y"]')) == (0.9, 16, True, "a: b", ["x", "y"])
