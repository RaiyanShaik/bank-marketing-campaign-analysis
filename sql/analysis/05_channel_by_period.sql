\echo
\echo '=== 5a. Cellular or telephone: comparison within each period ==='
-- Business question: does one channel respond better once timing is held constant?
-- Marketing decision: which number to try first when a customer has both.
-- Periods need 10 contacts on BOTH channels. Those under 100 are flagged, not hidden:
-- one such month proves little, but the pattern across many months is informative.
WITH by_period AS (
    SELECT period_month,
           SUM(contacts)      FILTER (WHERE contact = 'cellular')  AS cell_n,
           SUM(contacts)      FILTER (WHERE contact = 'telephone') AS tel_n,
           MAX(response_rate) FILTER (WHERE contact = 'cellular')  AS cell_rate,
           MAX(response_rate) FILTER (WHERE contact = 'telephone') AS tel_rate
    FROM analytics.mart_campaign_performance
    GROUP BY period_month
)
SELECT to_char(period_month, 'YYYY-MM') AS period, cell_n, tel_n,
       ROUND(100 * cell_rate, 1) AS cellular_pct,
       ROUND(100 * tel_rate, 1)  AS telephone_pct,
       ROUND(100 * (cell_rate - tel_rate), 1) AS difference_points,
       LEAST(cell_n, tel_n) < 100 AS small_sample
FROM by_period
WHERE cell_n >= 10 AND tel_n >= 10
ORDER BY period_month;

\echo '=== 5b. The same comparison overall, before and after allowing for period ==='
SELECT segment_value AS channel, contacts, ROUND(100 * response_rate, 1) AS response_pct,
       lift, period_adjusted_lift
FROM analytics.mart_customer_response
WHERE segment_type = 'contact'
ORDER BY channel;
