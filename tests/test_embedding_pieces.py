import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "evaluation/paper-reuse/embedding_test"))
import pieces  # noqa: E402


def words(text, add_special_tokens, return_offsets_mapping):
    o, at = [], 0
    for w in text.split(" "):
        o.append((at, at + len(w))); at += len(w) + 1
    return {"offset_mapping": o if text else []}


def test_pieces_hold_the_whole_text():
    for n in (1, 9, 10, 11, 18, 19, 100):
        t = [f"w{i}" for i in range(n)]; p = [x.split(" ") for x in pieces.cut(words, " ".join(t), 10, 2)]
        assert all(len(x) <= 10 for x in p) and p[0][0] == "w0" and p[-1][-1] == t[-1]
        assert p[0] + [w for x in p[1:] for w in x[2:]] == t
    assert pieces.cut(words, "", 10, 2) == ["-"]


def test_every_card_is_in_one_shard():
    sizes = {f"c{i}": (i * 37) % 101 for i in range(200)}; s = [pieces.shard(sizes, i, 7) for i in range(7)]
    assert sorted(sum(s, [])) == sorted(sizes)
    text = [sum(sizes[c] for c in x) for x in s]
    assert max(text) - min(text) <= 101


def test_rankings():
    np = pytest.importorskip("numpy")
    best = np.array([[.9, .1, .9], [.5, .6, .6], [.1, .9, .2]]); r = pieces.rankings(best, best[:, ::-1], ["a", "b", "c"])
    assert r["best piece"] == ["a", "b", "c"] and r["needs"][0] == "b" and r["needs, worst one"] == ["b", "c", "a"] and r["first piece"][0] == "a"
