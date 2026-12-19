-- Scores for the test period only, written by python/modeling/train.py.
-- Grain: one test-period contact record. Joins 1:1 to the facts on contact_id.
-- Training records are left out because a model always looks too good on its own training data.
-- No foreign key: it would stop `make transform` from rebuilding the facts. A test checks it.
CREATE SCHEMA IF NOT EXISTS analytics;

DROP TABLE IF EXISTS analytics.model_scores;
CREATE TABLE analytics.model_scores (
    contact_id      INTEGER PRIMARY KEY,
    model_name      TEXT             NOT NULL,
    score           DOUBLE PRECISION NOT NULL CHECK (score BETWEEN 0 AND 1),
    month_decile    SMALLINT         NOT NULL CHECK (month_decile BETWEEN 1 AND 10),  -- 1 = call first
    rule_decile     SMALLINT         NOT NULL CHECK (rule_decile BETWEEN 1 AND 10),
    above_threshold BOOLEAN          NOT NULL
);
