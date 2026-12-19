\echo
\echo '=== 11a. Among people never contacted before, which ages respond best? ==='
-- Business question: new people are 86% of records; which of them should be called first?
-- Marketing decision: how to order the largest part of the call list.
-- Read across one year at a time. Age groups were chosen after seeing the data: test them.
SELECT CASE WHEN c.age < 35 THEN 'under 35' WHEN c.age < 60 THEN '35 to 59'
            ELSE '60 and over' END                                             AS age_group,
       COUNT(*) FILTER (WHERE c.contact_year = 2008)                           AS records_2008,
       ROUND(100 * AVG(o.subscribed) FILTER (WHERE c.contact_year = 2008), 1)  AS response_2008,
       COUNT(*) FILTER (WHERE c.contact_year > 2008)                           AS records_2009_10,
       ROUND(100 * AVG(o.subscribed) FILTER (WHERE c.contact_year > 2008), 1)  AS response_2009_10
FROM analytics.fct_campaign_contacts AS c
JOIN analytics.fct_campaign_outcomes AS o USING (contact_id)
WHERE c.poutcome = 'nonexistent'
GROUP BY age_group
ORDER BY MIN(c.age);

\echo '=== 11b. Is another call to the same person worth it? (2009-2010) ==='
-- Marketing decision: whether past subscribers deserve more attempts than other people.
-- The join makes one row per CALL. A yes is counted once, on the last recorded call.
-- Months are pooled here; docs/results/repeat_calls.csv makes the comparison within each month.
WITH calls AS (
    SELECT c.poutcome, n AS call_number,
           CASE WHEN n = o.campaign THEN o.subscribed ELSE 0 END AS said_yes
    FROM analytics.fct_campaign_contacts AS c
    JOIN analytics.fct_campaign_outcomes AS o USING (contact_id)
    CROSS JOIN LATERAL generate_series(1, o.campaign) AS n
    WHERE c.contact_year > 2008
)
SELECT poutcome AS history,
       CASE WHEN call_number <= 3 THEN call_number::TEXT ELSE '4+' END AS call_number,
       COUNT(*)                                                        AS calls,
       SUM(said_yes)                                                   AS subscriptions,
       ROUND(100.0 * AVG(said_yes), 1)                                 AS yes_per_100_calls
FROM calls
GROUP BY 1, 2
ORDER BY 1 DESC, 2;

\echo '=== 11c. How many calls did past subscribers get before the bank stopped? (2009-2010) ==='
SELECT CASE WHEN o.campaign <= 3 THEN o.campaign::TEXT ELSE '4+' END AS calls_made,
       COUNT(*)                                                      AS did_not_subscribe,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)            AS pct
FROM analytics.fct_campaign_contacts AS c
JOIN analytics.fct_campaign_outcomes AS o USING (contact_id)
WHERE c.poutcome = 'success' AND c.contact_year > 2008 AND o.subscribed = 0
GROUP BY 1
ORDER BY 1;
