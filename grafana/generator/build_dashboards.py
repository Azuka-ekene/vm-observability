#!/usr/bin/env python3
"""Generates the provisioned Grafana dashboards (dashboards-as-code). Run: python3 build_dashboards.py"""
import json, pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / "dashboards"
PROM = {"type": "prometheus", "uid": "prometheus"}
LOKI = {"type": "loki", "uid": "loki"}
_id = [0]

def nid():
    _id[0] += 1
    return _id[0]

def tgt(expr, legend="", ds=PROM, ref="A", **kw):
    t = {"datasource": ds, "expr": expr, "legendFormat": legend, "refId": ref}
    t.update(kw)
    return t

def steps(th):
    # th: list of (value, color); first value None = base
    return {"mode": "absolute", "steps": [{"value": v, "color": c} for v, c in th]}

def row(title, y):
    return {"type": "row", "title": title, "id": nid(), "collapsed": False,
            "gridPos": {"h": 1, "w": 24, "x": 0, "y": y}, "panels": []}

def timeseries(title, targets, x, y, w=8, h=8, unit="short", th=None, mn=None, mx=None, desc=""):
    d = {"unit": unit, "custom": {"lineWidth": 2, "fillOpacity": 12, "showPoints": "never",
                                    "thresholdsStyle": {"mode": "line" if th else "off"}}}
    if mn is not None: d["min"] = mn
    if mx is not None: d["max"] = mx
    if th: d["thresholds"] = steps(th)
    return {"type": "timeseries", "title": title, "id": nid(), "description": desc,
            "datasource": PROM, "targets": targets,
            "gridPos": {"x": x, "y": y, "w": w, "h": h},
            "fieldConfig": {"defaults": d, "overrides": []},
            "options": {"legend": {"displayMode": "list", "placement": "bottom"}, "tooltip": {"mode": "multi"}}}

def stat(title, expr, x, y, w=4, h=4, unit="short", th=None, mappings=None, desc="", decimals=None):
    d = {"unit": unit, "thresholds": steps(th or [(None, "green")])}
    if mappings: d["mappings"] = mappings
    if decimals is not None: d["decimals"] = decimals
    return {"type": "stat", "title": title, "id": nid(), "description": desc, "datasource": PROM,
            "targets": [tgt(expr, instant=True)], "gridPos": {"x": x, "y": y, "w": w, "h": h},
            "fieldConfig": {"defaults": d, "overrides": []},
            "options": {"colorMode": "background", "graphMode": "area", "reduceOptions": {"calcs": ["lastNotNull"]}}}

def logs(title, expr, x, y, w=12, h=9):
    return {"type": "logs", "title": title, "id": nid(), "datasource": LOKI,
            "targets": [tgt(expr, ds=LOKI, queryType="range")],
            "gridPos": {"x": x, "y": y, "w": w, "h": h},
            "options": {"showTime": True, "wrapLogMessage": True, "sortOrder": "Descending", "enableLogDetails": True}}

def table(title, expr, x, y, w, h):
    return {"type": "table", "title": title, "id": nid(), "datasource": PROM,
            "targets": [tgt(expr, instant=True, format="table")],
            "gridPos": {"x": x, "y": y, "w": w, "h": h},
            "fieldConfig": {"defaults": {}, "overrides": []},
            "transformations": [{"id": "organize", "options": {"excludeByName": {"Time": True, "Value": True, "__name__": True, "alertstate": True, "env": True}}}]}

def dashboard(uid, title, panels, tags, refresh="10s", frm="now-30m"):
    return {"uid": uid, "title": title, "tags": tags, "timezone": "browser", "schemaVersion": 39,
            "version": 1, "refresh": refresh, "time": {"from": frm, "to": "now"}, "editable": True,
            "annotations": {"list": [{"builtIn": 1, "datasource": {"type": "grafana", "uid": "-- Grafana --"},
                                      "enable": True, "hide": True, "iconColor": "rgba(0, 211, 255, 1)", "name": "Annotations & Alerts", "type": "dashboard"}]},
            "templating": {"list": []}, "panels": panels}

