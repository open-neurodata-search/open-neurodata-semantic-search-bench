#!/bin/bash
# One look at judging runs that may have stopped on the plan's usage limit (workflow round-resume).   resume.sh RUN...
# Re-runs a run's failed jobs when all of this holds: it ended without success, at least 30 minutes ago; a failed job says in
# its log that it stopped on the usage limit; it has had fewer than 40 attempts. A job that reached its budget is no reason to go
# on, and neither is another failure: a person must look at it. Starts no new run and changes no cap: a job counts the calls of
# its earlier attempts. Prints the jobs' count lines only. Exit 0: a run is still going or may be re-run later. Exit 3: nothing left to watch.
set -uo pipefail
# The logs come by curl: gh from 2.106 on (or a little earlier) refuses to print a log with colour codes, and until 26 Dec 2026 that error was
# hidden and read as "no usage limit". A log that can't be read now keeps the run on the watch.
log() { printf 'Authorization: Bearer %s\n' "${GH_TOKEN:-$(gh auth token)}" | curl -sSfL --retry 3 -H @- "https://api.github.com/repos/$R/actions/jobs/$1/logs"; }
R=$GITHUB_REPOSITORY; MOST=${MOST:-40}; open=0
for RUN in "$@"; do
  [[ "$RUN" =~ ^[0-9]+$ ]] || { echo "not a run id"; continue; }
  s=$(gh run view "$RUN" -R "$R" --json status,conclusion,attempt,updatedAt --jq '"\(.status) \(if .conclusion == "" then "none" else .conclusion end) \(.attempt) \(.updatedAt)"') \
    || { echo "run $RUN: no answer from GitHub, asked again later"; open=1; continue; }
  read -r status conclusion attempt updated <<< "$s"
  echo "run $RUN: $status $conclusion, attempt $attempt"
  [ "$status" = completed ] || { open=1; continue; }
  [ "$conclusion" != success ] || { echo "  finished"; continue; }
  [ "$attempt" -lt "$MOST" ] || { echo "  $MOST attempts: a person must look at it"; continue; }
  limit=0; unread=0
  while read -r job name; do
    text=$(log "$job") || { echo "  $name: the log can't be read"; unread=1; continue; }
    line=$(grep -aE "[0-9]+ calls made" <<< "$text" | tail -1 | cut -c30-200)
    echo "  $name: ${line:-no count line}"
    case "$line" in *"usage limit"*) limit=1 ;; esac
  done < <(gh run view "$RUN" -R "$R" --json jobs --jq '.jobs[] | select(.conclusion == "failure") | "\(.databaseId) \(.name)"')
  [ $limit = 1 ] || [ $unread = 0 ] || { echo "  asked again later"; open=1; continue; }
  [ $limit = 1 ] || { echo "  no job stopped on the usage limit: a person must look at it"; continue; }
  open=1; age=$(( $(date +%s) - $(date -d "$updated" +%s) ))
  [ "$age" -ge 1800 ] || { echo "  ended $((age / 60)) minutes ago: waiting for 30"; continue; }
  gh run rerun "$RUN" -R "$R" --failed && echo "  failed jobs re-run"
done
[ $open = 1 ] || exit 3
