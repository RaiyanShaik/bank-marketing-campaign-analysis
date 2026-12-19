\echo
\echo '=== 10a. What did each subscription cost in calls, year by year? ==='
-- Business question: did the bank get better at selling, or did it just call fewer people?
-- Marketing decision: how much calling to plan, and which number to report to management.
-- A record can cover several calls, so calls = SUM(campaign), not COUNT(*).
-- 2008 covers May-December and 2010 covers March-November.
SELECT COALESCE(c.contact_year::TEXT, 'all')                             AS year,
       COUNT(*)                                                          AS records,
       SUM(o.campaign)                                                   AS calls,
       SUM(o.subscribed)                                                 AS subscriptions,
       ROUND(100 * AVG(o.subscribed), 1)                                 AS response_pct,
       ROUND(SUM(o.campaign)::NUMERIC / SUM(o.subscribed), 1)            AS calls_per_subscription,
       ROUND(100.0 * SUM(o.campaign) / SUM(SUM(o.campaign)) OVER w, 1)     AS pct_of_calls,
       ROUND(100.0 * SUM(o.subscribed) / SUM(SUM(o.subscribed)) OVER w, 1) AS pct_of_subscriptions
FROM analytics.fct_campaign_contacts AS c
JOIN analytics.fct_campaign_outcomes AS o USING (contact_id)
GROUP BY GROUPING SETS ((c.contact_year), ())
WINDOW w AS (PARTITION BY GROUPING(c.contact_year))
ORDER BY year;

\echo '=== 10b. Calls per subscription by customer history and channel, within each year ==='
-- Marketing decision: where the next call is best spent, and what it can cost.
-- Break-even: a call is worth making if its cost is below the value of one new deposit
-- divided by calls_per_subscription. The source has neither cost nor value.
-- Compare inside one year only: response rose so much over time that pooled figures mislead
-- (refusals look twice as efficient as new people overall, but not in 2009 or 2010).
SELECT s.segment_type, s.segment_value,
       SUM(o.subscribed) FILTER (WHERE c.contact_year = 2008)            AS subs_2008,
       ROUND(SUM(o.campaign) FILTER (WHERE c.contact_year = 2008)::NUMERIC
             / NULLIF(SUM(o.subscribed) FILTER (WHERE c.contact_year = 2008), 0), 1) AS calls_per_sub_2008,
       SUM(o.subscribed) FILTER (WHERE c.contact_year = 2009)            AS subs_2009,
       ROUND(SUM(o.campaign) FILTER (WHERE c.contact_year = 2009)::NUMERIC
             / NULLIF(SUM(o.subscribed) FILTER (WHERE c.contact_year = 2009), 0), 1) AS calls_per_sub_2009,
       SUM(o.subscribed) FILTER (WHERE c.contact_year = 2010)            AS subs_2010,
       ROUND(SUM(o.campaign) FILTER (WHERE c.contact_year = 2010)::NUMERIC
             / NULLIF(SUM(o.subscribed) FILTER (WHERE c.contact_year = 2010), 0), 1) AS calls_per_sub_2010,
       ROUND(SUM(o.campaign)::NUMERIC / SUM(o.subscribed), 1)            AS calls_per_sub_all
FROM analytics.fct_campaign_contacts AS c
JOIN analytics.fct_campaign_outcomes AS o USING (contact_id)
CROSS JOIN LATERAL (VALUES ('history', c.poutcome), ('channel', c.contact)) AS s (segment_type, segment_value)
GROUP BY s.segment_type, s.segment_value
ORDER BY s.segment_type DESC, calls_per_sub_2010;
