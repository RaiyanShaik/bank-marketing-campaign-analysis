\echo
\echo '=== 6a. How many times were people contacted in this campaign? ==='
-- Business question: how concentrated is calling effort?
-- Marketing decision: whether a cap on calls per person is worth testing.
-- Descriptive only. campaign is the count up to the last contact, so it is known only
-- afterwards, and calling stops once someone subscribes. A falling response rate
-- therefore does NOT show that extra calls cause people to refuse.
SELECT MIN(campaign) AS min,
       PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY campaign) AS median,
       PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY campaign) AS p75,
       PERCENTILE_CONT(0.90) WITHIN GROUP (ORDER BY campaign) AS p90,
       PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY campaign) AS p99,
       MAX(campaign) AS max, ROUND(AVG(campaign), 2) AS mean,
       SUM(campaign) AS total_calls
FROM analytics.fct_campaign_outcomes;

\echo '=== 6b. Response by number of contacts ==='
SELECT CASE WHEN campaign <= 3 THEN campaign::TEXT
            WHEN campaign <= 5 THEN '4-5'
            WHEN campaign <= 10 THEN '6-10'
            ELSE '11+' END                                        AS contacts_made,
       COUNT(*)                                                   AS records,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)         AS pct_of_records,
       ROUND(100.0 * SUM(campaign) / SUM(SUM(campaign)) OVER (), 1) AS pct_of_calls,
       SUM(subscribed)                                            AS subscriptions,
       ROUND(100 * AVG(subscribed), 1)                            AS response_pct
FROM analytics.fct_campaign_outcomes
GROUP BY contacts_made
ORDER BY MIN(campaign);
