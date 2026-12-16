-- Data checks. Prints every check, then fails the run if any check failed.
CREATE TEMP TABLE checks AS
SELECT *, expected = actual AS passed
FROM (VALUES
    ('raw rows match the source file', 41188::NUMERIC,
        (SELECT COUNT(*) FROM raw.raw_bank_marketing)::NUMERIC),
    ('staging rows match raw',
        (SELECT COUNT(*) FROM raw.raw_bank_marketing),
        (SELECT COUNT(*) FROM staging.stg_bank_marketing)),
    ('contact rows match staging',
        (SELECT COUNT(*) FROM staging.stg_bank_marketing),
        (SELECT COUNT(*) FROM analytics.fct_campaign_contacts)),
    ('outcome rows match contacts after the join',
        (SELECT COUNT(*) FROM analytics.fct_campaign_contacts),
        (SELECT COUNT(*) FROM analytics.fct_campaign_contacts
         JOIN analytics.fct_campaign_outcomes USING (contact_id))),
    ('subscriptions match raw yes answers',
        (SELECT COUNT(*) FROM raw.raw_bank_marketing WHERE y = 'yes'),
        (SELECT SUM(subscribed) FROM analytics.fct_campaign_outcomes)),
    ('campaign mart contacts add up',
        (SELECT COUNT(*) FROM raw.raw_bank_marketing),
        (SELECT SUM(contacts) FROM analytics.mart_campaign_performance)),
    ('campaign mart subscriptions add up',
        (SELECT COUNT(*) FROM raw.raw_bank_marketing WHERE y = 'yes'),
        (SELECT SUM(subscriptions) FROM analytics.mart_campaign_performance)),
    ('segment types that do not add up to all contacts', 0,
        (SELECT COUNT(*) FROM (
            SELECT segment_type FROM analytics.mart_customer_response
            GROUP BY segment_type
            HAVING SUM(contacts) <> (SELECT COUNT(*) FROM raw.raw_bank_marketing)) AS t)),
    ('year-months found', 26,
        (SELECT COUNT(DISTINCT period_month) FROM staging.stg_bank_marketing)),
    ('months going backwards in file order', 0,
        (SELECT COUNT(*) FROM (
            SELECT period_month < LAG(period_month) OVER (ORDER BY contact_id) AS backwards
            FROM staging.stg_bank_marketing) AS t WHERE backwards)),
    -- The price index is published monthly, so it independently tests the inferred years:
    -- each year-month must have one value, and no value may appear in two year-months.
    ('year-month and price index pairs', 26,
        (SELECT COUNT(*) FROM (
            SELECT DISTINCT period_month, cons_price_idx FROM staging.stg_bank_marketing) AS t)),
    ('distinct price index values', 26,
        (SELECT COUNT(DISTINCT cons_price_idx) FROM staging.stg_bank_marketing)),
    ('pdays recorded without an earlier contact', 0,
        (SELECT COUNT(*) FROM staging.stg_bank_marketing
         WHERE pdays IS NOT NULL AND NOT is_previously_contacted)),
    ('previous outcome disagrees with previous contacts', 0,
        (SELECT COUNT(*) FROM staging.stg_bank_marketing
         WHERE (poutcome <> 'nonexistent') <> is_previously_contacted))
) AS c (check_name, expected, actual);

SELECT * FROM checks;

DO $$
DECLARE failed INTEGER;
BEGIN
    SELECT COUNT(*) INTO failed FROM checks WHERE passed IS NOT TRUE;
    IF failed > 0 THEN RAISE EXCEPTION '% data check(s) failed', failed; END IF;
END $$;
