-- Intentionally narrow title family. Business Analyst alone is not a match.
SELECT work_mode AS label, COUNT(*) AS n,
       SUM(CASE WHEN seniority = 'Junior' THEN 1 ELSE 0 END) AS junior_n
FROM jobs
WHERE analyst_title = 1
GROUP BY work_mode
ORDER BY n DESC, label;
