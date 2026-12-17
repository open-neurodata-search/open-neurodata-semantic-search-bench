#!/bin/sh
# Run one step of the card builder inside the sandbox.
#   run_sandboxed.sh net|nonet OUT_DIR -- python script.py args...
# net:   internal Docker network; the only exit is the allowlist proxy (log in OUT_DIR/proxy.log)
# nonet: no network at all (building the table and the cards)
# The builder code is mounted read-only at /code, OUT_DIR read-write at /work.
set -eu
MODE=$1; OUT=$(realpath "$2"); shift 3
HERE=$(cd "$(dirname "$0")" && pwd); CODE=$(dirname "$HERE")
mkdir -p "$OUT"
docker build -q -t cards-builder -f "$HERE/Dockerfile.builder" "$CODE" >/dev/null
echo "builder image $(docker image inspect cards-builder --format '{{.Id}}')"
if [ "$MODE" = nonet ]; then
  exec docker run --rm --network none -v "$CODE:/code:ro" -v "$OUT:/work" cards-builder "$@"
fi
docker build -q -t cards-proxy -f "$HERE/Dockerfile.proxy" "$HERE" >/dev/null
echo "proxy image $(docker image inspect cards-proxy --format '{{.Id}}')"
docker network create --internal cards-sandbox >/dev/null 2>&1 || true
docker rm -f cards-proxy >/dev/null 2>&1 || true
docker run -d --name cards-proxy --network bridge -v "$OUT:/log" cards-proxy >/dev/null
docker network connect cards-sandbox cards-proxy
trap 'docker run --rm -v "$OUT:/log" alpine:3.20 chmod a+r /log/proxy.log >/dev/null 2>&1; docker rm -f cards-proxy >/dev/null 2>&1; docker network rm cards-sandbox >/dev/null 2>&1 || true' EXIT
sleep 2
P=http://cards-proxy:8888
docker run --rm --network cards-sandbox -e FETCH_GIT="${FETCH_GIT:-}" -e HTTPS_PROXY=$P -e https_proxy=$P -e HTTP_PROXY=$P -e http_proxy=$P \
  -v "$CODE:/code:ro" -v "$OUT:/work" cards-builder "$@"
