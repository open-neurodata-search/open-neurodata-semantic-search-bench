#!/bin/bash
# Starts the local copy of OpenNeuro's search (Elasticsearch 8.18.2, the version in OpenNeuro's docker-compose.yml at the pinned commit, see pinned.json) and loads runs/docs.jsonl.
# Only reachable from this computer. Stop and delete it: docker rm -f openneuro-search
cd "$(dirname "$0")" || exit 1
docker rm -f openneuro-search >/dev/null 2>&1
docker run -d --name openneuro-search -p 127.0.0.1:9209:9200 -m 3g -e discovery.type=single-node -e xpack.security.enabled=false -e cluster.routing.allocation.disk.threshold_enabled=false \
  -e ingest.geoip.downloader.enabled=false -e ES_JAVA_OPTS="-Xms1g -Xmx1g" docker.elastic.co/elasticsearch/elasticsearch:8.18.2@sha256:7506a97309af9fa3221ce1d60068223aabb613afe96c1d3a0add5f6bb0e0b61c >/dev/null || exit 1
until curl -sf "localhost:9209/_cluster/health?wait_for_status=yellow&timeout=5s" >/dev/null; do sleep 2; done
python3 load.py
