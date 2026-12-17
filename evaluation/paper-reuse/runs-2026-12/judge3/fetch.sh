#!/bin/bash
# Fetch the used datasets not yet in mirror/ in 6 parallel shards, then merge into mirror/.
cd "$(dirname "$0")"
arr=($(grep -v -x -f <(python3 -c "import json;print('\n'.join(json.load(open('mirror/fetch_log.json'))))") used_datasets.txt))
for k in 0 1 2 3 4 5; do
  part=(); for ((j=k;j<${#arr[@]};j+=6)); do part+=(${arr[$j]}); done
  [ ${#part[@]} -gt 0 ] && ../judge1/.venv/bin/python -I ../judge1/code/fetch_meta.py catalogue.tsv shard$k "${part[@]}" > fetch_shard$k.out 2>&1 &
done
wait
python3 - <<'PY'
import json, glob, os, shutil
log = json.load(open("mirror/fetch_log.json"))
for s in sorted(glob.glob("shard*/")):
    l = json.load(open(f"{s}fetch_log.json"))
    for ds in l:
        shutil.move(f"{s}{ds}", f"mirror/{ds}"); log[ds] = l[ds]
    os.remove(f"{s}fetch_log.json"); os.rmdir(s)
json.dump(log, open("mirror/fetch_log.json", "w"), indent=1)
print(len(log), "in log; failures:", {d: r["failed"] for d, r in log.items() if r.get("failed")})
PY
