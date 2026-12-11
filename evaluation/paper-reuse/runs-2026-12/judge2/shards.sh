#!/bin/bash
# Fetch the drawn datasets not yet in mirror/fetch_log.json in 6 parallel shards, each in its own out dir; merged afterwards.
cd "$(dirname "$0")"
arr=($(awk -F'\t' '!/^#/{print $2}' draw.tsv | sort -u | grep -v -x -f <(python3 -c "import json;print('\\n'.join(json.load(open('mirror/fetch_log.json'))))")))
for k in 0 1 2 3 4 5; do
  part=(); for ((j=k;j<${#arr[@]};j+=6)); do part+=(${arr[$j]}); done
  mkdir -p shard$k
  ../judge1/.venv/bin/python -I ../judge1/code/fetch_meta.py catalogue.tsv shard$k "${part[@]}" > fetch_shard$k.out 2>&1 &
done
wait
echo "all shards ended"
