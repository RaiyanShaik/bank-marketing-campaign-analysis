"""Shared settings: file locations, source facts and the database connection."""

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, Engine, create_engine

ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = ROOT / "data/raw/additional/bank-additional/bank-additional-full.csv"
RAW_SHA256 = "74adfc578bf77a7ff4bb1ba4a9f8709d9e3c6907342959c2c8416847e0afb4d8"
EXPECTED_ROWS = 41_188

# Source column name -> database column name, in file order.
COLUMN_MAP = {
    "age": "age",
    "job": "job",
    "marital": "marital",
    "education": "education",
    "default": "credit_default",  # DEFAULT is a reserved word in SQL
    "housing": "housing",
    "loan": "loan",
    "contact": "contact",
    "month": "month",
    "day_of_week": "day_of_week",
    "duration": "duration",
    "campaign": "campaign",
    "pdays": "pdays",
    "previous": "previous",
    "poutcome": "poutcome",
    "emp.var.rate": "emp_var_rate",
    "cons.price.idx": "cons_price_idx",
    "cons.conf.idx": "cons_conf_idx",
    "euribor3m": "euribor3m",
    "nr.employed": "nr_employed",
    "y": "y",
}


def get_engine() -> Engine:
    """Connect with the settings in .env, so no password appears in code."""
    load_dotenv(ROOT / ".env")
    return create_engine(
        URL.create(
            "postgresql+psycopg",
            username=os.environ["POSTGRES_USER"],
            password=os.environ["POSTGRES_PASSWORD"],
            host=os.environ["POSTGRES_HOST"],
            port=int(os.environ["POSTGRES_PORT"]),
            database=os.environ["POSTGRES_DB"],
        )
    )
