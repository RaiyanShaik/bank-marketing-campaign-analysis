-- Raw layer: the source file exactly as delivered. Every source column is TEXT.
-- Column names are the only change; the mapping is in docs/data_dictionary.md.
CREATE SCHEMA IF NOT EXISTS raw;

DROP TABLE IF EXISTS raw.raw_bank_marketing;
CREATE TABLE raw.raw_bank_marketing (
    source_row_number INTEGER PRIMARY KEY,  -- position in the file = time order
    age TEXT, job TEXT, marital TEXT, education TEXT,
    credit_default TEXT, housing TEXT, loan TEXT,
    contact TEXT, month TEXT, day_of_week TEXT,
    duration TEXT, campaign TEXT, pdays TEXT, previous TEXT, poutcome TEXT,
    emp_var_rate TEXT, cons_price_idx TEXT, cons_conf_idx TEXT,
    euribor3m TEXT, nr_employed TEXT,
    y TEXT,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
