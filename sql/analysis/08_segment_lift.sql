\echo
\echo '=== 8. Which segments stand out most after allowing for timing? ==='
-- Business question: which segments should be prioritized?
-- Marketing decision: the order in which to work through a limited call list.
-- Segments overlap (one contact is in a job, an age band and so on), so do not add rows.
-- Contact channel and weekday are left out: they describe the call, not the customer.
WITH eligible AS (
    SELECT *
    FROM analytics.mart_customer_response
    WHERE has_min_support
      AND segment_value <> 'unknown'
      AND segment_type NOT IN ('contact', 'day_of_week')
),
ranked AS (
    SELECT *, DENSE_RANK() OVER (ORDER BY period_adjusted_lift DESC) AS adjusted_rank,
              DENSE_RANK() OVER (ORDER BY lift DESC)                 AS raw_rank
    FROM eligible
)
SELECT adjusted_rank, raw_rank, segment_type, segment_value, contacts, subscriptions,
       ROUND(100 * response_rate, 1) AS response_pct, lift, period_adjusted_lift
FROM ranked
WHERE adjusted_rank <= 15
ORDER BY adjusted_rank, segment_type;
