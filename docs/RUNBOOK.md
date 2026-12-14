# Runbook

## HighErrorRate
**Meaning:** > 5% of requests returned 5xx for 1m.
1. Dashboard → *5xx responses* log panel: what URI/status? One endpoint or all?
2. Did it start right after a deploy? Check the annotation/time vs. your release log.
3. Container/app logs panel: DB connection errors, upstream timeouts, OOM?
4. Mitigate: roll back / restart the service / scale; confirm the ratio recovers.

## HighLatencyP95
1. Is traffic up (Rate panel)? → capacity problem. Is it flat? → dependency problem.
2. Check Saturation row: CPU, load per core, disk busy %, memory/swap.
3. *Slow requests > 1s* panel: which URIs are slow?

## DiskUsageHigh / DiskUsageCritical
1. Which mountpoint? (alert label) — `du -xh --max-depth=2 <mount> | sort -h | tail`
2. Usual suspects: runaway debug logs, un-rotated logs, tmp files, old Docker images (`docker system df`).
3. Free space safely (truncate/rotate logs, don't `rm` files a process holds open: `lsof +L1`).
4. Fix the cause: logrotate, debug level back to info, bigger volume (`aws ec2 modify-volume` + `growpart` + `xfs_growfs`).

## InstanceDown / AppProbeFailing
1. Is it the host (EC2 status checks, console) or just the exporter/app (`systemctl status`)?
2. The exporter runs in the stack on the box: `docker compose ps node-exporter`, then `docker compose logs --tail=50 node-exporter`.

## CollectorDown / CollectorMissing
Telemetry itself is down. Every other alert on the RED dashboard is now blind.
1. Confirm: Prometheus, Status, Targets: is `alloy` or `loki` down, and what is the error?
2. Find: `docker compose ps`; `docker compose logs --tail=50 alloy loki`
3. Fix: `docker compose up -d alloy loki`
4. Verify: the target is UP; RED panels show data again.
