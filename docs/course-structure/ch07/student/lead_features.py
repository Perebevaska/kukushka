"""Calendar features computed from each CRM row at scoring time."""

import pandas as pd


def add_calendar(frame):
    """Return a new frame with the hour, weekday and evening flag."""
    created = pd.to_datetime(frame["created"], errors="coerce")
    hour = created.dt.hour
    evening = (hour >= 19).astype(float).where(hour.notna())
    return frame.assign(hour=hour, weekday=created.dt.dayofweek, evening=evening)
