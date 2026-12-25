#!/bin/bash
# One run of round 2026-12b: the right input for each engine, 100 results per question, only datasets of the catalogue.
#   run_engine_b.sh RUN SETS_DIR CARDS_DIR OUT          RUN: a name of analyse.py's MAIN or EXTRA except BIDS-Eye, which bidseye.sh runs on the sentences
# The openneuro runs need the local copy (openneuro_search/start.sh), bm25 Java 21, embedding sentence-transformers.
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd); E=$H/../../..; SET=openneuro-paper-reuse-2026-12b; RUN=$1; SETS=$2; CARDS=$3; OUT=$4; PY=${PYTHON:-python3}
case $RUN in
  bm25|embedding-keywords) F=keywords ;; embedding|bm25-sentence) F=question ;;
  openneuro-all) F=request_all ;; openneuro-reliable) F=request_reliable ;; openneuro-plain) F=request_plain ;; *) sed -n 2,4p "$0"; exit 2 ;;
esac
case $RUN in
  bm25*) V=2.4.0; SHA=f08cb2f36401899e59288620328a5f258b990bf9488ed11134ab4434633d7d90; JAR=${JAR:-/tmp/anserini-$V-fatjar.jar}   # as in bm25.sh
    [ -f "$JAR" ] || curl -sSfL --retry 8 --retry-all-errors -o "$JAR" "https://repo1.maven.org/maven2/io/anserini/anserini/$V/anserini-$V-fatjar.jar"
    echo "$SHA  $JAR" | sha256sum -c - >/dev/null || { echo "the Anserini jar is not the expected file"; exit 1; }
    X=(--engine bm25-anserini --opt "jar=$JAR" --cards "$CARDS") ;;
  embedding*) X=(--engine embedding --opt model=BAAI/bge-base-en-v1.5 --opt revision=a5beb1e3e68b9ab74eb54cfd186867f64f240e1a --opt device=cpu --cards "$CARDS"
    --opt "query_prefix=Represent this sentence for searching relevant passages: " ${VECTORS:+--opt "vectors=$VECTORS"}) ;;      # as in round-engines.yml
  openneuro*) X=(--engine "$H/openneuro_engine.py:OpenNeuro" --opt "catalogue=$SETS/$SET/catalogue.txt") ;;
esac
"$PY" "$E/run_engine.py" "${X[@]}" --query-field "$F" --set "$SET" --sets "$SETS" --out "$OUT" --k 100
