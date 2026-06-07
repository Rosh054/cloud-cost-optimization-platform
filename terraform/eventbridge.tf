resource "aws_cloudwatch_event_rule" "daily" {
  name                = "${var.project_name}-daily-collector"
  description         = "Trigger cost collector Lambda daily"
  schedule_expression = var.schedule_expression

  tags = {
    Project = var.project_name
  }
}

resource "aws_cloudwatch_event_target" "collector" {
  rule      = aws_cloudwatch_event_rule.daily.name
  target_id = "collector-lambda"
  arn       = aws_lambda_function.collector.arn
}
