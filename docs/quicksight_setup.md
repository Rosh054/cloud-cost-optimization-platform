# QuickSight Dashboard Setup (Optional)

Use this guide after the data lake has at least one day of `aws-live` scan data in S3 and Athena tables are queryable.

## Prerequisites

- Athena workgroup deployed (`terraform output athena_workgroup`).
- Glue crawler has run at least once on `raw/cost/` and `processed/recommendations/`.
- QuickSight account subscribed (admin must enable in us-east-1 for CE integration).

## Step 1: Connect Athena data source

1. Open **Amazon QuickSight** → **Datasets** → **New dataset**.
2. Choose **Athena**.
3. Select workgroup: `cost-opt-workgroup` (or your `project_name` prefix).
4. Select database: `cost_opt_datalake` (or Glue database from `terraform output glue_database`).
5. Choose table or custom SQL:
   - `v_cost_by_service` for service breakdown.
   - `v_recommendations` for findings.

## Step 2: Create analyses

Recommended visuals:

| Visual | Data | Type |
|--------|------|------|
| Month-to-date spend | Custom SQL on latest `raw_cost` partition | KPI |
| Cost by service | `v_cost_by_service` | Horizontal bar |
| Daily spend trend | `athena/daily_spend_trend.sql` | Line chart |
| Idle resources | `athena/idle_resources.sql` | Table |
| Top recommendations | `athena/recommendations.sql` | Table with severity color |

## Step 3: Publish dashboard

1. **Share** → publish dashboard to relevant IAM users/groups.
2. Set SPICE refresh schedule (daily, after collector runs ~06:00 UTC).

## Custom SQL example (MTD spend)

```sql
SELECT month_to_date_usd
FROM cost_opt_datalake.raw_cost
WHERE year = CAST(YEAR(CURRENT_DATE) AS VARCHAR)
  AND month = LPAD(CAST(MONTH(CURRENT_DATE) AS VARCHAR), 2, '0')
ORDER BY day DESC
LIMIT 1
```

## Screenshots placeholder

After publishing, save screenshots to:

```text
docs/quicksight/
  dashboard_overview.png
  cost_by_service.png
  recommendations_table.png
```

Reference them in the README once captured from your account.

## Fallback

If QuickSight is not available, use the static HTML dashboard:

```bash
make generate-dashboard
open dashboard/index.html
```

The static dashboard works with demo data and does not require AWS.
