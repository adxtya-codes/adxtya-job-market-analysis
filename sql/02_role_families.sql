-- Role mix within remote-only tech; numerator and denominator are title-based.
SELECT role_family AS label, COUNT(*) AS n,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM jobs
WHERE role_family <> 'Unclassified' AND work_mode = 'Remote only'
GROUP BY role_family
ORDER BY n DESC, label;
