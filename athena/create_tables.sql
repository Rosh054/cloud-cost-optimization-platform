-- Athena external tables for the cost optimization data lake
-- Replace ${DATABASE} and ${BUCKET} before running, or use Terraform outputs.

CREATE DATABASE IF NOT EXISTS cost_opt_datalake;

-- Raw daily cost JSON (partitioned by year/month/day)
-- After Glue crawler runs, table may auto-exist as cost_raw.
-- Manual definition for explicit schema:

CREATE EXTERNAL TABLE IF NOT EXISTS cost_opt_datalake.raw_cost (
  source string,
  collected_at string,
  lookback_days int,
  month_to_date_usd double,
  daily_by_service array<struct<
    date: string,
    service: string,
    cost_usd: double
  >>,
  daily_by_account array<struct<
    date: string,
    account_id: string,
    cost_usd: double
  >>,
  daily_totals array<struct<
    date: string,
    total_cost_usd: double
  >>,
  total_by_service map<string, double>
)
PARTITIONED BY (
  year string,
  month string,
  day string
)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
LOCATION 's3://${BUCKET}/raw/cost/'
TBLPROPERTIES ('has_encrypted_data'='false');

-- Processed recommendations JSON
CREATE EXTERNAL TABLE IF NOT EXISTS cost_opt_datalake.recommendations (
  scan_date string,
  recommendations array<struct<
    resource_id: string,
    service: string,
    severity: string,
    reason: string,
    estimated_savings: double,
    savings_type: string,
    confidence: string,
    recommendation_text: string,
    generated_at: string
  >>
)
PARTITIONED BY (
  year string,
  month string,
  day string
)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
LOCATION 's3://${BUCKET}/processed/recommendations/'
TBLPROPERTIES ('has_encrypted_data'='false');

-- Flattened view for cost by service (query-friendly)
CREATE OR REPLACE VIEW cost_opt_datalake.v_cost_by_service AS
SELECT
  c.year,
  c.month,
  c.day,
  svc.date AS cost_date,
  svc.service,
  svc.cost_usd
FROM cost_opt_datalake.raw_cost c
CROSS JOIN UNNEST(c.daily_by_service) AS t(svc);

-- Flattened view for recommendations
CREATE OR REPLACE VIEW cost_opt_datalake.v_recommendations AS
SELECT
  r.year,
  r.month,
  r.day,
  r.scan_date,
  rec.resource_id,
  rec.service,
  rec.severity,
  rec.reason,
  rec.estimated_savings,
  rec.savings_type,
  rec.confidence,
  rec.recommendation_text,
  rec.generated_at
FROM cost_opt_datalake.recommendations r
CROSS JOIN UNNEST(r.recommendations) AS t(rec);

-- MSCK REPAIR after new partitions land:
-- MSCK REPAIR TABLE cost_opt_datalake.raw_cost;
-- MSCK REPAIR TABLE cost_opt_datalake.recommendations;
