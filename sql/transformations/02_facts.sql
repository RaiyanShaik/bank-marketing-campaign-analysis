-- Analytics facts. Both tables have one row per contact and join 1:1 on contact_id,
-- so joining them cannot double-count.
-- They are separate on purpose: fct_campaign_contacts holds only what can be known
-- before the call; anything known only afterwards lives in fct_campaign_outcomes.
CREATE SCHEMA IF NOT EXISTS analytics;

DROP TABLE IF EXISTS analytics.fct_campaign_outcomes;
DROP TABLE IF EXISTS analytics.fct_campaign_contacts;

CREATE TABLE analytics.fct_campaign_contacts AS
SELECT contact_id, period_month, contact_year, contact_month, day_of_week, contact,
       age,
       CASE WHEN age < 25 THEN '17-24'
            WHEN age < 35 THEN '25-34'
            WHEN age < 45 THEN '35-44'
            WHEN age < 55 THEN '45-54'
            WHEN age < 65 THEN '55-64'
            ELSE '65+' END AS age_band,
       job, marital, education, credit_default, housing, loan,
       pdays, previous, poutcome, is_previously_contacted, is_pdays_inconsistent,
       emp_var_rate, cons_price_idx, cons_conf_idx, euribor3m, nr_employed,
       is_duplicate
FROM staging.stg_bank_marketing;
ALTER TABLE analytics.fct_campaign_contacts ADD PRIMARY KEY (contact_id);
CREATE INDEX ON analytics.fct_campaign_contacts (period_month, contact);

CREATE TABLE analytics.fct_campaign_outcomes AS
SELECT contact_id, duration, campaign, subscribed
FROM staging.stg_bank_marketing;
ALTER TABLE analytics.fct_campaign_outcomes
    ADD PRIMARY KEY (contact_id),
    ADD FOREIGN KEY (contact_id) REFERENCES analytics.fct_campaign_contacts (contact_id);

ANALYZE analytics.fct_campaign_contacts;
ANALYZE analytics.fct_campaign_outcomes;
