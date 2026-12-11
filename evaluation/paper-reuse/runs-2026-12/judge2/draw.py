"""Stage 2 dataset draw, by code. Per question: its used datasets; the top 5 of its modality by BM25
(name + README, the sentence as query); 5 more drawn at random from the rest of that modality."""
import json, math, random, re, yaml
from collections import Counter
R = "/home/paul_johannssen/Desktop/paper-reuse-runs"
QS = dict(l.rstrip("\n").split("\t") for l in open("draw_questions.tsv") if l.strip() and not l.startswith("#"))  # kept local
SEED, K = 20261211, 5
mods = {l.split("\t")[0]: set(l.rstrip("\n").split("\t")[5].split(",")) for l in open("catalogue.tsv") if l.startswith("ds")}
D = json.load(open("descs.json"))
tok = lambda s: re.findall(r"[a-z0-9]+", s.lower())
docs = {d: tok(v["name"] + " " + v["readme"]) for d, v in D.items()}
N = len(docs); avg = sum(map(len, docs.values())) / N
df = Counter(t for d in docs.values() for t in set(d))
def bm25(q, d, k1=1.2, b=0.75):
    tf = Counter(d); s = 0
    for t in set(tok(q)):
        if tf[t]:
            idf = math.log(1 + (N - df[t] + .5) / (df[t] + .5))
            s += idf * tf[t] * (k1 + 1) / (tf[t] + k1 * (1 - b + b * len(d) / avg))
    return s
rows = []
for p, m in QS.items():
    q = yaml.safe_load(open(f"{R}/rulestest3/{p}/final.yaml"))["questions"][0]
    used = q["used_accessions"]
    pool = sorted(d for d in mods if m in mods[d] and d not in used)
    top = sorted(pool, key=lambda d: (-bm25(q["sentence"], docs[d]), d))[:K]
    rest = [d for d in pool if d not in top]
    rnd = random.Random(f"{SEED}-{p}").sample(rest, K)
    rows += [(p, d, "used") for d in used] + [(p, d, "bm25") for d in top] + [(p, d, "random") for d in rnd]
    print(p, m, len(pool), "used", used, "bm25", top, "random", rnd)
with open("draw.tsv", "w") as f:
    f.write("# question\tdataset\tdrawn as (kept local: names the used datasets)\n")
    f.writelines("\t".join(r) + "\n" for r in rows)
print(len(rows), "pairs,", len({r[1] for r in rows}), "datasets")
