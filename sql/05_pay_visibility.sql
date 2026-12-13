-- Threshold uses a reported annual INR minimum, not annualised USD or a midpoint.
WITH scored AS (
  SELECT CASE WHEN usable_floor = 0 THEN 'No usable annual INR minimum'
              WHEN min_salary >= :floor_inr THEN 'At or above target'
              ELSE 'Below target' END AS label
  FROM jobs
  WHERE role_family <> 'Unclassified' AND work_mode = 'Remote only'
)
SELECT label, COUNT(*) AS n,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM scored
GROUP BY label
ORDER BY n DESC, label;
