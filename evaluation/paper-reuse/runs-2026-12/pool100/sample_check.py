"""Second opinion on pairs that Sonnet alone called not relevant: Opus judges a seeded random sample of N band 1
pairs with the same prompt and tools. Outputs out/sample_opus_*.json (kept, reused), result in sample_check.json.
Local only. Usage: MAXUSD=10 python3 sample_check.py [N=30]"""
import json, os, random, sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__))
N = int(sys.argv[1]) if len(sys.argv) > 1 else 30
sys.argv = [f"{H}/run.py"]
ns = {"__file__": f"{H}/run.py", "__name__": "p100"}
exec(open(f"{H}/run.py").read().split('\nif "--pool" in sys.argv')[0], ns)
ns["setup"]()
lab = json.load(open(f"{H}/result_band1.json"))["labels"]
rej = sorted(tuple(x.rsplit(" ", 1)) for x, v in lab.items() if v == "not_relevant"
             and not os.path.exists(ns["path"]("judge", "opus", *x.rsplit(" ", 1))))
sample = random.Random(20261215).sample(rej, N)


def one(a):
    k, ds = a
    try:
        ns["ensure_files"](ds)
        r = ns["parse"](ns["claude"]("opus", ns["jprompt"](k, ds, ns["JUDGE"], True), ns["path"]("sample", "opus", k, ds), ns["tool"](ds)), f"sample {k} {ds}")
    except ns["Halt"] as e:
        return k, ds, None, str(e)
    ans = ns["answers"](r, k)
    rs = ns["answers"](ns["parse"](json.load(open(ns["path"]("judge", "sonnet", k, ds)))["result"], ""), k)
    return k, ds, ns["label"](k, ans), {"opus": ans, "sonnet": rs}


with ThreadPoolExecutor(4) as ex:
    res = list(ex.map(one, sample))
done = [r for r in res if r[2]]
c = Counter(r[2] for r in done)
cost = sum(json.load(open(ns["path"]("sample", "opus", k, ds))).get("total_cost_usd") or 0 for k, ds, l, _ in done)
print(f"Sonnet-only rejections: {len(rej)}; sampled {N}; judged by Opus {len(done)}; Opus labels {dict(c)}; cost ${cost:.2f}")
for k, ds, l, d in res:
    if l != "not_relevant":
        print(" ", k, ds, l, d)
json.dump({"rejections": len(rej), "sample": [{"question": k, "dataset": ds, "opus_label": l, "answers": d} for k, ds, l, d in res]},
          open(f"{H}/sample_check.json", "w"), indent=1, ensure_ascii=False)