# --------------------------------------------------------------------------------------
# 1) Golden signals / RED
# --------------------------------------------------------------------------------------
DISK = ('100 * (1 - node_filesystem_avail_bytes{fstype=~"ext4|xfs|btrfs|tmpfs",mountpoint!~"/(dev|proc|sys|run).*|/etc/.*"}'
        ' / node_filesystem_size_bytes{fstype=~"ext4|xfs|btrfs|tmpfs",mountpoint!~"/(dev|proc|sys|run).*|/etc/.*"})')
CPU = '100 - avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[2m])) * 100'
MEM = '100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)'

p = []
p.append(row("Headline - are users happy right now?", 0))
p.append(stat("Traffic (req/s)", "app:http_requests:rate1m", 0, 1, unit="reqps", decimals=1, desc="TRAFFIC - demand on the system"))
p.append(stat("Error ratio (5xx)", "app:http_error_ratio:rate1m", 4, 1, unit="percentunit", decimals=1,
              th=[(None, "green"), (0.01, "yellow"), (0.05, "red")], desc="ERRORS - share of requests failing"))
p.append(stat("p95 latency", "app:http_request_duration_seconds:p95", 8, 1, unit="s", decimals=2,
              th=[(None, "green"), (0.5, "yellow"), (1, "red")], desc="LATENCY - what the slowest 5% of users see"))
p.append(stat("Worst disk used", f"max({DISK})", 12, 1, unit="percent", decimals=0,
              th=[(None, "green"), (70, "yellow"), (80, "red")], desc="SATURATION - fullest filesystem"))
p.append(stat("Probe", 'min(probe_success{job="blackbox-http"})', 16, 1,
              th=[(None, "red"), (1, "green")],
              mappings=[{"type": "value", "options": {"0": {"text": "DOWN"}, "1": {"text": "UP"}}}], desc="Synthetic check from outside the app"))
p.append(stat("Firing alerts", 'count(ALERTS{alertstate="firing"}) or vector(0)', 20, 1,
              th=[(None, "green"), (1, "red")], decimals=0))

p.append(row("RED method - Rate, Errors, Duration (derived from nginx logs, zero app changes)", 5))
p.append(timeseries("Rate - requests/s by status code", [tgt('sum by (status) (rate(loki_process_custom_http_requests_total[1m]))', "{{status}}")],
                    0, 6, unit="reqps", desc="Traffic split by HTTP status"))
p.append(timeseries("Errors - 5xx ratio", [tgt("app:http_error_ratio:rate1m", "5xx ratio")],
                    8, 6, unit="percentunit", th=[(None, "green"), (0.05, "red")], mn=0, desc="Alert fires above 5%"))
p.append(timeseries("Duration - latency percentiles", [
    tgt("app:http_request_duration_seconds:p50", "p50", ref="A"),
    tgt("app:http_request_duration_seconds:p95", "p95", ref="B"),
    tgt("app:http_request_duration_seconds:p99", "p99", ref="C")],
    16, 6, unit="s", th=[(None, "green"), (1, "red")], mn=0, desc="Alert fires when p95 > 1s"))

p.append(row("Saturation - how full is the machine? (USE method)", 14))
p.append(timeseries("Disk used % by mountpoint", [tgt(DISK, "{{instance}} {{mountpoint}}")], 0, 15, unit="percent",
                    th=[(None, "green"), (80, "red")], mn=0, mx=100, desc="Alert fires above 80%"))
p.append(timeseries("CPU %", [tgt(CPU, "{{instance}}")], 8, 15, unit="percent", th=[(None, "green"), (85, "red")], mn=0, mx=100))
p.append(timeseries("Memory %", [tgt(MEM, "{{instance}}")], 16, 15, unit="percent", th=[(None, "green"), (90, "red")], mn=0, mx=100))

