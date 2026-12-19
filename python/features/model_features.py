"""Choose the model's inputs and split the records by time.

Prediction time: just before the call is made. Anything known only afterwards is banned.
"""

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from config import get_engine
from features.calling_days import calling_day

TRAIN_SHARE = 0.70

# Who the customer is, what happened before, and how and when the call is planned.
CUSTOMER_CATEGORIES = [
    "job", "marital", "education", "credit_default", "housing", "loan", "poutcome",
    "contact", "day_of_week",
]
CUSTOMER_NUMBERS = ["age", "previous", "pdays"]
ECONOMY = ["emp_var_rate", "cons_price_idx", "cons_conf_idx", "euribor3m", "nr_employed"]

# Known only after the call. duration is never loaded for modeling at all.
POST_CONTACT = {"duration", "campaign", "subscribed", "y"}

# contact_month and contact_year are left out: the training rows cover less than one year,
# so a model could only memorise which months were good, not learn a yearly pattern.
FEATURE_SETS = {
    "customer": CUSTOMER_CATEGORIES + CUSTOMER_NUMBERS,
    "customer_economy": CUSTOMER_CATEGORIES + CUSTOMER_NUMBERS + ECONOMY,
}
# Sensitivity runs only. campaign is the final number of calls, so these are not usable.
SENSITIVITY_SETS = {
    f"{name}_plus_campaign": columns + ["campaign"] for name, columns in FEATURE_SETS.items()
}


def load_model_data() -> pd.DataFrame:
    """Pre-contact columns, the target, and campaign for the sensitivity run, in time order."""
    frame = pd.read_sql(
        """SELECT c.*, o.campaign, o.subscribed
           FROM analytics.fct_campaign_contacts AS c
           JOIN analytics.fct_campaign_outcomes AS o USING (contact_id)
           ORDER BY contact_id""",
        get_engine(),
    )
    frame["period"] = pd.to_datetime(frame["period_month"]).dt.strftime("%Y-%m")
    frame["calling_day"] = calling_day(frame)  # for intervals only, never a model input
    numbers = CUSTOMER_NUMBERS + ECONOMY + ["campaign"]
    frame[numbers] = frame[numbers].astype(float)
    return frame


def split_by_time(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """First 70% of records for training, last 30% for the final test. No shuffling."""
    if not frame["contact_id"].is_monotonic_increasing:
        raise ValueError("Records must be in time order")
    cut = int(len(frame) * TRAIN_SHARE)
    return frame.iloc[:cut], frame.iloc[cut:]


def make_preprocessor(columns: list[str], scale: bool) -> ColumnTransformer:
    """One-hot encode categories. For the linear model, also scale and fill numbers."""
    categories = [c for c in columns if c in CUSTOMER_CATEGORIES]
    numbers = [c for c in columns if c not in CUSTOMER_CATEGORIES]
    number_step = (
        # pdays is empty for most people, so the model also gets an "is empty" flag.
        make_pipeline(
            SimpleImputer(strategy="constant", fill_value=0, add_indicator=True,
                          keep_empty_features=True),
            StandardScaler())
        if scale else "passthrough"  # boosting handles empty values and scale by itself
    )
    return ColumnTransformer([
        ("categories", OneHotEncoder(handle_unknown="ignore", sparse_output=False), categories),
        ("numbers", number_step, numbers),
    ])
