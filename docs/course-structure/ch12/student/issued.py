import argparse

import numpy as np
import pandas as pd


ISSUED_AT = pd.Timestamp("2026-08-31 19:00")
HOUR = pd.Timedelta(hours=1)


def issue(history_path, output_path):
    history = pd.read_csv(history_path, parse_dates=["datetime"]).set_index("datetime")["orders"]
    if not history.index.is_unique:
        raise ValueError("В истории есть повторные часовые метки.")
    history = history.loc[history.index + HOUR <= ISSUED_AT].sort_index()
    targets = pd.date_range("2026-09-01", periods=24, freq="h", name="datetime")
    candidates = pd.DataFrame(
        {week: history.reindex(targets - pd.Timedelta(weeks=week)).to_numpy()
         for week in range(1, 5)},
        index=targets,
    )
    plan = pd.DataFrame({
        "week": candidates[1],
        "mean4w": candidates.mean(axis=1),
        "n_weeks": candidates.count(axis=1),
    }, index=targets)
    if plan[["week", "mean4w"]].isna().any().any():
        raise ValueError("Для каждого часа нужен источник недельного прогноза и среднего.")
    work = (targets.hour >= 7) & (targets.hour <= 22)
    for forecast in ("week", "mean4w"):
        plan[f"staff_{forecast}"] = np.where(
            work, np.maximum(1, np.ceil(plan[forecast] / 6)), 0
        ).astype(int)
    plan.to_csv(output_path)
    return plan, candidates


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("history")
    parser.add_argument("output")
    args = parser.parse_args()
    issue(args.history, args.output)
