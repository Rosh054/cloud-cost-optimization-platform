data "archive_file" "collector" {
  type        = "zip"
  output_path = "${path.module}/../lambda/collector.zip"
  source_dir  = "${path.module}/../lambda/package"
  excludes    = ["__pycache__"]
}

resource "null_resource" "lambda_package" {
  triggers = {
    handler_hash = filemd5("${path.module}/../lambda/handler.py")
    src_hash     = sha256(join("", [for f in fileset("${path.module}/../src/cost_platform", "**/*.py") : filemd5("${path.module}/../src/cost_platform/${f}")]))
  }

  provisioner "local-exec" {
    command = <<-EOT
      rm -rf ${path.module}/../lambda/package
      mkdir -p ${path.module}/../lambda/package
      cp -r ${path.module}/../src/cost_platform ${path.module}/../lambda/package/
      cp ${path.module}/../lambda/handler.py ${path.module}/../lambda/package/
    EOT
  }
}

resource "aws_lambda_function" "collector" {
  depends_on = [null_resource.lambda_package, data.archive_file.collector]

  function_name = "${var.project_name}-collector"
  role          = aws_iam_role.collector.arn
  handler       = "handler.handler"
  runtime       = "python3.11"
  timeout       = 300
  memory_size   = 512

  filename         = data.archive_file.collector.output_path
  source_code_hash = data.archive_file.collector.output_base64sha256

  environment {
    variables = {
      COST_PLATFORM_MODE  = "aws-live"
      S3_BUCKET           = aws_s3_bucket.datalake.bucket
      AWS_REGION          = var.aws_region
      DATA_PREFIX         = "raw"
      PROCESSED_PREFIX    = "processed"
      LINKED_ACCOUNT_IDS  = var.linked_account_ids
    }
  }

  tags = {
    Project = var.project_name
  }
}

resource "aws_cloudwatch_log_group" "collector" {
  name              = "/aws/lambda/${aws_lambda_function.collector.function_name}"
  retention_in_days = 14
}

resource "aws_lambda_permission" "eventbridge" {
  statement_id  = "AllowEventBridgeInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.collector.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.daily.arn
}
