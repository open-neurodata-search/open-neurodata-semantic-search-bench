"""Stage 0: clone the GitHub repositories a paper links, pin the commit, keep only code and text.
Untrusted: nothing from a repository is ever run; no submodules, no hooks, .git removed after the commit is read.
Kept: scripts, notebooks (code cells only, as <name>.ipynb.txt), configs and text files up to 300 kB each.
Writes repos/<paper>/<owner>__<repo>/ and repos.json. Resumable. Usage: python3 repos.py PMC... [PMC...]"""
import json, os, re, shutil, subprocess, sys

H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
KEEP = {".py", ".m", ".r", ".jl", ".sh", ".bash", ".ipynb", ".rmd", ".md", ".rst", ".txt", ".yml", ".yaml", ".toml", ".cfg",
        ".ini", ".json", ".c", ".cpp", ".h", ".f90", ".stan", ".do", ".sps", ".sas", ".pl", ".lua", ".tex", ""}
CAP = 300_000
LOG = f"{H}/repos.json"
log = json.load(open(LOG)) if os.path.exists(LOG) else {}


def links(p):
    t = open(f"{R}/big2/{p}/{p}.checked.txt").read()
    out = []
    for m in re.findall(r"github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)", t, re.I):
        o, r = m[0], re.sub(r"(\.git)?[.)]*$", "", m[1])
        if (o, r) not in out:
            out.append((o, r))
    return out


for p in sys.argv[1:]:
    for o, r in links(p):
        key = f"{p} {o}/{r}"
        dest = f"{H}/repos/{p}/{o}__{r}"
        if key in log and (log[key].get("error") or os.path.isdir(dest)):
            print(key, "kept"); continue
        tmp = dest + ".part"; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(os.path.dirname(dest), exist_ok=True)
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_LFS_SKIP_SMUDGE="1")
        c = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "clone", "--depth", "1", "--no-recurse-submodules", "--quiet",
                            f"https://github.com/{o}/{r}.git", tmp], capture_output=True, text=True, env=env, timeout=1800)
        if c.returncode:
            log[key] = {"error": c.stderr.strip()[-200:]}; print(key, "clone failed:", log[key]["error"])
            shutil.rmtree(tmp, ignore_errors=True); json.dump(log, open(LOG, "w"), indent=1); continue
        sha = subprocess.run(["git", "-C", tmp, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        date = subprocess.run(["git", "-C", tmp, "log", "-1", "--format=%cI"], capture_output=True, text=True).stdout.strip()
        shutil.rmtree(f"{tmp}/.git", ignore_errors=True)
        kept = dropped = 0
        for d, ds, fs in os.walk(tmp):
            for f in fs:
                q = os.path.join(d, f); ext = os.path.splitext(f)[1].lower()
                if os.path.islink(q) or ext not in KEEP:
                    os.remove(q); dropped += 1; continue
                if ext == ".ipynb":
                    try:
                        cells = json.load(open(q, errors="replace")).get("cells", [])
                        src = "\n\n".join(f"# [{c.get('cell_type')} cell {i}]\n" + "".join(c.get("source", [])) for i, c in enumerate(cells, 1))
                        open(q + ".txt", "w").write(src[:CAP]); kept += 1
                    except Exception:
                        dropped += 1
                    os.remove(q); continue
                if os.path.getsize(q) > CAP or b"\0" in open(q, "rb").read(4096):
                    os.remove(q); dropped += 1
                else:
                    kept += 1
        os.replace(tmp, dest)
        log[key] = {"commit": sha, "commit_date": date, "files_kept": kept, "files_dropped": dropped}
        json.dump(log, open(LOG, "w"), indent=1)
        print(key, log[key], flush=True)
