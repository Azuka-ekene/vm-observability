output "instance_id" { value = aws_instance.app.id }

output "app_url" {
  value = "http://${aws_instance.app.public_ip}"
}

output "shell" {
  value = "aws ssm start-session --region ${var.region} --target ${aws_instance.app.id}"
}

# Grafana is not on the internet. Open a tunnel, then browse http://localhost:3000
output "grafana_tunnel" {
  value = "aws ssm start-session --region ${var.region} --target ${aws_instance.app.id} --document-name AWS-StartPortForwardingSession --parameters '{\"portNumber\":[\"3000\"],\"localPortNumber\":[\"3000\"]}'"
}

output "app_log_group" { value = aws_cloudwatch_log_group.app.name }
