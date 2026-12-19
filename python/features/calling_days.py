"""Infer which records belong to the same calling day.

The source has no dates, but it is in date order. So an unbroken run of records with the same
weekday, inside one month, is treated as one day. This is an approximation: a few records out
of order split a day in two, and two quiet weeks can merge into one.

Why it matters: people called on one day share that day's news, staff and call list, so they
are not independent. Treating them as independent makes some findings look more certain than
they are.
"""

import numpy as np
import pandas as pd


def calling_day(frame: pd.DataFrame) -> np.ndarray:
    """Day number for each record. The frame must be in time order."""
    changed = (frame["day_of_week"] != frame["day_of_week"].shift()) | (
        frame["period"] != frame["period"].shift())
    return changed.cumsum().to_numpy()


def resample_days(day: np.ndarray, period: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Row numbers for one bootstrap draw: whole days, redrawn within each month."""
    starts = np.flatnonzero(np.r_[True, day[1:] != day[:-1]])
    ends = np.r_[starts[1:], len(day)]
    month = period[starts]
    drawn = np.concatenate([
        rng.choice(np.flatnonzero(month == m), (month == m).sum()) for m in np.unique(month)])
    return np.concatenate([np.arange(starts[i], ends[i]) for i in drawn])
