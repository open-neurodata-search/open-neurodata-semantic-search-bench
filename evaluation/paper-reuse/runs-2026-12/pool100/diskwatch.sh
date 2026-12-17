#!/bin/bash
# Stops the chain scripts and their fetch when fewer than 5 GB are free on the disk. Log: diskwatch.out
cd "$(dirname "$0")"
while pgrep -f "^/bin/bash ./chain_band" > /dev/null; do
  free=$(df --output=avail -BG . | tail -1 | tr -dc 0-9)
  if [ "$free" -lt 5 ]; then
    echo "$(date '+%F %H:%M') only ${free} GB free: stopping the chains and the fetch"
    pkill -f "^/bin/bash ./chain_band"; pkill -f "python3 fetch_files.py --upto"; pkill -f "metadata_table/fetch_meta.py"; pkill -f "metadata_table/build_table.py"
    exit 1
  fi
  sleep 20
done
echo "$(date '+%F %H:%M') chains ended, watch ended"
