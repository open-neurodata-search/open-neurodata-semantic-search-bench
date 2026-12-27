"""Embedding search that reads whole cards, tried on the two development sets (openneuro-ephys-2026-12, openneuro-demand-2026-11). The settings
were chosen there; `rank` then runs them once on a test set (protocol 2026-12b, version 16).

    pieces.py embed --model NAME --cards DIR --shard I/N --out DIR [--minutes 320] [--only FILE]
    pieces.py score --model NAME --vectors DIR --out FILE.json
    pieces.py rank --model NAME --vectors DIR --sets DIR --set ID --needs FILE.jsonl --method NAME --out RUN.jsonl

embed cuts each card into pieces and stores one vector per piece in DIR/<shard>.sqlite, card by card: start it again and it goes on where it
stopped. Exit 1: time is up and cards are left. score prints nDCG@10 for several ways to turn pieces into a ranking:
  first piece          only the start of each card, which is what the bench's embedding baseline reads
  best piece           a card counts as much as its best piece
  needs                needs.jsonl splits each question into its needs; every need is compared with every piece, a card gets the mean over
                       the needs of its best piece. A model (Claude Sonnet) wrote the needs from the question sentence alone,
                       with split_prompt.txt
"""
from __future__ import annotations

import argparse, json, sqlite3, sys, time
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent.parent))
SETS = ("openneuro-ephys-2026-12", "openneuro-demand-2026-11")
MODELS = {  # name: repository, revision, tokens per piece, tokens shared with the piece before, text put before a question
    "bge-base": ("BAAI/bge-base-en-v1.5", "a5beb1e3e68b9ab74eb54cfd186867f64f240e1a", 500, 50, "Represent this sentence for searching relevant passages: "),
    "bge-m3": ("BAAI/bge-m3", "5617a9f61b028005a4858fdac845db406aefb181", 1000, 100, ""),
    "qwen3-0.6b": ("Qwen/Qwen3-Embedding-0.6B", "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3", 1000, 100,
                   "Instruct: Given a description of a needed dataset, retrieve texts that describe datasets that meet it\nQuery:"),
}


def load(name):
    import torch
    from sentence_transformers import SentenceTransformer
    repo, rev, size, _, _ = MODELS[name]
    m = SentenceTransformer(repo, revision=rev, device="cpu", model_kwargs={"dtype": torch.float32}); m.max_seq_length = size + 12
    return m


def cut(tokenizer, text, size, overlap):
    """The text in pieces of `size` tokens; each starts `size - overlap` tokens after the one before. Together they hold the whole text."""
    o = tokenizer(text, add_special_tokens=False, return_offsets_mapping=True)["offset_mapping"]
    if not o:
        return ["-"]
    return [text[o[i][0]:o[min(i + size, len(o)) - 1][1]] for i in range(0, max(len(o) - overlap, 1), size - overlap)]


def shard(sizes, i, n):
    """The cards of shard i of n: longest first, each to the shard with the least text so far."""
    load_, mine = [0] * n, []
    for c in sorted(sizes, key=lambda c: (-sizes[c], c)):
        k = min(range(n), key=lambda s: (load_[s], s)); load_[k] += sizes[c]
        if k == i:
            mine.append(c)
    return sorted(mine, key=lambda c: (sizes[c], c))


def open_db(path):
    d = sqlite3.connect(path)
    d.execute("create table if not exists piece (card text, n int, vector blob, primary key (card, n))")
    d.execute("create table if not exists card (id text primary key, pieces int)")
    d.execute("create table if not exists made (model text primary key)")
    return d


def embed(a):
    import numpy as np
    cards = {p.stem: p.read_text() for p in Path(a.cards).glob("*.md")}
    if a.only:
        cards = {c: cards[c] for c in Path(a.only).read_text().split()}
    i, n = map(int, a.shard.split("/")); out = Path(a.out); out.mkdir(parents=True, exist_ok=True); d = open_db(out / f"{i}.sqlite")
    made = " ".join(map(str, MODELS[a.model])); old = [r[0] for r in d.execute("select model from made")]
    if old and old != [made]:
        sys.exit("the stored vectors come from another model or piece size")
    with d:
        d.execute("insert or ignore into made values (?)", (made,))
    have = {r[0] for r in d.execute("select id from card")}; mine = shard({c: len(t) for c, t in cards.items()}, i, n); todo = [c for c in mine if c not in have]
    print(f"shard {i} of {n}: {len(mine)} cards, {len(todo)} to embed, {sum(len(cards[c]) for c in todo):,} characters", flush=True)
    m, _, end, t0, read = load(a.model), None, time.time() + 60 * a.minutes, time.time(), 0; _, _, size, overlap, _ = MODELS[a.model]; total = sum(len(cards[c]) for c in todo)
    for k, c in enumerate(todo, 1):
        p = cut(m.tokenizer, cards[c], size, overlap); have = {r[0] for r in d.execute("select n from piece where card=?", (c,))}; left = [j for j in range(len(p)) if j not in have]
        for x in range(0, len(left), 8):
            if time.time() > end:
                sys.exit(f"time is up: {len(todo) - k + 1} cards left")
            part = left[x:x + 8]; v = np.asarray(m.encode([p[j] for j in part], batch_size=8, normalize_embeddings=True, show_progress_bar=False), dtype="<f4")
            with d:
                d.executemany("insert or replace into piece values (?,?,?)", [(c, j, w.tobytes()) for j, w in zip(part, v)])
        with d:
            d.execute("insert into card values (?,?)", (c, len(p)))
        read += len(cards[c])
        if k % 10 == 0 or k == len(todo):
            print(f"{k} of {len(todo)} cards, {100 * read / total:.0f}% of the text, about {(time.time() - t0) * (total - read) / read / 60:.0f} minutes left", flush=True)


