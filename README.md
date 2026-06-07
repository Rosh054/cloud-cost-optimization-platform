# Cloud Cost Optimization Platform

A cloud infrastructure monitoring and cost optimization platform that collects AWS utilization and billing data, stores it in a partitioned S3 data lake, enables SQL analytics via Athena, and produces dashboards and recommendations for idle resources and cost-saving opportunities.

Designed to demonstrate **Solutions Architect** skills: observability, cost governance, Well-Architected thinking, and data-driven FinOps workflows.

## Architecture

```text
EventBridge (daily schedule)
        |
        v
Collector Lambda (Python 3.11)
        |
        +-- Cost Explorer API  (daily spend by service/account/usage type)
        +-- CloudWatch       (EC2/RDS/Lambda utilization)
        +-- Describe APIs    (EBS volumes, snapshots, S3 metadata)
        |
        v
S3 Data Lake (partitioned JSON)
  raw/cost/year=YYYY/month=MM/day=DD/cost.json
  raw/metrics/year=YYYY/month=MM/day=DD/metrics.json
  processed/recommendations/.../recommendations.json
        |
        v
Glue Crawler  -->  Athena tables/views  -->  QuickSight or static HTML dashboard
        |
        v
CloudWatch Alarms (spend thresholds, collector errors, recommendation volume)
```

See [docs/architecture.md](docs/architecture.md) for full details.

## Why this project exists

AWS bills accumulate silently — idle EC2 instances, orphaned EBS volumes, and missing S3 lifecycle policies are common sources of waste. This platform automates daily discovery of these patterns, stores historical data for trending, and produces explainable recommendations suitable for engineering and finance review.

**Important:** Demo metrics are synthetic. Real account findings require deploying in `aws-live` mode and recording results in [results/metrics_template.md](results/metrics_template.md).

## AWS services used

| Service | Role |
|---------|------|
| Lambda | Daily collector and recommendation engine |
| EventBridge | Scheduled trigger |
| Cost Explorer | Billing data |
| CloudWatch | Utilization metrics and alarms |
| S3 | Partitioned data lake |
| Athena | SQL analytics |
| Glue | Schema discovery via crawler |
| IAM | Least-privilege access |

## Quick start (local demo — no AWS required)

```bash
git clone <repo-url>
cd cloud-cost-optimization-platform
make setup
make demo
```

This will:

1. Load synthetic data from `sample_data/`
2. Run the recommendation engine
3. Write `reports/recommendations.md`
4. Generate `dashboard/index.html`

Open the dashboard:

```bash
open dashboard/index.html   # macOS
```

## Makefile commands

| Command | Description |
|---------|-------------|
| `make setup` | Create venv and install dependencies |
| `make test` | Run pytest suite |
| `make demo` | Run demo mode + generate dashboard |
| `make generate-dashboard` | Build static HTML from latest scan |
| `make deploy` | Deploy infrastructure via Terraform |
| `make teardown` | Destroy all AWS resources |

## AWS deployment

### Prerequisites

- AWS account with Cost Explorer enabled
- Terraform >= 1.5, AWS CLI configured
- Python 3.11+ (for local testing)

### Deploy

```bash
cp terraform/terraform.tfvars.example terraform/terraform.tfvars
# Edit thresholds and region as needed
make deploy
```

### Invoke collector manually

```bash
aws lambda invoke \
  --function-name $(terraform -chdir=terraform output -raw collector_lambda_name) \
  --payload '{}' \
  response.json && cat response.json
```

Set `COST_PLATFORM_MODE=aws-live` is configured automatically by Terraform.

### Plug in real AWS account data

1. Deploy with `make deploy`.
2. Wait for the first scheduled run (default 06:00 UTC) or invoke Lambda manually.
3. Verify S3 objects under `s3://<bucket>/raw/` and `processed/`.
4. Run Glue crawler (first run after deploy) and `MSCK REPAIR TABLE` in Athena.
5. Query with SQL in `athena/` or connect QuickSight ([docs/quicksight_setup.md](docs/quicksight_setup.md)).
6. Record findings in [results/metrics_template.md](results/metrics_template.md).

For local analysis without Athena, download JSON from S3 and point the dashboard generator at it (or re-run collector logic with exported files).

## Data collected

### Cost (Cost Explorer)

- Daily cost by service
- Daily cost by linked account (if configured)
- Daily cost by usage type
- Month-to-date total

