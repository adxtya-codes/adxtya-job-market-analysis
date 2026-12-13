-- Compare two cohorts on the same 100% scale, with explicit denominators.
WITH cohorts AS (
  SELECT work_mode AS cohort, seniority AS label, COUNT(*) AS n
  FROM jobs
  WHERE role_family <> 'Unclassified' AND work_mode IN ('Remote only','On-site only')
  GROUP BY work_mode, seniority
), levels(label, sort_key) AS (
  VALUES ('Junior',1), ('Mid-level',2), ('Senior',3), ('Staff',4), ('C-level',5), ('Not stated / other',6)
), modes(cohort) AS (VALUES ('Remote only'), ('On-site only'))
SELECT modes.cohort, levels.label, COALESCE(cohorts.n,0) AS n,
       SUM(COALESCE(cohorts.n,0)) OVER (PARTITION BY modes.cohort) AS total,
       ROUND(100.0 * COALESCE(cohorts.n,0) /
             NULLIF(SUM(COALESCE(cohorts.n,0)) OVER (PARTITION BY modes.cohort),0), 1) AS pct
FROM modes CROSS JOIN levels
LEFT JOIN cohorts ON cohorts.cohort = modes.cohort AND cohorts.label = levels.label
ORDER BY levels.sort_key, modes.cohort DESC;
