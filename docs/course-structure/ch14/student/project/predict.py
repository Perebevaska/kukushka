"""Обучение леса и журнал вызовов для одной смены."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier


FIXED_K = {120: 2, 20: 1}
BASE_RATES = {120: 120, 20: 20}


def normalize(images):
    rows = (images / 255).reshape(len(images), -1)
    spread = rows.std(axis=1, keepdims=True)
    return (rows - rows.mean(axis=1, keepdims=True)) / np.where(spread > 0, spread, 1)


def fit_model(training_path):
    with np.load(training_path) as data:
        return RandomForestClassifier(n_estimators=100, random_state=0).fit(
            normalize(data["X"]), data["y"]
        )


def predict_frames(model, shift_path):
    with np.load(shift_path) as data:
        return pd.DataFrame({
            "time": data["time"],
            "slot": data["slot"],
            "pred": model.predict(normalize(data["X"])),
        })


def empty_table(frame, key):
    wide = frame.pivot(index="time", columns="slot", values=key)
    ticks = pd.date_range(
        "2000-01-01 " + wide.index.min(), "2000-01-01 " + wide.index.max(), freq="15min"
    ).strftime("%H:%M")
    return wide.reindex(pd.Index(ticks, name="time")).eq(0)


def alert_table(frame, k=2):
    empty = empty_table(frame, "pred")
    enough = empty.rolling(k, min_periods=k).sum().eq(k)
    return enough & ~enough.shift(1, fill_value=False)


def episode_metrics(frame, signals):
    true = empty_table(frame, "true")
    alerts = signals.reindex_like(true).fillna(False).astype(bool)
    false = int((alerts & ~true).to_numpy().sum())
    delays = []
    missed, repeated = 0, 0
    for slot in true:
        start = None
        first = None
        truth = true[slot].to_numpy()
        calls = alerts[slot].to_numpy()
        for i, is_empty in enumerate(np.r_[truth, False]):
            if not is_empty:
                if start is not None and first is None:
                    missed += 1
                start = first = None
                continue
            if start is None:
                start = i
            if calls[i]:
                if first is None:
                    first = i
                    delays.append((first - start) * 15)
                else:
                    repeated += 1
    return {
        "n_alerts": int(alerts.to_numpy().sum()),
        "false": false,
        "missed": missed,
        "repeated": repeated,
        "delay_total": sum(delays),
        "delay_minutes": float(np.mean(delays)) if delays else 0.0,
    }


def cost(metrics, false_price):
    return (metrics["false"] * false_price + metrics["missed"] * 300
            + metrics["repeated"] * 30 + metrics["delay_total"])


def policy_table(frame):
    results = []
    for price in BASE_RATES:
        for k in (1, 2, 3):
            metrics = episode_metrics(frame, alert_table(frame, k))
            results.append({"price": price, "k": k, **metrics, "cost": cost(metrics, price)})
    return pd.DataFrame(results)


def decision_log(frame, choices=FIXED_K):
    result = frame[["time", "slot", "pred"]].copy()
    for price, k in choices.items():
        signals = alert_table(frame, k).stack()
        key = pd.MultiIndex.from_frame(result[["time", "slot"]])
        result[f"call{price}"] = signals.reindex(key).to_numpy(dtype=int)
    return result.sort_values(["time", "slot"]).reset_index(drop=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("shift", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    frames = predict_frames(fit_model(args.archive), args.shift)
    decision_log(frames).to_csv(args.output, index=False)


if __name__ == "__main__":
    main()
