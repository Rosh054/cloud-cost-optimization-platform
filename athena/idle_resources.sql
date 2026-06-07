-- Idle and underutilized resources from latest recommendations scan
-- Filters EC2, RDS, and unattached EBS findings

SELECT
  scan_date,
  resource_id,
  service,
  severity,
  reason,
  estimated_savings,
  savings_type,
  recommendation_text
FROM cost_opt_datalake.v_recommendations
WHERE service IN ('EC2', 'RDS', 'EBS')
  AND (
    LOWER(reason) LIKE '%cpu%'
    OR LOWER(reason) LIKE '%unattached%'
    OR LOWER(reason) LIKE '%idle%'
  )
ORDER BY
  CASE severity
    WHEN 'critical' THEN 1
    WHEN 'high' THEN 2
    WHEN 'medium' THEN 3
    ELSE 4
  END,
  scan_date DESC;
