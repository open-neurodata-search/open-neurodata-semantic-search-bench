#!/bin/bash
# The questions for the engines of round 2026-12b.   open_questions.sh demo|round CATALOGUE.tsv OUT
# demo: 20 made-up searches (make_set.py demo). round: digest-1b.age next to this file, stops unless it is the set digest-1b.txt names; needs AGE_KEY.
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd)
case $1 in
  demo) python3 "$H/make_set.py" demo "$2" "$3" ;;
  round) "$H/../seal.sh" open "$H/digest-1b.age" "$3" && python3 "$H/../digest.py" check "$3" "$H/digest-1b.txt" ;;
  *) sed -n 2,3p "$0"; exit 2 ;;
esac
