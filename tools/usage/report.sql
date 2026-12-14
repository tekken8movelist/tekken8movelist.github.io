-- Last 28 UTC dates including today. Counts represent documents, never people.
WITH counts AS (
  SELECT language, entry, tool,
    SUM(CASE WHEN event = 'impression' THEN total ELSE 0 END) AS impressions,
    SUM(CASE WHEN event = 'click' THEN total ELSE 0 END) AS clicks,
    SUM(CASE WHEN event = 'open' THEN total ELSE 0 END) AS opens,
    SUM(CASE WHEN event IN ('compare', 'filter', 'reveal') THEN total ELSE 0 END) AS active,
    SUM(CASE WHEN event = 'finish' THEN total ELSE 0 END) AS finished,
    SUM(CASE WHEN event = 'source' THEN total ELSE 0 END) AS source_visits,
    SUM(CASE WHEN event = 'customize' THEN total ELSE 0 END) AS edited,
    SUM(CASE WHEN event = 'pad' THEN total ELSE 0 END) AS changed_buttons,
    SUM(CASE WHEN event = 'share' THEN total ELSE 0 END) AS copied,
    SUM(CASE WHEN event = 'heatmap' THEN total ELSE 0 END) AS heatmap_selections,
    SUM(CASE WHEN event = 'relax' THEN total ELSE 0 END) AS relaxed
  FROM tool_counts
  WHERE day >= date('now', '-27 days') AND day <= date('now')
  GROUP BY language, entry, tool
)
SELECT language, entry, tool, impressions, clicks,
  CASE WHEN clicks <= impressions THEN ROUND(100.0 * clicks / NULLIF(impressions, 0), 1) END AS ctr_pct,
  opens, active,
  CASE WHEN active <= opens THEN ROUND(100.0 * active / NULLIF(opens, 0), 1) END AS active_pct,
  CASE WHEN tool = 'review' THEN finished END AS completed,
  CASE WHEN tool = 'review' AND finished <= active
    THEN ROUND(100.0 * finished / NULLIF(active, 0), 1) END AS completion_pct,
  CASE WHEN clicks > impressions OR active > opens OR finished > active THEN 'incomplete' END AS warning,
  source_visits, edited, changed_buttons, copied,
  CASE WHEN tool = 'strings' THEN heatmap_selections END AS heatmap_selections,
  CASE WHEN tool = 'finder' THEN relaxed END AS relaxed
FROM counts
ORDER BY opens DESC, impressions DESC, tool, language, entry;
