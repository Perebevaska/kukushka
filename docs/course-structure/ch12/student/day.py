import argparse

import numpy as np
import pandas as pd


ISSUED_AT = pd.Timestamp("2026-07-31 20:00")
HOUR = pd.Timedelta(hours=1)


def issue_day(history_path, output_path):
    history = pd.read_csv(history_path, parse_dates=["datetime"]).set_index("datetime")["orders"]
    known = history.loc[history.index + HOUR <= ISSUED_AT].sort_index()
    targets = pd.date_range("2026-08-01", periods=24, freq="h", name="datetime")
    sources = pd.DataFrame(
        {week: known.reindex(targets - pd.Timedelta(weeks=week)).to_numpy()
         for week in range(1, 5)},
        index=targets,
    )
    if sources.isna().any().any():
        raise ValueError("Для выпуска нужны все четыре недельных значения на каждый час.")
    forecast = sources.mean(axis=1)
    working = (targets.hour >= 7) & (targets.hour <= 22)
    staff = np.where(working, np.maximum(1, np.ceil(forecast / 6)), 0).astype(int)
    plan = pd.DataFrame({"mean4w": forecast, "staff": staff, "y": np.nan}, index=targets)
    assert plan.index.equals(targets) and plan.loc[targets[-1], "mean4w"] == sources.iloc[-1].sum() / 4
    plan.to_csv(output_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("history")
    parser.add_argument("output")
    args = parser.parse_args()
    issue_day(args.history, args.output)
