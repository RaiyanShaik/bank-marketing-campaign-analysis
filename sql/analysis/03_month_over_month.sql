\echo
\echo '=== 3. How did volume and response change from one period to the next? ==='
-- Business question: when did performance shift sharply?
-- Marketing decision: which months to investigate before crediting a campaign change.
-- Some calendar months have no contacts, so LAG compares with the previous period that
-- has data; months_since_previous shows the gap.
WITH monthly AS (
    SELECT period_month, SUM(contacts) AS contacts,
           SUM(subscriptions)::NUMERIC / SUM(contacts) AS response_rate
    FROM analytics.mart_campaign_performance
    GROUP BY period_month
),
compared AS (
    SELECT *, LAG(period_month)  OVER w AS previous_month,
              LAG(contacts)      OVER w AS previous_contacts,
              LAG(response_rate) OVER w AS previous_rate
    FROM monthly
    WINDOW w AS (ORDER BY period_month)
)
SELECT to_char(period_month, 'YYYY-MM')                                AS period,
       (EXTRACT(YEAR FROM age(period_month, previous_month)) * 12
        + EXTRACT(MONTH FROM age(period_month, previous_month)))::INT  AS months_since_previous,
       contacts,
       contacts - previous_contacts                                    AS contacts_change,
       ROUND(100 * response_rate, 1)                                   AS response_pct,
       ROUND(100 * (response_rate - previous_rate), 1)                 AS change_in_points,
       LEAST(contacts, previous_contacts) < 100                        AS small_sample
FROM compared
ORDER BY period_month;
