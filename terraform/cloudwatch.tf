# CloudWatch alarms for cost and collector health

resource "aws_cloudwatch_metric_alarm" "collector_errors" {
  alarm_name          = "${var.project_name}-collector-errors"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "Errors"
  namespace           = "AWS/Lambda"
  period              = 86400
  statistic           = "Sum"
  threshold           = 0
  alarm_description   = "Collector Lambda failed during daily run"
  treat_missing_data  = "notBreaching"

  dimensions = {
    FunctionName = aws_lambda_function.collector.function_name
  }

  alarm_actions = [] # Add SNS topic ARN for notifications
}

resource "aws_cloudwatch_metric_alarm" "collector_duration" {
  alarm_name          = "${var.project_name}-collector-timeout-risk"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "Duration"
  namespace           = "AWS/Lambda"
  period              = 86400
  statistic           = "Maximum"
  threshold           = 240000 # 4 minutes (ms)
  alarm_description   = "Collector Lambda approaching timeout"
  treat_missing_data  = "notBreaching"

  dimensions = {
    FunctionName = aws_lambda_function.collector.function_name
  }
}

# Custom metric alarms — publish these from Lambda after each run:
# - CostOptimization/MonthlySpend (month_to_date_usd)
# - CostOptimization/DailySpend (latest daily total)
# - CostOptimization/RecommendationCount

resource "aws_cloudwatch_metric_alarm" "monthly_spend" {
  alarm_name          = "${var.project_name}-monthly-spend"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "MonthlySpend"
  namespace           = "CostOptimization"
  period              = 86400
  statistic           = "Maximum"
  threshold           = var.monthly_spend_alarm_usd
  alarm_description   = "Month-to-date AWS spend exceeds threshold"
  treat_missing_data  = "notBreaching"
}

resource "aws_cloudwatch_metric_alarm" "daily_spend_spike" {
  alarm_name          = "${var.project_name}-daily-spend-spike"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "DailySpend"
  namespace           = "CostOptimization"
  period              = 86400
  statistic           = "Maximum"
  threshold           = var.daily_spend_spike_usd
  alarm_description   = "Daily AWS spend spike detected"
  treat_missing_data  = "notBreaching"
}

resource "aws_cloudwatch_metric_alarm" "recommendation_count" {
  alarm_name          = "${var.project_name}-recommendation-count"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "RecommendationCount"
  namespace           = "CostOptimization"
  period              = 86400
  statistic           = "Maximum"
  threshold           = var.recommendation_count_alarm
  alarm_description   = "High number of cost optimization recommendations"
  treat_missing_data  = "notBreaching"
}
