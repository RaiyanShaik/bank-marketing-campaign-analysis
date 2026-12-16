\echo
\echo '=== 4. Do people who said yes before say yes again? ==='
-- Business question: how strongly is the previous campaign outcome related to response?
-- Marketing decision: who to call first, and whether past refusals deserve another call.
-- Shown by year too, because response differs so much between years.
SELECT COALESCE(contact_year::TEXT, 'ALL') AS year, poutcome AS previous_outcome,
       COUNT(*)                            AS contacts,
       SUM(subscribed)                     AS subscriptions,
       ROUND(100 * AVG(subscribed), 1)     AS response_pct,
       COUNT(*) < 100                      AS small_sample
FROM analytics.fct_campaign_contacts
JOIN analytics.fct_campaign_outcomes USING (contact_id)
GROUP BY GROUPING SETS ((contact_year, poutcome), (poutcome))
ORDER BY contact_year NULLS FIRST, response_pct DESC;
