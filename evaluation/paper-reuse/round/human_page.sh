#!/bin/bash
# Make the page for the 100 human labels on the builder's computer, after the pooled judging and before digest 2.
#   human_page.sh QUESTIONS_RUN POOL_LABELS_RUN CARDS_RELEASE SEED PAGE.html
# Needs gh (logged in), age, python3-yaml and the round's private key in AGE_KEY. The models' labels are opened only in a
# temporary folder that is deleted at the end; nothing of them is shown.
set -euo pipefail
[ $# = 5 ] || { sed -n 2,5p "$0"; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd); R=${GITHUB_REPOSITORY:-open-neurodata-search/open-neurodata-semantic-search-bench}
umask 077; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
get() { gh run download "$1" -R "$R" -n "$2" -D "$T/dl-$2"; "$HERE/seal.sh" open "$T/dl-$2/$2.age" "$T/$2"; }
get "$1" pool
get "$2" labels
gh release download "$3" -R "$R" -p cards.tar.gz -p SHA256SUMS -D "$T"
(cd "$T" && grep ' cards.tar.gz$' SHA256SUMS | sha256sum -c - && tar -xzf cards.tar.gz)
python3 "$HERE/human.py" "$T/pool/pool.jsonl" "$T/labels/labels.jsonl" "$T/cards" "$5" --seed "$4"
