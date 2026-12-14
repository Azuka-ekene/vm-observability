#!/bin/sh
# ~10 requests/second of mixed traffic against nginx
worker() {
  while true; do
    for p in / /products /cart /checkout "/search?q=shoes"; do
      curl -s -o /dev/null --max-time 10 "http://nginx$p"
      sleep 0.4
    done
  done
}
worker & worker & worker & worker &
wait
