-- All recommendations from the latest partition

SELECT
  scan_date,
  service,
  severity,
  resource_id,
  reason,
  estimated_savings,
  savings_type,
  confidence,
  recommendation_text,
  generated_at
FROM cost_opt_datalake.v_recommendations
WHERE year = CAST(YEAR(CURRENT_DATE) AS VARCHAR)
  AND month = LPAD(CAST(MONTH(CURRENT_DATE) AS VARCHAR), 2, '0')
ORDER BY
  CASE severity
    WHEN 'critical' THEN 1
    WHEN 'high' THEN 2
    WHEN 'medium' THEN 3
    ELSE 4
  END,
  estimated_savings DESC NULLS LAST;
