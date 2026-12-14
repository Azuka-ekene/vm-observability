#!/usr/bin/env bash
# Fault injection for the demo.  Usage: scripts/incident.sh <command>
set -euo pipefail
cd "$(dirname "$0")/.."
chaos() { curl -fsS "http://127.0.0.1:9000/__chaos?mode=$1"; echo; }

case "${1:-}" in
  errors)     echo ">> Injecting 5xx errors (~35%)";   chaos errors ;;
  slow)       echo ">> Injecting +1-3s latency";       chaos slow ;;
  disk-fill)  echo ">> Filling /simdisk to ~88%"
              docker compose exec -T chaos sh -c 'dd if=/dev/zero of=/simdisk/app-debug.log bs=1M count=88 2>/dev/null; df -h /simdisk' ;;
  disk-clear) echo ">> Cleaning /simdisk"
              docker compose exec -T chaos sh -c 'rm -f /simdisk/app-debug.log; df -h /simdisk' ;;
  reset)      echo ">> Back to healthy"; chaos ok; "$0" disk-clear ;;
  *) echo "usage: $0 {errors|slow|disk-fill|disk-clear|reset}"; exit 1 ;;
esac
