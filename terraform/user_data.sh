#!/bin/bash
# Runs ONCE on first boot. Output: /var/log/cloud-init-output.log
set -euxo pipefail

# --- Docker + Compose (AL2023 packages docker; compose is a plugin we install) ---
dnf install -y docker git openssl amazon-cloudwatch-agent
systemctl enable --now docker
mkdir -p /usr/local/lib/docker/cli-plugins
curl -fsSL https://github.com/docker/compose/releases/download/v2.29.7/docker-compose-linux-x86_64 \
  -o /usr/local/lib/docker/cli-plugins/docker-compose
chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
docker compose version

# --- The project: the SAME stack you run locally, plus the EC2 overlay ---
git clone '${repo_url}' /opt/observability
cd /opt/observability

# Nginx writes its JSON access log here; the CloudWatch agent reads the same files.
mkdir -p /var/log/observability

# Generate the Grafana password on the box, so it never appears in Git or Terraform state.
set +x
umask 077
cat > .env <<ENV
GRAFANA_ADMIN_PASSWORD=$(openssl rand -hex 16)
COMPOSE_FILE=docker-compose.yml:compose.aws.yaml
ENV
umask 022
set -x

docker compose up -d --build

# --- CloudWatch agent: ship the app's logs to CloudWatch Logs ---
cat > /opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json <<'CWCFG'
{
  "agent": { "metrics_collection_interval": 60 },
  "logs": {
    "logs_collected": {
      "files": {
        "collect_list": [
          { "file_path": "/var/log/observability/access.json", "log_group_name": "${app_log_group}",    "log_stream_name": "{instance_id}/access" },
          { "file_path": "/var/log/observability/error.log",  "log_group_name": "${app_log_group}",    "log_stream_name": "{instance_id}/error" },
          { "file_path": "/var/log/cloud-init-output.log",    "log_group_name": "${system_log_group}", "log_stream_name": "{instance_id}/cloud-init" },
          { "file_path": "/var/log/dnf.log",                  "log_group_name": "${system_log_group}", "log_stream_name": "{instance_id}/dnf" }
        ]
      }
    }
  },
  "metrics": {
    "append_dimensions": { "InstanceId": "$${aws:InstanceId}" },
    "metrics_collected": {
      "mem":  { "measurement": ["mem_used_percent"] },
      "disk": { "measurement": ["used_percent"], "resources": ["/"] }
    }
  }
}
CWCFG
/opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl \
  -a fetch-config -m ec2 -s -c file:/opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json
