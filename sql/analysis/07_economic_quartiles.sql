\echo
\echo '=== 7. How does response vary with economic conditions? ==='
-- Business question: is response associated with the economic climate?
-- Marketing decision: none directly, as a bank cannot set these rates. Background for
-- forecasts only: there are 26 months here, not 41,188 independent observations.
-- NTILE makes four equal-sized groups, so rows with the same value can fall in
-- neighbouring quartiles (see where a minimum equals the previous maximum).
-- These indicators move with time, so this shows association, not cause.
WITH indicators AS (
    SELECT contact_id, i.indicator, i.value, subscribed
    FROM analytics.fct_campaign_contacts
    JOIN analytics.fct_campaign_outcomes USING (contact_id)
    CROSS JOIN LATERAL (VALUES
        ('euribor3m', euribor3m), ('emp_var_rate', emp_var_rate),
        ('nr_employed', nr_employed), ('cons_price_idx', cons_price_idx),
        ('cons_conf_idx', cons_conf_idx)) AS i (indicator, value)
),
quartiles AS (
    SELECT *, NTILE(4) OVER (PARTITION BY indicator ORDER BY value, contact_id) AS quartile
    FROM indicators
)
SELECT indicator, quartile, MIN(value) AS min_value, MAX(value) AS max_value,
       COUNT(*) AS contacts, ROUND(100 * AVG(subscribed), 1) AS response_pct
FROM quartiles
GROUP BY indicator, quartile
ORDER BY indicator, quartile;
