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

\echo '=== 6c. If we make one more call, how likely is a yes? ==='
-- Fairer than 6b: every call is in the base, including early calls to people who were
-- called again later. Assumes a yes came on the last recorded call.
-- The join makes one row per CALL, not per contact. subscribed is counted only on the
-- last call, so the totals stay at 105,754 calls and 4,640 subscriptions.
WITH calls AS (
    SELECT c.contact_year, n AS call_number,
           CASE WHEN n = o.campaign THEN o.subscribed ELSE 0 END AS said_yes
    FROM analytics.fct_campaign_outcomes AS o
    JOIN analytics.fct_campaign_contacts AS c USING (contact_id)
    CROSS JOIN LATERAL generate_series(1, o.campaign) AS n
)
SELECT CASE WHEN call_number <= 3 THEN call_number::TEXT
            WHEN call_number <= 10 THEN '4-10'
            ELSE '11+' END                                              AS call_number,
       COUNT(*)                                                         AS calls,
       SUM(said_yes)                                                    AS subscriptions,
       ROUND(100.0 * AVG(said_yes), 1)                                  AS yes_per_100_calls,
       COUNT(*) FILTER (WHERE contact_year = 2008)                      AS calls_2008,
       ROUND(100.0 * AVG(said_yes) FILTER (WHERE contact_year = 2008), 1) AS yes_per_100_2008,
       COUNT(*) FILTER (WHERE contact_year > 2008)                      AS calls_2009_10,
       ROUND(100.0 * AVG(said_yes) FILTER (WHERE contact_year > 2008), 1) AS yes_per_100_2009_10
FROM calls
GROUP BY 1
ORDER BY MIN(calls.call_number);

\echo '=== 6d. What would a cap on calls have saved, and missed? ==='
-- Looks back at this data only. It is not a forecast: a cap needs to be tested.
SELECT cap,
       SUM(GREATEST(campaign - cap, 0))                                        AS calls_saved,
       ROUND(100.0 * SUM(GREATEST(campaign - cap, 0)) / SUM(campaign), 1)      AS pct_calls_saved,
       SUM(subscribed) FILTER (WHERE campaign > cap)                           AS subscriptions_missed,
       ROUND(100.0 * SUM(subscribed) FILTER (WHERE campaign > cap)
             / SUM(subscribed), 1)                                             AS pct_subscriptions_missed
FROM analytics.fct_campaign_outcomes
CROSS JOIN (VALUES (3), (5), (10)) AS caps (cap)
GROUP BY cap
ORDER BY cap;
