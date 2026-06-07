# Athena database and workgroup for querying the data lake

resource "aws_athena_workgroup" "cost" {
  name = "${var.project_name}-workgroup"

  configuration {
    enforce_workgroup_configuration    = true
    publish_cloudwatch_metrics_enabled = true

    result_configuration {
      output_location = "s3://${aws_s3_bucket.datalake.bucket}/athena-results/"
    }
  }

  tags = {
    Project = var.project_name
  }
}

resource "aws_glue_catalog_database" "cost" {
  name = "${var.project_name}_datalake"
}

# Glue crawler for JSON partitions under raw/ and processed/
resource "aws_iam_role" "glue_crawler" {
  name = "${var.project_name}-glue-crawler-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action    = "sts:AssumeRole"
      Effect    = "Allow"
      Principal = { Service = "glue.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy_attachment" "glue_service" {
  role       = aws_iam_role.glue_crawler.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSGlueServiceRole"
}

resource "aws_iam_role_policy" "glue_s3" {
  name = "${var.project_name}-glue-s3"
  role = aws_iam_role.glue_crawler.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = ["s3:GetObject", "s3:ListBucket"]
      Resource = [
        aws_s3_bucket.datalake.arn,
        "${aws_s3_bucket.datalake.arn}/*",
      ]
    }]
  })
}

resource "aws_glue_crawler" "cost_raw" {
  name          = "${var.project_name}-cost-crawler"
  role          = aws_iam_role.glue_crawler.arn
  database_name = aws_glue_catalog_database.cost.name

  s3_target {
    path = "s3://${aws_s3_bucket.datalake.bucket}/raw/cost/"
  }

  s3_target {
    path = "s3://${aws_s3_bucket.datalake.bucket}/processed/recommendations/"
  }

  schema_change_policy {
    delete_behavior = "LOG"
  }

  tags = {
    Project = var.project_name
  }
}
