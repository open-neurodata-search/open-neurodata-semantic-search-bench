#!/bin/bash
# Encrypt a folder for the round's key, or open it again. Everything that names papers or holds questions, labels or
# transcripts leaves the runner only sealed. The public key is in this folder (age.pub); the private one is the secret
# AGE_KEY of the GitHub environment `bench` and is published at the reveal.
#   seal.sh seal DIR FILE.age      seal.sh open FILE.age DIR      (open reads the private key from AGE_KEY)
set -euo pipefail   # a failed tar must not leave a sealed file that looks fine
HERE=$(cd "$(dirname "$0")" && pwd)
case $1 in
  seal) [ -s "$HERE/age.pub" ] || { echo "no age.pub: make the round's key first"; exit 2; }
        tar -C "$2" -czf - . | age -R "$HERE/age.pub" -o "$3"; sha256sum "$3" ;;
  open) mkdir -p "$3"; umask 077; k=$(mktemp); trap 'rm -f "$k"' EXIT; printf '%s\n' "$AGE_KEY" > "$k"
        age -d -i "$k" "$2" | tar -C "$3" -xzf - ;;
  *) sed -n 2,6p "$0"; exit 2 ;;
esac
