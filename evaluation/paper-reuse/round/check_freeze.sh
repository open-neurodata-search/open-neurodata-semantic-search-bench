#!/bin/sh
# Stop unless BIDS-Eye was frozen when the seed was made, and nothing of the freeze has changed since.
#   check_freeze.sh SEED        SEED: the merge commit of run A's prompts. Needs the full git history
# The seed decides which papers are read first, so a version fixed after it could have been tuned on them.
set -eu
cd "$(dirname "$0")/.."
git merge-base --is-ancestor "$1" HEAD || { echo "the seed is not a commit of this branch"; exit 1; }
for f in round/bidseye_freeze.txt round/bidseye.env seen_papers.txt; do
  git cat-file -e "$1:./$f" 2>/dev/null || { echo "$f did not exist when the seed was made"; exit 1; }
  git diff --quiet "$1" -- "$f" || { echo "$f changed after the seed was made"; exit 1; }
done
grep -qxE 'commit [0-9a-f]{40}' round/bidseye_freeze.txt && grep -qxE 'index_sha256 [0-9a-f]{64}' round/bidseye_freeze.txt \
  || { echo "bidseye_freeze.txt: needs the lines 'commit <40 hex>' and 'index_sha256 <64 hex>'"; exit 1; }
echo "BIDS-Eye frozen before the seed: $(tr '\n' ' ' < round/bidseye_freeze.txt)"
