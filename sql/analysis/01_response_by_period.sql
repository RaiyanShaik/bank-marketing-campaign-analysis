\echo
\echo '=== 1. How many contacts and subscriptions were there, overall and by period? ==='
-- Business question: how did campaign volume and response change over time?
-- Marketing decision: what response to plan for, and how far past results can be trusted
-- as a benchmark for the next campaign.
-- The ROLLUP adds year subtotals and a grand total; never sum this output, or
-- contacts are counted three times.
SELECT COALESCE(contact_year::TEXT, 'ALL')                    AS year,
       COALESCE(to_char(period_month, 'YYYY-MM'), 'total')    AS period,
       COUNT(*)                                               AS contacts,
       SUM(subscribed)                                        AS subscriptions,
       ROUND(100 * AVG(subscribed), 1)                        AS response_pct
FROM analytics.fct_campaign_contacts
JOIN analytics.fct_campaign_outcomes USING (contact_id)
GROUP BY ROLLUP (contact_year, period_month)
ORDER BY contact_year NULLS LAST, period_month NULLS LAST;
