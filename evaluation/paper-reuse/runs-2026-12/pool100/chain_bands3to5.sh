#!/bin/bash
# Bands 3 to 5 behind band 2 (agreed 2026-12-15): per band fetch (up to three passes; datasets failing only on files
# that answer 404 at the source are built without them), merge, check without model calls, judging, report.
# Disk: unpacked copies in mirror/ are removed before each band; stop when fewer than 8 GB are free.
# Total cap $100 for the judging of bands 3-5. Stop rule: stop after a band with fewer than 5 relevant or partially
# relevant datasets (band 2 included). Log: chain_bands3to5.out. Usage: chain_bands3to5.sh <pid of chain_band2.sh>
cd "$(dirname "$0")"
log() { echo "$(date '+%F %H:%M') $*"; }
band() { python3 - "$1" "$2" <<'P'
import sys
for l in open(sys.argv[2]):
    f = [x.strip() for x in l.split("|")]
    if f[0] == sys.argv[1] and len(f) > 6:
        r, p, u = [int(x) for x in f[6].split("/")]
        print(r + p, f[4].lstrip("$"), f[3], f[2])
P
}
while kill -0 "$1" 2>/dev/null; do sleep 30; done
grep -q "report written" chain_band2.out || { log "band 2 did not finish, stop"; exit 1; }
read found cost done pairs < <(band 2 report_band2.out)
log "band 2: $done of $pairs pairs, found $found, cost \$$cost"
[ "$done" = "$pairs" ] || { log "band 2 incomplete, stop"; exit 1; }
[ "$found" -ge 5 ] || { log "stop rule: band 2 found fewer than 5"; exit 0; }
spent=0
clean() { find mirror -mindepth 1 -maxdepth 1 -name 'ds*' -exec rm -rf {} +; }  # unpacked copies; the packed files stay in cards_run/mirror
for N in 3 4 5; do
  clean
  free=$(df --output=avail -BG . | tail -1 | tr -dc 0-9)
  [ "$free" -ge 8 ] || { log "band $N: only ${free} GB free on the disk, stop before fetching"; exit 1; }
  for try in 1 2 3; do
    python3 fetch_files.py --upto $N --workers 4 > fetch_band${N}_pass$try.out 2>&1
    s=$(python3 fetch_files.py --status | sed -n ${N}p); log "band $N pass $try: $s"
    [ "$(echo "$s" | awk '{print $3}')" = "$(echo "$s" | awk '{print $5}')" ] && break
  done
  if [ "$(echo "$s" | awk '{print $3}')" != "$(echo "$s" | awk '{print $5}')" ]; then
    allow=$(python3 allow404.py fetch_band${N}_pass3.out); log "band $N: files gone at the source for: $allow"
    [ -n "$allow" ] && ALLOW_FAILED=$allow python3 fetch_files.py --upto $N --workers 4 > fetch_band${N}_pass4.out 2>&1
    s=$(python3 fetch_files.py --status | sed -n ${N}p); log "band $N after pass 4: $s"
  fi
  python3 fetch_files.py --merge || { log "merge failed, stop"; exit 1; }
  N=$N python3 - <<'P' || { log "band $N: check failed, no judging"; exit 1; }
import json, os, sqlite3, sys
N = int(os.environ["N"]); R = os.path.dirname(os.getcwd()); CA = f"{R}/cards_run"
ds = sorted({d for _, d, b in json.load(open("pool.json"))["pairs"] if b <= N})
db = sqlite3.connect(f"file:{CA}/meta.sqlite?mode=ro", uri=True)
have = {r[0] for r in db.execute("select distinct dataset from meta")}
bad = {d: [w for w, ok in (("card", os.path.exists(f"{CA}/cards/{d}.md")), ("files", os.path.exists(f"{CA}/mirror/{d}.tar.gz")),
                           ("table", d in have)) if not ok] for d in ds}
bad = {d: w for d, w in bad.items() if w}
print(f"bands 1-{N}: {len(ds)} datasets, {len(bad)} with something missing: {bad}")
sys.exit(1 if bad else 0)
P
  left=$(python3 -c "print(round(100 - $spent, 2))")
  log "band $N: check passed, judging with \$$left left of the cap"
  MAXUSD=$left PAR=4 python3 run.py --judge --upto $N > judge_band$N.out 2>&1
  python3 run.py --report > report_band$N.out 2>&1
  read found cost done pairs < <(band $N report_band$N.out)
  spent=$(python3 -c "print(round($spent + $cost, 2))")
  log "band $N: $done of $pairs pairs, found $found, cost \$$cost, spent \$$spent of 100; $(tail -1 judge_band$N.out)"
  [ "$done" = "$pairs" ] || { log "band $N incomplete (cap or usage limit), stop"; exit 0; }
  [ "$found" -ge 5 ] || { log "stop rule: band $N found fewer than 5"; exit 0; }
done
clean
log "bands 3 to 5 done"
