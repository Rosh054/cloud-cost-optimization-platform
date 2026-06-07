# Security and IAM

## Principles

- **Least privilege** — each role grants only the actions required for its function.
- **Resource-scoped** — S3 write access limited to the data lake bucket ARN.
- **No long-lived secrets in code** — Lambda uses execution role credentials.
- **Encryption** — S3 bucket uses SSE-S3 (AES256); TLS in transit for all AWS API calls.

## Collector Lambda role

Defined in `terraform/iam.tf`. Permissions breakdown:

| Service | Actions | Scope | Purpose |
|---------|---------|-------|---------|
| CloudWatch Logs | CreateLogGroup, CreateLogStream, PutLogEvents | Account log ARNs | Lambda logging |
| Cost Explorer | GetCostAndUsage, GetCostForecast, GetDimensionValues | `*` (CE API requirement) | Billing data |
| CloudWatch | GetMetricStatistics, ListMetrics | `*` (metrics are resource-tagged) | Utilization |
| EC2 | DescribeInstances, DescribeVolumes, DescribeSnapshots | `*` (describe-only) | Resource inventory |
| RDS | DescribeDBInstances | `*` | RDS inventory |
| Lambda | ListFunctions | `*` | Lambda metrics collection |
| S3 | PutObject, GetObject, ListBucket | Data lake bucket only | Data lake writes |
| S3 | GetBucketLifecycleConfiguration, ListBucket | Data lake bucket | Lifecycle checks |

### Explicitly NOT granted

- `ec2:TerminateInstances`, `ec2:DeleteVolume`, or any mutating EC2/RDS/S3 actions.
- `iam:*`, `sts:AssumeRole` (except Lambda service principal on the role itself).
- Broad `s3:*` on all buckets.
- `ce:*` write operations (none exist for billing modification).

## Glue crawler role

Separate role with AWS managed `AWSGlueServiceRole` plus read-only S3 access to the data lake bucket.

## Cost Explorer prerequisites

- Cost Explorer must be enabled in the account (automatic for accounts > 24h old).
- For linked accounts in Organizations, the payer account IAM role needs CE access; member accounts may have limited visibility.

## S3 bucket hardening

- Public access blocked (all four settings).
- Versioning enabled for audit trail.
- No bucket policy granting cross-account access by default.

## Athena access

Athena queries run under the user's or workgroup's IAM identity. Grant analysts:

```json
{
  "Effect": "Allow",
  "Action": [
    "athena:StartQueryExecution",
    "athena:GetQueryResults",
    "glue:GetTable",
    "glue:GetDatabase"
  ],
  "Resource": "*"
}
```

Plus S3 read on the data lake and write on `athena-results/` prefix.

## Audit recommendations

1. Enable CloudTrail for API auditing (not provisioned by this project).
2. Attach SNS to CloudWatch alarms for collector failures.
3. Review IAM Access Analyzer findings after deployment.
4. Rotate any future API keys; prefer IAM roles over access keys.

## Local demo mode

Demo mode (`make demo`) requires **no AWS credentials** — it reads local JSON only.
