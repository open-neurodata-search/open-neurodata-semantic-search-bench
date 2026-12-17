#!/bin/sh
# The keyword baseline: Lucene BM25 from the Anserini jar with default settings over the cards, the sentence as the query.
#   bm25.sh SETS_DIR SET CARDS_DIR OUT K
# The jar comes from Maven Central and has to match the hash below. Needs Java 21 and python3-yaml. JAR names a local copy.
set -eu
V=2.4.0; SHA=f08cb2f36401899e59288620328a5f258b990bf9488ed11134ab4434633d7d90
JAR=${JAR:-/tmp/anserini-$V-fatjar.jar}
[ -f "$JAR" ] || curl -sSfL -o "$JAR" "https://repo1.maven.org/maven2/io/anserini/anserini/$V/anserini-$V-fatjar.jar"
echo "$SHA  $JAR" | sha256sum -c - >/dev/null || { echo "the Anserini jar is not the expected file"; exit 1; }
python3 "$(dirname "$0")/../../run_engine.py" --engine bm25-anserini --opt "jar=$JAR" --set "$2" --sets "$1" --cards "$3" --out "$4" --k "$5"
