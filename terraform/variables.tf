variable "region" {
  type    = string
  default = "us-east-1"
}

variable "name" {
  type    = string
  default = "legacy-app"
}

variable "instance_type" {
  description = "Runs the app AND the whole monitoring stack, so t3.small (2 GB) is too small. Check what your account plan allows."
  type        = string
  default     = "t3.medium"
}

variable "key_name" {
  type        = string
  default     = null
  description = "Optional EC2 key pair; SSM Session Manager works without it"
}

variable "admin_cidr" {
  description = "Your public IP as x.x.x.x/32. Only this address may SSH. Grafana is reached over SSM, not this CIDR."
  type        = string

  validation {
    condition     = can(cidrhost(var.admin_cidr, 0)) && var.admin_cidr != "0.0.0.0/0"
    error_message = "Use a specific CIDR such as 102.89.1.2/32, never 0.0.0.0/0."
  }
}

variable "repo_url" {
  description = "HTTPS clone URL of THIS project. It must be pushed to GitHub first; the EC2 host clones it at boot."
  type        = string
}

variable "root_volume_gb" {
  type    = number
  default = 30
}

variable "log_retention_days" {
  type    = number
  default = 14
}