def rankings(best, first, ids, k=100):
    """{method: ranking} for one question. best: card x query, the best piece, column 0 the whole question; first: the same for the first piece."""
    import numpy as np
    needs = best[:, 1:]; of = {"first piece": first[:, 0], "best piece": best[:, 0], "needs, first piece": first[:, 1:].mean(1), "needs": needs.mean(1),
                               "needs, worst one": needs.min(1), "needs and best piece, half each": (needs.mean(1) + best[:, 0]) / 2,
                               "needs, each standardised": ((needs - needs.mean(0)) / (needs.std(0) + 1e-9)).mean(1)}
    return {n: [ids[i] for i in np.argsort(-s, kind="stable")[:k]] for n, s in of.items()}


def vectors(a):
    """{card: its pieces' vectors} from every shard under a.vectors."""
    import numpy as np
    vec, made = {}, set()
    for f in sorted(Path(a.vectors).rglob("*.sqlite")):
        d = open_db(f); made |= {r[0] for r in d.execute("select model from made")}
        n = dict(d.execute("select id, pieces from card"))
        for c in n:
            vec[c] = np.stack([np.frombuffer(r[0], "<f4") for r in d.execute("select vector from piece where card=? order by n", (c,))])
            assert len(vec[c]) == n[c], c
    if made != {" ".join(map(str, MODELS[a.model]))}:
        sys.exit("the vectors come from another model or piece size")
    return vec


def rank_set(m, prefix, vec, qs, needs):
    """{question: {method: ranking}} for the catalogue's datasets that have a card."""
    import numpy as np
    ids = sorted(c for c in vec if f"openneuro:{c}" in qs.catalogue); V = np.concatenate([vec[c] for c in ids]); start = np.cumsum([0] + [len(vec[c]) for c in ids[:-1]]); out = {}
    for q in qs.questions.values():
        e = m.encode([prefix + t for t in [q.meta["question"], *needs[q.id]]], normalize_embeddings=True, show_progress_bar=False); x = V @ np.asarray(e).T
        out[q.id] = rankings(np.maximum.reduceat(x, start, axis=0), x[start], [f"openneuro:{c}" for c in ids])
    return ids, out


def rank(a):
    import score
    qs = score.load_sets(Path(a.sets))[a.set]; needs = {r["question"]: r["needs"] for r in map(json.loads, open(a.needs)) if r["set"] == a.set}
    if set(needs) != set(qs.questions) or not all(needs.values()):
        sys.exit("the needs don't fit the questions")
    ids, of = rank_set(load(a.model), MODELS[a.model][4], vectors(a), qs, needs)
    Path(a.out).write_text("".join(json.dumps({"set": a.set, "question": q, "ranking": of[q][a.method]}) + "\n" for q in sorted(of)))
    print(f"{len(of)} questions, {len(ids)} of {len(qs.catalogue)} datasets have a card, {a.method}")


def score_sets(a):
    import numpy as np
    import score
    vec = vectors(a)
    needs = {(r["set"], r["question"]): r["needs"] for r in map(json.loads, open(H / "needs.jsonl"))}; m = load(a.model); prefix = MODELS[a.model][4]; out = {}
    print(f"{a.model}: {len(vec)} cards, {sum(map(len, vec.values())):,} pieces")
    for s, qs in score.load_sets().items():
        if s not in SETS:
            continue
        ids, of = rank_set(m, prefix, vec, qs, {q: needs[s, q] for q in qs.questions}); runs = {}
        for q, methods in of.items():
            for n, r in methods.items():
                runs.setdefault(n, {})[s, q] = r
        print(f"\n{s}: {len(qs.questions)} questions, {len(ids)} of {len(qs.catalogue)} datasets have a card"); base = None
        for n, r in runs.items():
            y = {x.question: x.ndcg for x in score.score_run(r, {s: qs}, 10, 100) if x.ndcg is not None}; v = np.array([y[q] for q in sorted(y)]); base = v if base is None else base
            b = np.random.default_rng(1).integers(len(v), size=(5000, len(v))); ci = lambda z: [float(w) for w in np.quantile(z[b].mean(1), (.025, .975))]
            out.setdefault(s, {})[n] = {"ndcg": float(v.mean()), "ci95": ci(v), "minus_first_piece": float((v - base).mean()), "minus_ci95": ci(v - base), "per_question": y}
            print(f"  {n:34} nDCG@10 {v.mean():.3f} ({ci(v)[0]:.2f} to {ci(v)[1]:.2f}), minus first piece {(v - base).mean():+.3f} ({ci(v - base)[0]:+.2f} to {ci(v - base)[1]:+.2f})")
    Path(a.out).write_text(json.dumps({"model": MODELS[a.model], "sets": out}, indent=1))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest="do", required=True)
    e = s.add_parser("embed"); e.add_argument("--cards", required=True); e.add_argument("--shard", default="0/1"); e.add_argument("--minutes", type=float, default=320); e.add_argument("--only", help="file with the card ids to embed")
    c = s.add_parser("score"); c.add_argument("--vectors", required=True)
    k = s.add_parser("rank"); [k.add_argument(x, required=True) for x in ("--vectors", "--sets", "--set", "--needs", "--method")]
    for x in (e, c, k):
        x.add_argument("--model", choices=MODELS, required=True); x.add_argument("--out", required=True)
    a = p.parse_args(); {"embed": embed, "score": score_sets, "rank": rank}[a.do](a)


if __name__ == "__main__":
    main()
