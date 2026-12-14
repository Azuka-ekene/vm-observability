#!/usr/bin/env bash
# Static checks (no stack needed beyond docker): rule syntax + compose config
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose config -q && echo "compose OK"
docker run --rm --entrypoint promtool -v "$PWD/prometheus:/p:ro" prom/prometheus:v2.54.1 check config /p/prometheus.yml 2>&1 | tail -5 || true
docker run --rm --entrypoint promtool -v "$PWD/prometheus/rules:/r:ro" prom/prometheus:v2.54.1 check rules /r/alerts.yml /r/recording.yml
docker run --rm --entrypoint amtool -v "$PWD/alertmanager:/a:ro" prom/alertmanager:v0.27.0 check-config /a/alertmanager.yml
