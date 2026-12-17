#!/bin/sh
# Fetch digest 1 or 2 and its sealed files from a round-digests run, and stop unless the digest carries that
# workflow's attestation and the files are the ones it names.
#   open_digest.sh 1|2 RUN_ID OUT        writes OUT/ and digest-N.txt. Needs GH_TOKEN, AGE_KEY, python3-yaml
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
gh run download "$2" -R "$GITHUB_REPOSITORY" -n "digest-$1" -D "dl-digest-$1"
gh attestation verify "dl-digest-$1/digest-$1.txt" -R "$GITHUB_REPOSITORY" \
  --signer-workflow "$GITHUB_REPOSITORY/.github/workflows/round-digests.yml" >/dev/null
"$HERE/seal.sh" open "dl-digest-$1/digest-$1.age" "$3"
cp "dl-digest-$1/digest-$1.txt" .
python3 "$HERE/digest.py" check "$3" "digest-$1.txt"
