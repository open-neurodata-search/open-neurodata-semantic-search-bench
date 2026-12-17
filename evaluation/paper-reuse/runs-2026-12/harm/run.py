"""Harm-only pass: label each v2 'invented' entry as narrows / describes_chosen_dataset / none.

The v2 flags are held fixed. Inputs: the paper as the writer saw it, both runs' questions, the flagged entries.
Writes big2/<PMCID>/harm_<tag>.json (CLI output) and harm_<tag>.raw. Never overwrites.
Usage: python3 run.py TAG [PMCID ...]   (TAG e.g. a or b; default papers: those with v2 invented flags)
"""
import glob, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

def _empty_cwd(base, _made={}):
    """A fresh empty folder inside the runs folder for the CLI to start in; removed when the script ends."""
    if base not in _made:
        import atexit, shutil, tempfile
        _made[base] = tempfile.mkdtemp(prefix=".cwd_", dir=base)
        atexit.register(shutil.rmtree, _made[base], True)
    return _made[base]

RUNS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROMPT = open(f"{RUNS}/harm/harm_prompt.txt").read()


def parse(raw):
    s = raw[raw.find("{"): raw.rfind("}") + 1]
    try:
        return json.loads(s)
    except Exception:
        return json.loads(re.sub(r",\s*([}\]])", r"\1", s))


def flags(p):
    v2 = parse(open(f"{RUNS}/big2/{p}/review_v2.raw").read())
    out = []
    for run in ("run1", "run2"):
        for qi, q in enumerate(v2.get(run) or []):
            for ei, e in enumerate(q.get("invented") or []):
                out.append({"id": f"{run}-q{qi}-e{ei}", "question": q.get("sentence"),
                            "detail": e.get("detail") if isinstance(e, dict) else e,
                            "type": e.get("type") if isinstance(e, dict) else None})
    return out


def label(args):
    tag, p = args
    d = f"{RUNS}/big2/{p}"
    out = f"{d}/harm_{tag}.json"
    if os.path.exists(out):
        return p, "exists"
    fl = flags(p)
    listing = "\n".join(f'- id {f["id"]}: in the question "{f["question"]}": {f["detail"]}' for f in fl)
    prompt = (PROMPT + "\n\nFLAGGED DETAILS:\n" + listing +
              "\n\nRUN 1 QUESTIONS:\n" + open(f"{d}/questions_r1.yaml").read() +
              "\n\nRUN 2 QUESTIONS:\n" + open(f"{d}/questions_r2.yaml").read() +
              "\n\nTHE PAPER:\n\n" + open(f"{d}/{p}.checked.txt").read())
    env = dict(os.environ, CLAUDE_EFFORT="medium", DISABLE_PROMPT_CACHING="1")
    for attempt in range(3):
        r = subprocess.run(["claude", "-p", "--model", "opus", "--effort", "medium", "--tools", "",
                            "--no-session-persistence", "--strict-mcp-config", "--output-format", "json"],
                           input=prompt, capture_output=True, text=True, cwd=_empty_cwd(RUNS), env=env, timeout=1800)
        try:
            res = json.loads(r.stdout)
            if not res.get("is_error") and res.get("result", "").strip():
                json.dump(res, open(out, "w"))
                open(f"{d}/harm_{tag}.raw", "w").write(res["result"])
                return p, f"ok {len(fl)} flags ${res['total_cost_usd']:.3f}"
        except Exception:
            pass
        open(out + ".err", "w").write((r.stderr or r.stdout)[-500:])
    return p, "failed"


if __name__ == "__main__":
    tag = sys.argv[1]
    papers = sys.argv[2:] or [os.path.basename(os.path.dirname(f)) for f in sorted(glob.glob(f"{RUNS}/big2/*/review_v2.raw"))
                              if flags(os.path.basename(os.path.dirname(f)))]
    with ThreadPoolExecutor(int(os.environ.get("PAR", "4"))) as ex:
        for p, s in ex.map(label, [(tag, p) for p in papers]):
            print(tag, p, s, flush=True)
