\echo '=== 12a. Is 2010 really below 2009 when both cover the same months? ==='
-- Marketing decision: how to report a year that starts late or ends early.
-- 2009 has ten months of records (March to December); 2010 has nine (March to November).
SELECT c.contact_year, SUM(o.campaign) AS calls, SUM(o.subscribed) AS subscriptions,
       SUM(o.subscribed) FILTER (WHERE c.contact_month BETWEEN 3 AND 11)
           AS subscriptions_mar_to_nov
FROM analytics.fct_campaign_contacts AS c
JOIN analytics.fct_campaign_outcomes AS o USING (contact_id)
WHERE c.contact_year > 2008
GROUP BY 1 ORDER BY 1;

\echo '=== 12b. Who are the "past subscribers"? Days since their last contact ==='
-- Marketing decision: whether the advice covers old customers, or only a fresh yes.
-- The source gives this number for every past subscriber, but for few past refusals.
SELECT poutcome AS history, COUNT(*) AS records, COUNT(pdays) AS days_known,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY pdays)  AS median_days,
       PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY pdays) AS days_95_pct,
       MAX(pdays) AS longest
FROM analytics.fct_campaign_contacts
WHERE poutcome <> 'nonexistent'
GROUP BY 1 ORDER BY 1 DESC;

\echo '=== 12c. When were the calls after the tenth made? ==='
-- Marketing decision: whether a ten-call limit would still save anything.
SELECT c.contact_year, SUM(o.campaign) AS calls,
       SUM(GREATEST(o.campaign - 10, 0)) AS calls_after_tenth,
       COUNT(*) FILTER (WHERE o.campaign > 10 AND o.subscribed = 1) AS yes_after_tenth,
       ROUND(100.0 * COUNT(*) FILTER (WHERE o.campaign = 1 AND o.subscribed = 1) / COUNT(*), 1)
           AS yes_per_100_first_calls
FROM analytics.fct_campaign_contacts AS c
JOIN analytics.fct_campaign_outcomes AS o USING (contact_id)
GROUP BY 1 ORDER BY 1;

\echo '=== 12d. What would past refusals score if they responded like new people that month? ==='
-- Marketing decision: whether the higher overall rate of past refusals is only timing.
WITH new_people AS (
    SELECT c.period_month, AVG(o.subscribed) AS rate
    FROM analytics.fct_campaign_contacts AS c
    JOIN analytics.fct_campaign_outcomes AS o USING (contact_id)
    WHERE c.poutcome = 'nonexistent' GROUP BY 1
)
SELECT ROUND(100.0 * AVG(o.subscribed), 1) AS actual_pct,
       ROUND(100.0 * AVG(n.rate), 1)       AS new_people_same_months_pct
FROM analytics.fct_campaign_contacts AS c
JOIN analytics.fct_campaign_outcomes AS o USING (contact_id)
JOIN new_people AS n USING (period_month)
WHERE c.poutcome = 'failure';

\echo '=== 12e. Did past subscribers get fewer tries than everyone else? (2009-2010) ==='
-- Marketing decision: whether the bank treated its best group differently. It shows how often
-- calling stopped after one call, not why: the file has no reason for stopping.
SELECT CASE WHEN c.poutcome = 'success' THEN 'past subscribers' ELSE 'everyone else' END AS who,
       COUNT(*) AS did_not_subscribe,
       ROUND(100.0 * AVG((o.campaign = 1)::INT), 1) AS pct_called_once
FROM analytics.fct_campaign_contacts AS c
JOIN analytics.fct_campaign_outcomes AS o USING (contact_id)
WHERE c.contact_year > 2008 AND o.subscribed = 0
GROUP BY 1 ORDER BY 1 DESC;

\echo '=== 12f. Did better lists cause the higher response? 2010 response, reweighted to 2008 lists ==='
-- Marketing decision: whether list quality explains the rise. Lists are described only by
-- history and channel, so this cannot rule out other differences.
WITH cells AS (
    SELECT c.contact_year, c.poutcome, c.contact, COUNT(*) AS n, AVG(o.subscribed) AS rate
    FROM analytics.fct_campaign_contacts AS c
    JOIN analytics.fct_campaign_outcomes AS o USING (contact_id)
    GROUP BY 1, 2, 3
)
SELECT ROUND(100 * SUM(a.n * a.rate) / SUM(a.n), 1)     AS response_2008,
       ROUND(100 * SUM(a.n * b.rate) / SUM(a.n), 1)     AS response_2010_with_2008_lists,
       (SELECT ROUND(100 * SUM(n * rate) / SUM(n), 1) FROM cells WHERE contact_year = 2010)
                                                        AS response_2010
FROM cells AS a JOIN cells AS b USING (poutcome, contact)
WHERE a.contact_year = 2008 AND b.contact_year = 2010;

\echo '=== 12g. How much of the past subscribers share is timing? ==='
-- Marketing decision: how to describe the size of this group without flattering it.
WITH months AS (
    SELECT c.poutcome = 'success' AS past, c.contact_year, o.subscribed,
           AVG(o.subscribed) OVER (PARTITION BY c.period_month) AS month_rate
    FROM analytics.fct_campaign_contacts AS c
    JOIN analytics.fct_campaign_outcomes AS o USING (contact_id)
)
SELECT ROUND(100 * AVG(past::INT), 1)                                     AS pct_of_contacts,
       ROUND(100.0 * SUM(subscribed) FILTER (WHERE past) / SUM(subscribed), 1) AS pct_of_subscriptions,
       ROUND(100 * SUM(month_rate) FILTER (WHERE past) / SUM(subscribed), 1)
           AS pct_if_average_for_their_months,
       ROUND(100 * AVG((contact_year > 2008)::INT) FILTER (WHERE past), 1)     AS pct_past_after_2008,
       ROUND(100 * AVG((contact_year > 2008)::INT) FILTER (WHERE NOT past), 1) AS pct_others_after_2008
FROM months;

\echo '=== 12h. Do recent subscribers respond only in the first few days? ==='
-- Marketing decision: whether a second yes looks like the tail end of the same sale.
SELECT c.contact_year,
       CASE WHEN c.pdays <= 5 THEN '0-5 days' ELSE '6-27 days' END AS since_last_contact,
       COUNT(*)                            AS contacts,
       ROUND(100 * AVG(o.subscribed), 1)   AS response_rate
FROM analytics.fct_campaign_contacts AS c
JOIN analytics.fct_campaign_outcomes AS o USING (contact_id)
WHERE c.poutcome = 'success' AND c.contact_year > 2008
GROUP BY 1, 2
ORDER BY 1, 2;
