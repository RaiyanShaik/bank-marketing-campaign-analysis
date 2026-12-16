\echo
\echo '=== 2. Which job and education groups respond most? ==='
-- Business question: which customer groups subscribe at the highest rate?
-- Marketing decision: whether job or education is worth using to build a call list.
-- Groups under 100 contacts are left out of the ranking. Compare response_pct with
-- period_adjusted_lift, which allows for when each group was contacted.
SELECT segment_type, segment_value, contacts, subscriptions,
       ROUND(100 * response_rate, 1)                                             AS response_pct,
       RANK() OVER (PARTITION BY segment_type ORDER BY response_rate DESC)       AS response_rank,
       period_adjusted_lift,
       RANK() OVER (PARTITION BY segment_type ORDER BY period_adjusted_lift DESC) AS adjusted_rank
FROM analytics.mart_customer_response
WHERE segment_type IN ('job', 'education') AND has_min_support
ORDER BY segment_type, response_rank;
