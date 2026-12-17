#!/bin/sh
# Frozen BIDS-Eye on the questions: its backend built from the frozen commit, next to a Postgres with its index.
#   bidseye.sh SET_DIR WORK INDEX_DUMP
# bidseye_freeze.txt names the commit and the sha256 of INDEX_DUMP, a pg_dump -Fc of BIDS-Eye's dataset tables.
# bidseye.env holds its feature switches, no secrets. Both are committed before the seed (check_freeze.sh).
# GEMINI_API_KEY is read from the environment. Writes WORK/answers.jsonl and WORK/ranking.jsonl. The engine's log holds questions: it stays in WORK.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd); SET=$1; mkdir -p "$2"; WORK=$(realpath "$2"); DUMP=$(realpath "$3")
for f in bidseye.env bidseye_freeze.txt; do [ -s "$HERE/$f" ] || { echo "missing: round/$f"; exit 2; }; done
COMMIT=$(awk '$1 == "commit" {print $2}' "$HERE/bidseye_freeze.txt")
echo "$(awk '$1 == "index_sha256" {print $2}' "$HERE/bidseye_freeze.txt")  $DUMP" | sha256sum -c - >/dev/null || { echo "the index is not the one fixed before the round"; exit 2; }
SRC=$(mktemp -d); N=bidseye-$$
trap 'docker rm -f $N-db >/dev/null 2>&1 || true; docker network rm $N >/dev/null 2>&1 || true; rm -rf "$SRC"' EXIT
git clone -q https://github.com/paul188/BIDS-Eye "$SRC/repo"
git -C "$SRC/repo" -c advice.detachedHead=false checkout -q $COMMIT
git -C "$SRC/repo" submodule update -q --init BIDS-SQL
[ "$(git -C "$SRC/repo" rev-parse HEAD)" = $COMMIT ]
docker build -q -t bidseye-frozen -f "$SRC/repo/backend/Dockerfile" --build-arg BIDSEYE_COMMIT=$COMMIT "$SRC/repo"
docker network create $N >/dev/null
docker run -d --name $N-db --network $N -e POSTGRES_DB=bids_sql -e POSTGRES_USER=bench -e POSTGRES_PASSWORD=bench postgres:16 >/dev/null
for _ in $(seq 60); do docker exec $N-db pg_isready -q -h 127.0.0.1 -U bench -d bids_sql && break; sleep 2; done
docker exec -i $N-db pg_restore --no-owner --no-privileges -U bench -d bids_sql < "$DUMP" > "$WORK/restore.log" 2>&1 || { echo "restoring the index failed"; exit 1; }
docker exec $N-db psql -q -U bench -d bids_sql -c analyze
OUT=$WORK/out-$(date -u +%Y%m%dT%H%M%S); mkdir "$OUT"; chmod 777 "$OUT"   # a new folder per attempt: the engine runs as another user
for try in 1 2 3; do
  python3 "$HERE/runs.py" ask "$SET" "$WORK"
  cp "$WORK/questions.yaml" "$OUT/questions.yaml"
  docker run --rm --network $N --env-file "$HERE/bidseye.env" -e GEMINI_API_KEY -e BIDSEYE_COMMIT=$COMMIT \
    -e METADATA_DB_HOST=$N-db -e METADATA_DB_PORT=5432 -e METADATA_DB_NAME=bids_sql -e METADATA_DB_USER=bench -e METADATA_DB_PASSWORD=bench \
    -e SESSION_SECRET="$(head -c 48 /dev/urandom | base64 | tr -d '\n')" -e GITHUB_CLIENT_ID=unused -e GITHUB_CLIENT_SECRET=unused -e ALLOW_ANY_GITHUB_USER=true \
    -v "$SRC/repo:/repo:ro" -v "$OUT:/out" bidseye-frozen \
    python /repo/benchmarks/demand/record_run.py --backend-dir /app/backend --queries /out/questions.yaml --prefix "" \
    --out /out/run.json --recording "/out/recording-$try.json" --label "paper-reuse round" > "$WORK/log-$try.txt" 2>&1 \
    || { echo "try $try: the engine stopped"; continue; }
  cp "$OUT/run.json" "$WORK/run.json"
  if python3 "$HERE/runs.py" take "$SET" "$WORK"; then exit 0; fi
done
echo "questions without an answer are left: start the job again"; exit 1
