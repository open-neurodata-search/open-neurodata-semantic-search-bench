"""Step 4: an agent writes the prompts of the round. Run twice, as run A and run B.

Usage: instructions.py INPUTS_DIR OUT_DIR
INPUTS_DIR: the downloaded guidelines and repository files (.txt, .md), recorded with their hashes.
Writes OUT_DIR/collect.md, judge.md, attack.md and inputs.sha256. The output is checked for form only: three texts,
and the three lookup tools named in the judging prompt. It is public, unlike everything the later steps write.
"""
import hashlib
import os
import re
import sys

import yaml

from agent import Agent, last_json

HERE = os.path.dirname(os.path.abspath(__file__))


def task_statement(protocol):
    """The quoted block after 'Task statement' in PROTOCOL.md, unchanged but for the quote marks."""
    m = re.search(r"\*\*Task statement,\*\*.*?\n\n((?:>.*\n)+)", protocol, re.S)
    if not m:
        sys.exit("no task statement in PROTOCOL.md")
    return "\n".join(line[1:].strip() for line in m.group(1).splitlines())


def main(inputs, out):
    cfg = yaml.safe_load(open(f"{HERE}/config.yaml"))
    os.makedirs(out, exist_ok=True)
    parts, hashes = [task_statement(open(f"{HERE}/../PROTOCOL.md").read())], []
    for f in sorted(os.listdir(inputs)):
        data = open(os.path.join(inputs, f), "rb").read()
        hashes.append(f"{hashlib.sha256(data).hexdigest()}  {f}")
        parts.append(f"=== INPUT FILE {f} ===\n{data.decode('utf-8', 'replace')}")
    open(f"{out}/inputs.sha256", "w").write("\n".join(hashes) + "\n")
    agent = Agent(out, cfg["effort"])
    got = last_json(agent.call("instructions", cfg["instructions"], "\n\n".join(parts)), "collect") or {}
    bad = [k for k in ("collect", "judge", "attack") if not isinstance(got.get(k), str) or len(got[k]) < 200]
    if bad or not all(t in got["judge"] for t in ("query_table", "list_files", "read_file")):
        sys.exit(f"rejected: {bad or 'the judge prompt does not name the three tools'}. The transcript is kept; write down why and run again.")
    for k in ("collect", "judge", "attack"):
        open(f"{out}/{k}.md", "w").write(got[k].strip() + "\n")
    print("three prompts written;", agent.summary())


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
