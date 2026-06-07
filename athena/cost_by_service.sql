-- Total spend by AWS service over the lookback window
-- Usage: replace database/table names if using Glue crawler naming

SELECT
  service,
  ROUND(SUM(cost_usd), 2) AS total_cost_usd,
  COUNT(DISTINCT cost_date) AS days_with_spend
FROM cost_opt_datalake.v_cost_by_service
WHERE service != 'Total'
GROUP BY service
ORDER BY total_cost_usd DESC;
