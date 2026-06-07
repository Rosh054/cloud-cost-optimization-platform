# Architecture

## Overview

The Cloud Cost Optimization Platform is an event-driven AWS pipeline that collects billing and utilization signals, stores them in a partitioned S3 data lake, enables SQL analytics via Athena, and surfaces actionable recommendations through reports and dashboards.

```text
EventBridge (daily cron)
        |
        v
Collector Lambda  ─────────────────────────────────────┐
        |                                                 |
        |-- Cost Explorer API (daily spend by service)    |
        |-- CloudWatch Metrics (EC2/RDS/Lambda CPU etc.)  |
        |-- EC2/RDS/S3 describe APIs (EBS, snapshots)     |
        |                                                 |
        v                                                 |
S3 Data Lake (partitioned)                                |
  raw/cost/year=YYYY/month=MM/day=DD/cost.json            |
  raw/metrics/year=YYYY/month=MM/day=DD/metrics.json      |
  processed/recommendations/.../recommendations.json  <───┘
        |
        v
Glue Crawler  -->  Athena tables/views  -->  QuickSight or static HTML dashboard
        |
        v
CloudWatch Alarms (spend, spikes, collector errors, recommendation volume)
```

## Components

### EventBridge scheduled rule

Runs daily (default `cron(0 6 * * ? *)` UTC). Invokes the collector Lambda with no input payload. Schedule is configurable in Terraform.

### Collector Lambda

Python 3.11 function that:

1. Pulls 30-day cost history from Cost Explorer (by service, linked account, usage type).
2. Pulls 7-day CloudWatch utilization for EC2, RDS, and Lambda.
3. Describes EBS volumes/snapshots and S3 bucket metadata.
4. Runs the recommendation engine.
5. Writes partitioned JSON to S3.
6. Logs structured summary (recommendation count, MTD spend, severity breakdown).

Fails with HTTP 500 and full stack trace in CloudWatch Logs on error.

### S3 data lake

Single bucket with:

- **raw/** — immutable daily snapshots of cost and metrics JSON.
- **processed/** — recommendation output ready for Athena.
- **athena-results/** — query output location.

Lifecycle rule transitions `raw/` objects to STANDARD_IA after 90 days.

### Athena + Glue

A Glue crawler discovers JSON schema under `raw/cost/` and `processed/recommendations/`. Manual external table definitions live in `athena/create_tables.sql` with views for flattened queries.

### Recommendation engine

Pure Python module (`src/cost_platform/recommendations/engine.py`) shared by Lambda and local demo. Rules are threshold-based and conservative — savings are marked `estimated` or `manual_review_required` when exact pricing is unavailable.

### Dashboards

Two paths:

1. **Static HTML** — `scripts/generate_dashboard.py` produces `dashboard/index.html` from scan JSON.
2. **QuickSight** — optional; see `docs/quicksight_setup.md`.

### Local demo mode

Runs the same recommendation engine against `sample_data/*.json` without AWS credentials. Output goes to `reports/recommendations.md`.

## Operating modes

| Mode | Trigger | Data source |
|------|---------|-------------|
| `demo-seeded` | `make demo` | `sample_data/` fixtures |
| `aws-live` | EventBridge → Lambda | Cost Explorer, CloudWatch, describe APIs |

Set `COST_PLATFORM_MODE=aws-live` in Lambda environment (Terraform default).

## Data flow timing

- **Cost Explorer**: typically 24h delay for daily granularity.
- **CloudWatch**: 1–5 minute delay; 7-day lookback for utilization rules.
- **Glue crawler**: run after first S3 writes or on schedule; run `MSCK REPAIR TABLE` for new partitions.

## Well-Architected alignment

| Pillar | How this project addresses it |
|--------|-------------------------------|
| Cost Optimization | Idle detection, rightsizing signals, lifecycle opportunities |
| Operational Excellence | Scheduled scans, structured logs, alarms |
| Security | Least-privilege IAM, encrypted S3, no public access |
| Reliability | Lambda timeout buffer, fail-safe error handling |
| Performance Efficiency | Rightsizing recommendations from utilization data |

## Future extensions

- Publish custom CloudWatch metrics from Lambda (MTD spend, recommendation count) for alarm wiring.
- SNS/Slack notifications on high-severity recommendations.
- Reserved Instance / Savings Plan coverage analysis.
- Multi-region and Organizations-wide cost aggregation.
