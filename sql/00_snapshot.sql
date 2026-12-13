-- Funnel totals and observed period, used in the dashboard header.
SELECT COUNT(*) AS india_n,
       COUNT(*) FILTER (WHERE role_family <> 'Unclassified') AS tech_n,
       COUNT(*) FILTER (WHERE role_family <> 'Unclassified' AND work_mode = 'Remote only') AS remote_tech_n,
       COUNT(*) FILTER (WHERE analyst_title = 1 AND work_mode = 'Remote only' AND seniority = 'Junior') AS junior_remote_analyst_n,
       MIN(date_posted) AS first_day, MAX(date_posted) AS last_day
FROM jobs;
