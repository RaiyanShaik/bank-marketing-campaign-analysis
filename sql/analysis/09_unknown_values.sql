\echo
\echo '=== 9. How much is unknown, and does it relate to response? ==='
-- Business question: can incomplete customer records be ignored safely?
-- Marketing decision: whether to keep, drop or complete records with missing details.
-- adjusted_lift_* compares actual subscriptions with those expected from each month's
-- average, as in mart_customer_response.
WITH contacts AS (
    SELECT s.*, AVG(subscribed) OVER (PARTITION BY period_month) AS period_rate
    FROM staging.stg_bank_marketing AS s
)
SELECT f.column_name,
       COUNT(*) FILTER (WHERE is_unknown)                                    AS unknown_rows,
       ROUND(100.0 * COUNT(*) FILTER (WHERE is_unknown) / COUNT(*), 2)       AS unknown_pct,
       ROUND(100 * AVG(subscribed) FILTER (WHERE is_unknown), 1)             AS response_pct_unknown,
       ROUND(100 * AVG(subscribed) FILTER (WHERE NOT is_unknown), 1)         AS response_pct_known,
       ROUND(SUM(subscribed) FILTER (WHERE is_unknown)
             / SUM(period_rate) FILTER (WHERE is_unknown), 2)                AS adjusted_lift_unknown,
       ROUND(SUM(subscribed) FILTER (WHERE NOT is_unknown)
             / SUM(period_rate) FILTER (WHERE NOT is_unknown), 2)            AS adjusted_lift_known
FROM contacts
CROSS JOIN LATERAL (VALUES
    ('job', is_job_unknown), ('marital', is_marital_unknown),
    ('education', is_education_unknown), ('credit_default', is_default_unknown),
    ('housing', is_housing_unknown), ('loan', is_loan_unknown)) AS f (column_name, is_unknown)
GROUP BY f.column_name
ORDER BY unknown_pct DESC;
