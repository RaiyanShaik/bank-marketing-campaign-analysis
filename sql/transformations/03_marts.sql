-- Marts: small aggregated tables that feed the analyses and Tableau.

-- Grain: period x channel.
DROP TABLE IF EXISTS analytics.mart_campaign_performance;
CREATE TABLE analytics.mart_campaign_performance AS
SELECT c.period_month,
       c.contact,
       COUNT(*)                        AS contacts,
       SUM(o.subscribed)               AS subscriptions,
       ROUND(AVG(o.subscribed), 4)     AS response_rate,
       COUNT(*) >= 100                 AS has_min_support
FROM analytics.fct_campaign_contacts AS c
JOIN analytics.fct_campaign_outcomes AS o USING (contact_id)
GROUP BY c.period_month, c.contact;
ALTER TABLE analytics.mart_campaign_performance ADD PRIMARY KEY (period_month, contact);

-- Grain: one segment value within one segment type.
-- Do not add contacts across segment types: every contact appears once in each type.
--   lift                 = segment response rate / overall response rate
--   expected             = subscriptions if each contact had responded at the average
--                          rate of its own month
--   period_adjusted_lift = actual / expected. This removes the effect of a segment being
--                          contacted more in high-response months. It is still an
--                          association, not a causal effect.
DROP TABLE IF EXISTS analytics.mart_customer_response;
CREATE TABLE analytics.mart_customer_response AS
WITH contacts AS (
    SELECT c.*, o.subscribed,
           AVG(o.subscribed) OVER (PARTITION BY c.period_month) AS period_rate,
           AVG(o.subscribed) OVER ()                            AS overall_rate
    FROM analytics.fct_campaign_contacts AS c
    JOIN analytics.fct_campaign_outcomes AS o USING (contact_id)
)
SELECT s.segment_type,
       s.segment_value,
       COUNT(*)                                                AS contacts,
       SUM(subscribed)                                         AS subscriptions,
       ROUND(AVG(subscribed), 4)                               AS response_rate,
       ROUND(AVG(subscribed) / MAX(overall_rate), 3)           AS lift,
       ROUND(SUM(period_rate), 1)                              AS expected_subscriptions,
       ROUND(SUM(subscribed) / SUM(period_rate), 3)            AS period_adjusted_lift,
       COUNT(*) >= 100                                         AS has_min_support
FROM contacts
CROSS JOIN LATERAL (VALUES
    ('job', job), ('education', education), ('marital', marital), ('age_band', age_band),
    ('credit_default', credit_default), ('housing', housing), ('loan', loan),
    ('poutcome', poutcome), ('contact', contact), ('day_of_week', day_of_week)
) AS s (segment_type, segment_value)
GROUP BY s.segment_type, s.segment_value;
ALTER TABLE analytics.mart_customer_response ADD PRIMARY KEY (segment_type, segment_value);
