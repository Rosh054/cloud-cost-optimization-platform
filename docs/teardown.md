# Teardown

Remove all AWS resources created by Terraform to avoid ongoing charges.

## Prerequisites

- AWS CLI configured with credentials that can destroy resources in the target account.
- Terraform initialized in `terraform/` (from a prior `make deploy`).

## Steps

### 1. Destroy Terraform-managed infrastructure

```bash
make teardown
```

Or manually:

```bash
cd terraform
terraform destroy
```

Confirm the plan when prompted (Makefile uses `-auto-approve`; manual run will ask for confirmation).

### 2. Empty the S3 data lake bucket

Terraform destroy removes the bucket **only if empty**. If destroy fails on the bucket:

```bash
BUCKET=$(terraform -chdir=terraform output -raw s3_bucket_name)
aws s3 rm "s3://${BUCKET}" --recursive
terraform -chdir=terraform destroy
```

### 3. Verify removal

Check the AWS Console or CLI:

```bash
aws lambda list-functions --query "Functions[?starts_with(FunctionName,'cost-opt')].FunctionName"
aws s3 ls | grep cost-opt
aws events list-rules --name-prefix cost-opt
```

All should return empty.

### 4. Clean local artifacts

```bash
rm -rf terraform/.terraform terraform/terraform.tfstate* lambda/package lambda/collector.zip
rm -f reports/recommendations.md reports/scan_result.json dashboard/index.html
```

## Resources destroyed

| Resource | Notes |
|----------|-------|
| S3 bucket | Must be empty first |
| Lambda function + log group | Log group may retain briefly |
| EventBridge rule + target | |
| IAM roles and policies | |
| CloudWatch alarms | |
| Athena workgroup | |
| Glue database + crawler | Crawler tables removed with database |

## Cost after teardown

- **S3**: No storage charges once bucket is deleted.
- **Athena**: No charge without queries; workgroup removed.
- **Lambda/EventBridge**: No charge when not invoked.
- **CloudWatch Logs**: Retained logs may incur minimal storage until expiry (14-day retention on collector log group).

## Partial teardown

To keep the data lake but remove compute:

```bash
cd terraform
terraform destroy -target=aws_lambda_function.collector \
  -target=aws_cloudwatch_event_rule.daily \
  -target=aws_cloudwatch_event_target.collector
```

## Organizations note

If deploying to a linked account, ensure you destroy from the same account and region where resources were created.
