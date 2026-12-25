#!/bin/bash
# Encrypt a folder for one of the round's two keys, or open it again. Everything that names papers or holds questions,
# labels, transcripts or paper texts leaves the runner only sealed.
#   seal.sh seal DIR FILE.age            for the round's key, age.pub. Its private part is published at the reveal
#   seal.sh seal DIR FILE.age papers     for the paper key, age-papers.pub. It is never published: full texts of papers,
#                                        whose licences may not allow passing them on
#   seal.sh open FILE.age DIR            with the private keys in AGE_KEY and, where a step needs it, AGE_PAPERS_KEY
#   seal.sh stream FILE.age              the opened archive (tar.gz) to stdout, nothing written to disk
set -euo pipefail   # a failed tar must not leave a sealed file that looks fine
HERE=$(cd "$(dirname "$0")" && pwd)
case $1 in
  seal) case ${4:-} in "") pub=age.pub ;; papers) pub=age-papers.pub ;; *) echo "unknown key $4"; exit 2 ;; esac
        [ -s "$HERE/$pub" ] || { echo "no $pub: make the round's keys first"; exit 2; }
        if cmp -s "$HERE/age.pub" "$HERE/age-papers.pub"; then echo "both keys are the same"; exit 2; fi
        tar -C "$2" -czf - . | age -R "$HERE/$pub" -o "$3"; sha256sum "$3" ;;
  open) mkdir -p "$3"; umask 077; k=$(mktemp); trap 'rm -f "$k"' EXIT; printf '%s\n' "${AGE_KEY:-}" "${AGE_PAPERS_KEY:-}" > "$k"
        age -d -i "$k" "$2" | tar -C "$3" -xzf - ;;
  stream) umask 077; k=$(mktemp); trap 'rm -f "$k"' EXIT; printf '%s\n' "${AGE_KEY:-}" "${AGE_PAPERS_KEY:-}" > "$k"; age -d -i "$k" "$2" ;;
  *) sed -n 2,9p "$0"; exit 2 ;;
esac
