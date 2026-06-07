variable "aws_region" {
  description = "AWS region for deployment"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Project name prefix for resources"
  type        = string
  default     = "cost-opt"
}

variable "environment" {
  description = "Environment tag (dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "monthly_spend_alarm_usd" {
  description = "CloudWatch alarm threshold for month-to-date spend"
  type        = number
  default     = 1000
}

variable "daily_spend_spike_usd" {
  description = "CloudWatch alarm threshold for daily spend spike"
  type        = number
  default     = 200
}

variable "recommendation_count_alarm" {
  description = "Alarm when recommendation count exceeds this value"
  type        = number
  default     = 50
}

variable "schedule_expression" {
  description = "EventBridge schedule for collector Lambda"
  type        = string
  default     = "cron(0 6 * * ? *)"
}

variable "linked_account_ids" {
  description = "Optional comma-separated linked account IDs for Cost Explorer"
  type        = string
  default     = ""
}
