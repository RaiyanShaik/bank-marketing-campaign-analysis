"""Check that the Python libraries load and that PostgreSQL answers.

Run from the repo root: .venv/bin/python python/check_setup.py
"""

import os

import matplotlib
import numpy
import pandas as pd
import scipy
import sklearn
import statsmodels
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text

# Read the database settings from .env, so no password appears in the code.
load_dotenv()

for library in (pd, numpy, scipy, statsmodels, sklearn, matplotlib):
    print(f"{library.__name__:<12} {library.__version__}")

engine = create_engine(
    URL.create(
        "postgresql+psycopg",
        username=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        host=os.environ["POSTGRES_HOST"],
        port=int(os.environ["POSTGRES_PORT"]),
        database=os.environ["POSTGRES_DB"],
    )
)

# Ask PostgreSQL a question in SQL and get the answer back as a pandas table.
with engine.connect() as connection:
    answer = pd.read_sql(
        text("SELECT current_database() AS database, 2 + 2 AS two_plus_two"),
        connection,
    )

print(answer.to_string(index=False))
print("Setup OK: Python and PostgreSQL are talking to each other.")
