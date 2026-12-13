-- Work modes among title-matched tech postings. Keep unstated and mixed labels distinct.
SELECT work_mode AS label, COUNT(*) AS n,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM jobs
WHERE role_family <> 'Unclassified'
GROUP BY work_mode
ORDER BY n DESC, label;
