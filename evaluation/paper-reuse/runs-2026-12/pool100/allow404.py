"""Datasets whose fetch failed only on files that are gone at the source: reads a fetch pass log, tests each
failed file's public address, prints the comma-separated ids for ALLOW_FAILED (all listed files answer 404)."""
import ast, re, subprocess, sys
ok = []
for l in open(sys.argv[1]):
    m = re.search(r"\] (ds\d+) failed: RuntimeError: fetch incomplete: (\[.*)", l)
    if not m:
        continue
    paths = re.findall(r"'([^']+)'", m.group(2))
    if paths and all(subprocess.run(["curl", "-s", "-m", "30", "-o", "/dev/null", "-w", "%{http_code}", f"https://s3.amazonaws.com/openneuro.org/{p}"],
                                    capture_output=True, text=True).stdout.strip() == "404" for p in paths):
        ok.append(m.group(1))
print(",".join(ok))
