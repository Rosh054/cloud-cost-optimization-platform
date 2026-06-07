-- Daily total spend trend (aggregated across services)

SELECT
  cost_date,
  ROUND(SUM(cost_usd), 2) AS daily_total_usd
FROM cost_opt_datalake.v_cost_by_service
WHERE service != 'Total'
GROUP BY cost_date
ORDER BY cost_date;
