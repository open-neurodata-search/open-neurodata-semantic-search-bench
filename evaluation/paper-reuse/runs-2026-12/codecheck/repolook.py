"""Read-only look into one cloned repository (untrusted text, never executed).
Usage: repolook.py REPODIR list [prefix] | read PATH [first_line] [lines] | grep TEXT
REPODIR is fixed per call by the runner, so an agent sees only its repository."""
import os, sys

MAX = 16000


def out(s):
    print(s[:MAX] + (f"\n[cut at {MAX} characters]" if len(s) > MAX else ""))


def files(root):
    for d, _, fs in os.walk(root):
        for f in sorted(fs):
            yield os.path.relpath(os.path.join(d, f), root)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    root, cmd, a = os.path.realpath(sys.argv[1]), sys.argv[2], sys.argv[3:]
    if cmd == "list":
        pre = a[0] if a else ""
        out("\n".join(f"{p}  ({sum(1 for _ in open(os.path.join(root, p), errors='replace'))} lines)"
                      for p in sorted(files(root)) if p.startswith(pre)) or "no files")
    elif cmd == "read" and a:
        p = os.path.realpath(os.path.join(root, a[0]))
        if not p.startswith(root + os.sep) or not os.path.isfile(p):
            sys.exit("no such file in this repository")
        first = int(a[1]) if len(a) > 1 else 1; n = int(a[2]) if len(a) > 2 else 400
        lines = open(p, errors="replace").read().split("\n")
        out("\n".join(f"{i}: {l}" for i, l in enumerate(lines[first - 1:first - 1 + n], first))
            + (f"\n[{len(lines)} lines in all]" if len(lines) > first - 1 + n else ""))
    elif cmd == "grep" and a:
        t = " ".join(a).lower(); hits = []
        for p in sorted(files(root)):
            for i, l in enumerate(open(os.path.join(root, p), errors="replace"), 1):
                if t in l.lower():
                    hits.append(f"{p}:{i}: {l.strip()[:300]}")
        out("\n".join(hits) or "no match")
    else:
        sys.exit(__doc__)


main()
