#!/bin/bash
# After the running band 1 fetch ends: second fetch pass (datasets new in the rebuilt pool), merge of the tables,
# a check without model calls, then the band 1 judging with MAXUSD=100 (agreed 2026-12-15). Stops before the
# judging if a dataset of band 1 lacks its files, its card or its table rows. Log: chain_band1.out
cd "$(dirname "$0")"
log() { echo "$(date '+%F %H:%M') $*"; }
log "first fetch pass ended 12:41 (1 failed: ds004212), chain started"
for try in 1 2 3; do
  python3 fetch_files.py --upto 1 --workers 4 > fetch_band1_pass2_$try.out 2>&1
  s=$(python3 fetch_files.py --status | head -1); log "pass $try: $s"
  [ "$(echo "$s" | awk '{print $3}')" = "$(echo "$s" | awk '{print $5}')" ] && break
done
python3 fetch_files.py --merge || { log "merge failed, no judging"; exit 1; }
python3 - <<'P' || { log "check failed, no judging"; exit 1; }
import json, os, sqlite3, sys
R = os.path.dirname(os.getcwd()); CA = f"{R}/cards_run"
ds = sorted({d for _, d, b in json.load(open("pool.json"))["pairs"] if b == 1})
db = sqlite3.connect(f"file:{CA}/meta.sqlite?mode=ro", uri=True)
have = {r[0] for r in db.execute("select distinct dataset from meta")}
bad = {d: [w for w, ok in (("card", os.path.exists(f"{CA}/cards/{d}.md")), ("files", os.path.exists(f"{CA}/mirror/{d}.tar.gz")),
                           ("table", d in have)) if not ok] for d in ds}
bad = {d: w for d, w in bad.items() if w}
print(f"band 1: {len(ds)} datasets, {len(bad)} with something missing: {bad}")
sys.exit(1 if bad else 0)
P
log "check passed, judging band 1"
MAXUSD=100 PAR=4 python3 run.py --judge --upto 1 > judge_band1.out 2>&1
log "judging ended: $(tail -2 judge_band1.out | tr '\n' ' ')"
python3 run.py --report > report_band1.out 2>&1
log "report written"
