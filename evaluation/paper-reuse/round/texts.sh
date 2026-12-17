#!/bin/bash
# The checked texts of the papers leave the question writer's folder before it is sealed for the round's key, because that
# key is published. Their hashes stay behind.
#   texts.sh out Q_DIR TEXTS_DIR       move Q_DIR/checked/*.checked.txt to TEXTS_DIR, write Q_DIR/checked/checked.sha256
#   texts.sh back Q_DIR TEXTS_DIR      put them back, to go on with a stopped run
set -euo pipefail
Q=$2; mkdir -p "$3" "$Q/checked"; T=$(cd "$3" && pwd)
case $1 in
  out) find "$Q/checked" -name '*.checked.txt' -exec mv -t "$T" {} +
       (cd "$T" && find . -name '*.checked.txt' -printf '%f\n' | sort | xargs -r sha256sum --) > "$Q/checked/checked.sha256"
       echo "$(wc -l < "$Q/checked/checked.sha256") checked texts kept apart" ;;
  back) find "$T" -name '*.checked.txt' -exec mv -t "$Q/checked" {} + ;;
  *) sed -n 2,6p "$0"; exit 2 ;;
esac
