"""Extra numbers for the harm pass: either-kind share, intervals (Wilson, paper-cluster bootstrap),
and Step 3's term check rerun on the v2 flags. No model calls."""
import glob, json, math, os, random, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{R}/harm"); sys.path.insert(0, f"{R}/audit")
from run import flags, parse
import audit_blanking as A

qs, lab = [], {}
for f in sorted(glob.glob(f"{R}/big2/*/review_v2.raw")):
    p = os.path.basename(os.path.dirname(f)); v2 = parse(open(f).read())
    for run in ("run1", "run2"):
        for qi, _ in enumerate(v2.get(run) or []):
            qs.append((p, f"{run}-q{qi}"))
    for t in "ab":
        h = f"{R}/big2/{p}/harm_{t}.raw"
        if os.path.exists(h):
            for x in parse(open(h).read())["labels"]:
                lab[(p, t, x["id"])] = x["harm"]
n = len(qs)
def qset(t, kinds):
    return {(p, i.rsplit("-e", 1)[0]) for (p, tt, i), h in lab.items() if tt == t and h in kinds}
def wilson(k, n, z=1.96):
    c = (k + z*z/2) / (n + z*z); w = z * math.sqrt(k*(n-k)/n + z*z/4) / (n + z*z); return c - w, c + w
def cluster(s):
    papers = sorted({p for p, _ in qs}); byp = {p: [q for q in qs if q[0] == p] for p in papers}
    rng = random.Random(0); vals = []
    for _ in range(10000):
        pick = [rng.choice(papers) for _ in papers]; qq = [q for p in pick for q in byp[p]]
        vals.append(sum(q in s for q in qq) / len(qq))
    vals.sort(); return vals[249], vals[9749]
for name, kinds in [("narrows", {"narrows"}), ("narrows or describes", {"narrows", "describes_chosen_dataset"})]:
    for t in "ab":
        s = qset(t, kinds); k = len(s)
        lo, hi = wilson(k, n); clo, chi = cluster(s)
        print(f"{name} pass {t}: {k}/{n} = {k/n:.0%}  Wilson {lo:.0%}-{hi:.0%}  paper-cluster bootstrap {clo:.0%}-{chi:.0%}  papers {len({p for p,_ in s})}")

cnt = {"checked": 0, "blanked_only": 0, "original_only": 0, "nowhere": 0}; hidden = []
for p in sorted({p for p, _ in qs}):
    d = f"{R}/big2/{p}"
    checked, blanked, orig = (open(f"{d}/{x}").read() for x in (f"{p}.checked.txt", "blanked.txt", "text.txt"))
    for fl in flags(p):
        src, ts = A.terms(str(fl["detail"]))
        where = {t: ("checked" if A.found(t, checked) else "blanked_only" if A.found(t, blanked)
                     else "original_only" if A.found(t, orig) else "nowhere") for t in ts}
        for v in where.values(): cnt[v] += 1
        if any(v in ("blanked_only", "original_only") for v in where.values()):
            hidden.append((p, fl["id"], fl["detail"], where))
print("v2 flag terms:", cnt, "| flags with a term hidden by blanking:", len(hidden))
for h in hidden: print("  ", h)
