output "s3_bucket_name" {
  description = "Data lake S3 bucket name"
  value       = aws_s3_bucket.datalake.bucket
}

output "s3_bucket_arn" {
  description = "Data lake S3 bucket ARN"
  value       = aws_s3_bucket.datalake.arn
}

output "collector_lambda_name" {
  description = "Collector Lambda function name"
  value       = aws_lambda_function.collector.function_name
}

output "collector_lambda_arn" {
  description = "Collector Lambda function ARN"
  value       = aws_lambda_function.collector.arn
}

output "eventbridge_rule_name" {
  description = "EventBridge schedule rule name"
  value       = aws_cloudwatch_event_rule.daily.name
}

output "athena_workgroup" {
  description = "Athena workgroup name"
  value       = aws_athena_workgroup.cost.name
}

output "glue_database" {
  description = "Glue catalog database for Athena"
  value       = aws_glue_catalog_database.cost.name
}

output "athena_results_path" {
  description = "S3 path for Athena query results"
  value       = "s3://${aws_s3_bucket.datalake.bucket}/athena-results/"
}
