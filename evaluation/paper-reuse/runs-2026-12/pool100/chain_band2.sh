#!/bin/bash
# Band 2: fetch of the datasets of bands 1-2 (up to three passes), merge of the tables,
# a check without model calls, then the judging of bands 1-2 (band 1 is kept) with MAXUSD=50 (agreed 2026-12-15). Stops before the
# judging if a dataset of bands 1-2 lacks its files, its card or its table rows. Log: chain_band2.out
cd "$(dirname "$0")"
log() { echo "$(date '+%F %H:%M') $*"; }
log "chain for band 2 started"
for try in 1 2 3; do
  python3 fetch_files.py --upto 2 --workers 4 > fetch_band2_pass$try.out 2>&1
  s=$(python3 fetch_files.py --status | sed -n 2p); log "pass $try: $s"
  [ "$(echo "$s" | awk '{print $3}')" = "$(echo "$s" | awk '{print $5}')" ] && break
done
python3 fetch_files.py --merge || { log "merge failed, no judging"; exit 1; }
python3 - <<'P' || { log "check failed, no judging"; exit 1; }
import json, os, sqlite3, sys
R = os.path.dirname(os.getcwd()); CA = f"{R}/cards_run"
ds = sorted({d for _, d, b in json.load(open("pool.json"))["pairs"] if b <= 2})
db = sqlite3.connect(f"file:{CA}/meta.sqlite?mode=ro", uri=True)
have = {r[0] for r in db.execute("select distinct dataset from meta")}
bad = {d: [w for w, ok in (("card", os.path.exists(f"{CA}/cards/{d}.md")), ("files", os.path.exists(f"{CA}/mirror/{d}.tar.gz")),
                           ("table", d in have)) if not ok] for d in ds}
bad = {d: w for d, w in bad.items() if w}
print(f"bands 1-2: {len(ds)} datasets, {len(bad)} with something missing: {bad}")
sys.exit(1 if bad else 0)
P
log "check passed, judging band 2"
MAXUSD=50 PAR=4 python3 run.py --judge --upto 2 > judge_band2.out 2>&1
log "judging ended: $(tail -2 judge_band2.out | tr '\n' ' ')"
python3 run.py --report > report_band2.out 2>&1
log "report written"