p.append(row("Alerts & logs - the 'why' behind the graphs", 23))
p.append(table("Active alerts", 'ALERTS{alertstate="firing"}', 0, 24, 12, 9))
p.append(logs("5xx responses (nginx access log)", '{source="nginx-access"} | json | status=~"5.."', 12, 24))
p.append(logs("Slow requests > 1s (nginx access log)", '{source="nginx-access"} | json | request_time > 1', 0, 33))
p.append(logs("Container logs (all services)", '{source="docker"} !~ "GET /"', 12, 33))

(OUT / "golden-signals-red.json").write_text(json.dumps(dashboard("golden-signals-red", "Golden Signals - RED + Saturation", p, ["red", "golden-signals"]), indent=2))

# --------------------------------------------------------------------------------------
# 2) Infrastructure / USE
# --------------------------------------------------------------------------------------
_id[0] = 0
q = []
q.append(row("CPU & load", 0))
q.append(timeseries("CPU utilisation %", [tgt(CPU, "{{instance}}")], 0, 1, w=12, unit="percent", th=[(None, "green"), (85, "red")], mn=0, mx=100))
q.append(timeseries("Load per core (saturation)", [tgt('node_load1 / count by (instance) (node_cpu_seconds_total{mode="idle"})', "{{instance}} 1m")],
                    12, 1, w=12, th=[(None, "green"), (2, "red")], mn=0, desc="> 1 means work is queuing for a CPU"))
q.append(row("Memory", 9))
q.append(timeseries("Memory used %", [tgt(MEM, "{{instance}}")], 0, 10, w=12, unit="percent", th=[(None, "green"), (90, "red")], mn=0, mx=100))
q.append(timeseries("Swap in/out (pages/s)", [tgt("rate(node_vmstat_pswpin[2m])", "{{instance}} in", ref="A"),
                                              tgt("rate(node_vmstat_pswpout[2m])", "{{instance}} out", ref="B")], 12, 10, w=12,
                    desc="Any sustained swapping = memory saturation"))
q.append(row("Disk", 18))
q.append(timeseries("Filesystem used %", [tgt(DISK, "{{instance}} {{mountpoint}}")], 0, 19, w=8, unit="percent", th=[(None, "green"), (80, "red")], mn=0, mx=100))
q.append(timeseries("Disk busy % (IO utilisation)", [tgt("100 * rate(node_disk_io_time_seconds_total[2m])", "{{instance}} {{device}}")], 8, 19, w=8, unit="percent", mn=0))
q.append(timeseries("Free space (bytes)", [tgt('node_filesystem_avail_bytes{fstype=~"ext4|xfs|btrfs|tmpfs",mountpoint!~"/(dev|proc|sys|run).*|/etc/.*"}', "{{instance}} {{mountpoint}}")],
                    16, 19, w=8, unit="bytes", mn=0))
q.append(row("Network", 27))
q.append(timeseries("Traffic in/out", [
    tgt('rate(node_network_receive_bytes_total{device!~"lo|veth.*|docker.*|br-.*"}[2m])', "{{instance}} {{device}} rx", ref="A"),
    tgt('-rate(node_network_transmit_bytes_total{device!~"lo|veth.*|docker.*|br-.*"}[2m])', "{{instance}} {{device}} tx", ref="B")], 0, 28, w=12, unit="Bps"))
q.append(timeseries("Errors & drops", [
    tgt('rate(node_network_receive_errs_total[2m]) + rate(node_network_transmit_errs_total[2m])', "{{instance}} {{device}} errs", ref="A"),
    tgt('rate(node_network_receive_drop_total[2m]) + rate(node_network_transmit_drop_total[2m])', "{{instance}} {{device}} drops", ref="B")], 12, 28, w=12))
q.append(row("System logs", 36))
q.append(logs("Host log files (/var/log/*.log)", '{source="syslog"}', 0, 37, w=24))

(OUT / "infrastructure-use.json").write_text(json.dumps(dashboard("infra-use", "Infrastructure - USE (Node)", q, ["use", "node"], refresh="30s", frm="now-1h"), indent=2))
print("wrote", [f.name for f in OUT.glob("*.json")])