### Utilization (CloudWatch + describe APIs)

- EC2 CPU utilization (7-day average)
- RDS CPU utilization
- Lambda invocations, errors, duration
- EBS volume attachment state and size
- EBS snapshot age
- S3 bucket size and lifecycle policy presence

## Recommendation engine

Rules implemented in `src/cost_platform/recommendations/engine.py`:

| Rule | Signal | Default threshold |
|------|--------|-------------------|
| Idle EC2 | Avg CPU | < 5% for 7 days |
| Underutilized RDS | Avg CPU | < 10% for 7 days |
| Unattached EBS | State = available | Any |
| Old snapshots | Age | > 90 days |
| S3 lifecycle gap | Size without policy | > 100 GB |
| Cost spike | Daily vs lookback avg | > 50% increase |
| Top spend | Total by service | Top 3 |

Each recommendation includes: `resource_id`, `service`, `severity`, `reason`, `estimated_savings`, `confidence`, `recommendation_text`, `generated_at`.

Savings are marked `estimated` (simple math) or `manual_review_required` — never faked to false precision.

See [docs/cost_optimization_strategy.md](docs/cost_optimization_strategy.md).

## Athena query examples

After replacing `${BUCKET}` in `athena/create_tables.sql` and running the Glue crawler:

```sql
-- Cost by service
-- See athena/cost_by_service.sql

-- Daily spend trend
-- See athena/daily_spend_trend.sql

-- Idle resources
-- See athena/idle_resources.sql

-- All recommendations (latest partition)
-- See athena/recommendations.sql
```

Run queries in the Athena console using workgroup from `terraform output athena_workgroup`.

## Dashboard

### Static HTML (included)

```bash
make generate-dashboard
open dashboard/index.html
```

Shows: MTD spend, cost by service, daily trend, top recommendations. Demo data is clearly labeled.

### QuickSight (optional)

Follow [docs/quicksight_setup.md](docs/quicksight_setup.md). Screenshot placeholders: `docs/quicksight/`.

## Testing

```bash
make test
```

Covers: cost parsing, metric parsing, idle EC2/RDS detection, unattached EBS, cost spikes, recommendation schema, demo mode.

## Metrics placeholders

Record real or demo findings in [results/metrics_template.md](results/metrics_template.md). **Do not invent live account metrics.**

## Cost and teardown warnings

| Resource | Approximate cost |
|----------|----------------|
| Lambda | Free tier likely covers daily 5-min run |
| S3 | ~$0.023/GB-month (grows with retention) |
| Athena | $5/TB scanned |
| Glue crawler | ~$0.44/DPU-hour per crawl |
| CloudWatch | Minimal for default alarms |

**Always run `make teardown` when finished** to avoid ongoing S3 and Glue charges. See [docs/teardown.md](docs/teardown.md).

## Security

Least-privilege IAM documented in [docs/security_and_iam.md](docs/security_and_iam.md). No mutating permissions on EC2/RDS/S3 resources.

## Resume bullet templates

Fill placeholders after collecting real metrics:

```text
Built a cloud cost optimization platform using Lambda, EventBridge, CloudWatch, Cost Explorer, S3, and Athena to identify ___ idle resources and estimate ___% monthly savings through rightsizing and lifecycle recommendations.
```

```text
Designed an event-driven FinOps data lake on S3 with partitioned JSON, Glue/Athena analytics, and a rules-based recommendation engine covering EC2, RDS, EBS, and S3 — reducing manual cost review time by ___ hours/week.
```

```text
Implemented least-privilege IAM and CloudWatch alarms for spend thresholds, cost spikes, and collector health as part of a Well-Architected cost optimization workflow across a ___-service AWS environment.
```

## Project structure

```text
cloud-cost-optimization-platform/
├── src/cost_platform/       # Core library (collectors, parsers, recommendations)
├── lambda/                  # Lambda handler
├── terraform/               # IaC (S3, Lambda, EventBridge, Athena, alarms)
├── athena/                  # SQL queries and table definitions
├── sample_data/             # Synthetic demo fixtures
├── scripts/                 # Demo runner and dashboard generator
├── tests/                   # pytest suite
├── docs/                    # Architecture, strategy, IAM, teardown
├── results/                 # Metrics template for real findings
├── reports/                 # Demo output (gitignored content)
└── dashboard/               # Generated HTML dashboard
```

## License

MIT
