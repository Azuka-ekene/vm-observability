"""A deliberately 'uninstrumented' legacy app. No metrics, no tracing - just HTTP.
A hidden /__chaos endpoint lets the demo inject faults: ok | errors | slow."""
import json, random, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

STATE = {"mode": "ok"}

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/__chaos":
            mode = parse_qs(url.query).get("mode", [None])[0]
            if mode in ("ok", "errors", "slow"):
                STATE["mode"] = mode
            return self._send(200, {"mode": STATE["mode"]})
        if url.path == "/healthz":
            return self._send(200, {"ok": True})

        delay = random.uniform(0.01, 0.08)
        if STATE["mode"] == "slow":
            delay += random.uniform(1.2, 3.0)
        time.sleep(delay)

        if STATE["mode"] == "errors" and random.random() < 0.35:
            return self._send(500, {"error": "database connection pool exhausted"})
        if random.random() < 0.005:                      # background noise
            return self._send(500, {"error": "random glitch"})
        self._send(200, {"path": url.path})

ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
