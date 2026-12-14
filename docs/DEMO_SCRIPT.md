# Demo video script — "Observability for a VM app, zero code changes" (~12 min)

**Recording setup:** 1920×1080, browser zoom 110%, terminal font 18pt, split screen (terminal left / Grafana right). OBS Studio, mic check, `docker compose up -d --build` finished 3+ min earlier so graphs have history. Dashboard time range: *Last 15 minutes*, refresh 5s.

| Time | Screen | Narration (talk track) | Action |
|---|---|---|---|
| 0:00 | Title slide | "Your app runs on an EC2 VM. Ops can't touch the code. How do we still see everything? Metrics, logs, and alerts — from the outside." | — |
| 0:45 | README architecture diagram | "Three data sources: host metrics from node_exporter, RED metrics derived from nginx logs, and logs in Loki. Prometheus evaluates rules, Alertmanager routes pages." | — |
| 2:00 | Terminal | "Everything is one `docker compose up`; EC2 and agents come from Terraform." | `docker compose ps`; show `terraform/main.tf` briefly (SG opens only port 80 to the world and SSH to admin) |
| 3:00 | Grafana → *Golden Signals – RED* | "Top row = four golden signals: traffic, errors, latency, saturation. Healthy: ~10 req/s, ~0% errors, p95 ≈ 80ms, disk low." | Point at each stat |
| 4:00 | Same dash, RED row | "Rate, Errors, Duration. Note: the app has no metrics endpoint — Alloy turns nginx access-log lines into these." | Open `alloy/config.alloy` metrics stage |
| 5:00 | Terminal + dash | **Incident 1: errors.** "A bad release starts failing." | `scripts/incident.sh errors` |
| 5:30 | Dashboard | "Error ratio climbs; the 5xx log panel shows *database connection pool exhausted*. Metrics said 'what', logs say 'why'." | Wait ~1 min → Prometheus *Alerts* page: pending → firing |
| 6:30 | `docker compose logs -f alert-sink` | "Alertmanager grouped it and sent to the critical receiver. In production this is Slack/PagerDuty." | Show payload with summary + runbook |
| 7:15 | Terminal | "Rollback." | `scripts/incident.sh reset` → alert resolves |
| 8:00 | Terminal + dash | **Incident 2: latency.** "No errors, but users are waiting." | `scripts/incident.sh slow` → p95 > 1s, `HighLatencyP95` fires; open *Slow requests* panel |
| 9:00 | Terminal + dash | **Incident 3: disk filling.** "Classic outage nobody sees coming: debug logging fills the disk." | `scripts/incident.sh disk-fill` → disk panel crosses red 80% line → `DiskUsageHigh` |
| 10:00 | Infrastructure – USE dashboard | "Saturation view: CPU, memory, disk IO, network. Always check these when latency rises." | — |
| 10:30 | `alerts.yml` | "Alert on symptoms (errors, latency) with `critical`, on causes/saturation with `warning`; inhibition stops duplicate pages; `for:` avoids flapping." | Show inhibit rule |
| 11:15 | Wrap-up slide | "Takeaways: instrument infrastructure, not just code; RED for services, USE for machines; alert on actionable things." | `scripts/incident.sh reset` |

**Pitfalls to mention:** alert fatigue, thresholds without runbooks, high-cardinality labels (why Alloy drops `status`/`method` from Loki labels), and retention/cost.
**YouTube description:** link to repo, timestamps from the table, tools list (Prometheus, Node Exporter, Grafana, Loki, Alertmanager, Docker Compose, Terraform, CloudWatch Logs).
