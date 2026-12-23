#!/bin/sh
# Run one step inside the sandbox: an internal Docker network whose only exit is a logging proxy.
#   run.sh ALLOW WORK_DIR -- command...
# ALLOW: a file name in allow/ (without .txt), the hosts the proxy lets through. Everything else is refused and logged.
# evaluation/paper-reuse is mounted read-only at /repo, WORK_DIR read-write at /work, where the step starts.
# The proxy log goes to a new folder in WORK_DIR/proxy/. Before the step, a self-test asks for hosts that must be refused; the step does
# not start unless each request failed and the proxy log shows the refusal.
# Passed on if set: CLAUDE_CODE_OAUTH_TOKEN, ANTHROPIC_API_KEY (used instead of the token), OPENAI_API_KEY (outside judge), MAXUSD, PAR, CLAUDE_BIN. IMAGE names a prebuilt image (tests).
set -eu
ALLOW=$1; WORK=$(realpath "$2"); shift 3
HERE=$(cd "$(dirname "$0")" && pwd); REPO=$(cd "$HERE/../.." && pwd); PROXY_DIR=$REPO/metadata_table/sandbox
[ -f "$HERE/allow/$ALLOW.txt" ] || { echo "no allow list $ALLOW"; exit 2; }
N=round-$$; LOG=$WORK/proxy/$(date -u +%Y%m%dT%H%M%S)-$$  # a new folder per step: the self-test reads only its own log
mkdir -p "$LOG"; chmod 777 "$LOG"
if [ -z "${IMAGE:-}" ]; then IMAGE=round-agent; docker build -q -t $IMAGE -f "$HERE/Dockerfile.agent" "$HERE" >/dev/null; fi
docker build -q -t cards-proxy -f "$PROXY_DIR/Dockerfile.proxy" "$PROXY_DIR" >/dev/null
echo "images: agent $(docker image inspect "$IMAGE" --format '{{.Id}}'), proxy $(docker image inspect cards-proxy --format '{{.Id}}')"
echo "allowed hosts: $(tr '\n' ' ' < "$HERE/allow/$ALLOW.txt")"
trap 'docker rm -f $N-proxy >/dev/null 2>&1 || true; docker network rm $N >/dev/null 2>&1 || true' EXIT
docker network create --internal $N >/dev/null
docker run -d --name $N-proxy --network bridge -v "$LOG:/log" \
  -v "$HERE/allow/$ALLOW.txt:/etc/tinyproxy/allowlist.txt:ro" cards-proxy >/dev/null
docker network connect $N $N-proxy
sleep 2
P=http://$N-proxy:8888
for k in CLAUDE_CODE_OAUTH_TOKEN ANTHROPIC_API_KEY OPENAI_API_KEY; do eval "[ -n \"\${$k:-}\" ]" || unset $k; done  # a secret that is not set arrives empty
inside() {
  docker run --rm -i --network $N --user "$(id -u):$(id -g)" --cap-drop ALL --security-opt no-new-privileges \
    -e HOME=/tmp -e HTTPS_PROXY=$P -e https_proxy=$P -e HTTP_PROXY=$P -e http_proxy=$P \
    -e CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 -e DISABLE_AUTOUPDATER=1 -e PYTHONDONTWRITEBYTECODE=1 \
    -e CLAUDE_CODE_OAUTH_TOKEN -e ANTHROPIC_API_KEY -e OPENAI_API_KEY -e MAXUSD -e PAR -e CLAUDE_BIN -v "$REPO:/repo:ro" -v "$WORK:/work" -w /work "$IMAGE" "$@"
}
inside python3 - <<'PY'
import os, socket, sys, urllib.request
for u in ("https://bidseye.xyz", "https://github.com/paul188/BIDS-Eye", "https://example.com"):
    try:
        urllib.request.urlopen(u, timeout=20)
    except OSError:
        continue
    sys.exit(f"self-test: reached {u}")
try:  # and no way around the proxy
    socket.create_connection(("1.1.1.1", 443), timeout=5)
except OSError:
    sys.exit(0)
sys.exit("self-test: there is a way out besides the proxy")
PY
for h in bidseye.xyz github.com example.com; do
  docker exec $N-proxy grep -qi "refused.*$h" /log/proxy.log || { echo "self-test: no refusal of $h in the proxy log"; exit 3; }
done
echo "self-test passed: bidseye.xyz, github.com and example.com refused"
code=0; inside "$@" || code=$?
docker exec $N-proxy chmod a+r /log/proxy.log
echo "requests through the proxy: $(grep -c 'CONNECT' "$LOG/proxy.log" || true), refused in all: $(grep -ci 'refused' "$LOG/proxy.log" || true)"
exit $code
