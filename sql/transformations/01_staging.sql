-- Staging layer: one row per raw row, with real types, an inferred year and flags.
-- Grain: one contact record. The source has no customer ID.
CREATE SCHEMA IF NOT EXISTS staging;

DROP TABLE IF EXISTS staging.stg_bank_marketing;
CREATE TABLE staging.stg_bank_marketing (
    contact_id              INTEGER PRIMARY KEY,   -- = source_row_number
    contact_year            SMALLINT NOT NULL CHECK (contact_year BETWEEN 2008 AND 2010),
    contact_month           SMALLINT NOT NULL CHECK (contact_month BETWEEN 1 AND 12),
    period_month            DATE     NOT NULL,     -- first day of the inferred month
    day_of_week             TEXT     NOT NULL CHECK (day_of_week IN ('mon','tue','wed','thu','fri')),
    age                     SMALLINT NOT NULL CHECK (age BETWEEN 17 AND 98),
    job                     TEXT     NOT NULL,
    marital                 TEXT     NOT NULL,
    education               TEXT     NOT NULL,
    credit_default          TEXT     NOT NULL CHECK (credit_default IN ('yes','no','unknown')),
    housing                 TEXT     NOT NULL CHECK (housing IN ('yes','no','unknown')),
    loan                    TEXT     NOT NULL CHECK (loan IN ('yes','no','unknown')),
    contact                 TEXT     NOT NULL CHECK (contact IN ('cellular','telephone')),
    duration                INTEGER  NOT NULL CHECK (duration >= 0),
    campaign                SMALLINT NOT NULL CHECK (campaign >= 1),
    pdays                   SMALLINT CHECK (pdays <> 999),  -- NULL = not recorded
    previous                SMALLINT NOT NULL CHECK (previous >= 0),
    poutcome                TEXT     NOT NULL CHECK (poutcome IN ('failure','nonexistent','success')),
    emp_var_rate            NUMERIC(4,1) NOT NULL,
    cons_price_idx          NUMERIC(6,3) NOT NULL,
    cons_conf_idx           NUMERIC(4,1) NOT NULL,
    euribor3m               NUMERIC(5,3) NOT NULL,
    nr_employed             NUMERIC(6,1) NOT NULL,
    subscribed              SMALLINT NOT NULL CHECK (subscribed IN (0,1)),
    is_job_unknown          BOOLEAN  NOT NULL,
    is_marital_unknown      BOOLEAN  NOT NULL,
    is_education_unknown    BOOLEAN  NOT NULL,
    is_default_unknown      BOOLEAN  NOT NULL,
    is_housing_unknown      BOOLEAN  NOT NULL,
    is_loan_unknown         BOOLEAN  NOT NULL,
    is_previously_contacted BOOLEAN  NOT NULL,     -- from previous, not from pdays
    is_pdays_inconsistent   BOOLEAN  NOT NULL,     -- pdays = 999 although previous > 0
    is_duplicate            BOOLEAN  NOT NULL      -- repeats an earlier row; kept, not deleted
);

INSERT INTO staging.stg_bank_marketing
WITH month_numbers AS (
    SELECT r.*,
           array_position(
               ARRAY['jan','feb','mar','apr','may','jun','jul','aug','sep','oct','nov','dec'],
               r.month) AS month_number
    FROM raw.raw_bank_marketing AS r
),
year_steps AS (
    -- Rows are in date order, so a month lower than the one before starts a new year.
    SELECT m.*,
           CASE WHEN month_number < LAG(month_number) OVER (ORDER BY source_row_number)
                THEN 1 ELSE 0 END AS starts_new_year
    FROM month_numbers AS m
),
dated AS (
    SELECT s.*,
           2008 + SUM(starts_new_year) OVER (ORDER BY source_row_number) AS inferred_year,
           -- All 21 source columns must match for a row to count as a duplicate.
           ROW_NUMBER() OVER (
               PARTITION BY age, job, marital, education, credit_default, housing, loan,
                            contact, month, day_of_week, duration, campaign, pdays, previous,
                            poutcome, emp_var_rate, cons_price_idx, cons_conf_idx,
                            euribor3m, nr_employed, y
               ORDER BY source_row_number) AS copy_number
    FROM year_steps AS s
)
SELECT source_row_number,
       inferred_year,
       month_number,
       make_date(inferred_year::INT, month_number, 1),
       day_of_week,
       age::SMALLINT, job, marital, education, credit_default, housing, loan, contact,
       duration::INTEGER,
       campaign::SMALLINT,
       NULLIF(pdays::SMALLINT, 999),
       previous::SMALLINT,
       poutcome,
       emp_var_rate::NUMERIC, cons_price_idx::NUMERIC, cons_conf_idx::NUMERIC,
       euribor3m::NUMERIC, nr_employed::NUMERIC,
       CASE y WHEN 'yes' THEN 1 WHEN 'no' THEN 0 END,   -- anything else fails NOT NULL
       job = 'unknown', marital = 'unknown', education = 'unknown',
       credit_default = 'unknown', housing = 'unknown', loan = 'unknown',
       previous::SMALLINT > 0,
       pdays = '999' AND previous::SMALLINT > 0,
       copy_number > 1
FROM dated;

CREATE INDEX ON staging.stg_bank_marketing (period_month);
ANALYZE staging.stg_bank_marketing;
