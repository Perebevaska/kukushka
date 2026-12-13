"""Fit or replay a dated daily revenue forecast."""
import argparse
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import (
    GradientBoostingRegressor,
    HistGradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.linear_model import LinearRegression

KEYS = ["date", "shop_id"]
CALENDAR = [*KEYS, "city", "format", "holiday", "promo"]
WEATHER = ["temp", "rain"]
FEATURES = [
    *WEATHER, "holiday", "promo", "dow", "month", "weekend", "day_n",
    "shop_id", "format",
]
PROCEDURES = ["linear", "forest", "gradient", "hist", "trend_hist"]
CHOSEN = "hist"


def read_table(path):
    frame = pd.read_csv(path, parse_dates=["date"])
    if frame[KEYS].isna().any().any() or frame.duplicated(KEYS).any():
        raise ValueError(f"{path}: ключи date, shop_id должны быть полными и уникальными")
    return frame


def feature_table(frame):
    dates = frame["date"].dt
    features = frame.assign(
        dow=dates.dayofweek,
        month=dates.month,
        weekend=(dates.dayofweek >= 5).astype(int),
        day_n=(frame["date"] - pd.Timestamp("2024-01-01")).dt.days,
    )
    return pd.get_dummies(features[FEATURES], dtype=int)


def estimators():
    return {
        "linear": LinearRegression(),
        "forest": RandomForestRegressor(n_estimators=100, min_samples_leaf=3, random_state=0),
        "gradient": GradientBoostingRegressor(random_state=0),
        "hist": HistGradientBoostingRegressor(random_state=0),
        "trend_hist": HistGradientBoostingRegressor(random_state=0),
    }


def fit_release(data, as_of, procedures=(CHOSEN,)):
    as_of = pd.Timestamp(as_of)
    history = data.loc[data["date"] < as_of].sort_values(["shop_id", "date"])
    if history.empty:
        raise ValueError("Нет истории строго до даты выпуска")
    X = feature_table(history)
    y = history["revenue_k"]
    weather = history.groupby(history["date"].dt.month)[WEATHER].mean()
    weekly = (
        history.assign(dow=history["date"].dt.dayofweek)
        .drop_duplicates(["shop_id", "dow"], keep="last")
        .set_index(["shop_id", "dow"])["revenue_k"]
    )
    models = {}
    candidates = estimators()
    for name in procedures:
        model = candidates[name]
        if name == "trend_hist":
            if (y <= 0).any():
                raise ValueError("Для логарифмического тренда выручка должна быть положительной")
            trend = LinearRegression().fit(X[["day_n"]], np.log(y))
            level = np.exp(trend.predict(X[["day_n"]]))
            model.fit(X.drop(columns="day_n"), y.to_numpy() / level)
        else:
            trend = None
            model.fit(X, y)
        models[name] = (model, trend)
    return {
        "as_of": as_of,
        "weather": weather,
        "weekly": weekly,
        "columns": X.columns,
        "models": models,
        "last_history": history["date"].max(),
    }


def request_features(state, request):
    future = request[CALENDAR].copy()
    if future.empty or future["date"].isna().any() or (future["date"] < state["as_of"]).any():
        raise ValueError("Календарь должен содержать даты начиная с выпуска")
    months = future["date"].dt.month
    future[WEATHER] = state["weather"].reindex(months).to_numpy()
    if future[WEATHER].isna().any().any():
        raise ValueError("Для части календарных месяцев отсутствует погодный сценарий")
    return feature_table(future).reindex(columns=state["columns"], fill_value=0)


def make_plan(state, request, procedure=CHOSEN):
    X = request_features(state, request)
    model, trend = state["models"][procedure]
    if trend is None:
        pred = model.predict(X)
    else:
        pred = np.exp(trend.predict(X[["day_n"]])) * model.predict(X.drop(columns="day_n"))
    weekly_keys = pd.MultiIndex.from_arrays([request["shop_id"], request["date"].dt.dayofweek])
    weekly = state["weekly"].reindex(weekly_keys).to_numpy()
    if not np.isfinite(weekly).all():
        raise ValueError("Нет недельного ориентира для части ключей кофейня–день недели")
    return request[KEYS].assign(
        as_of=state["as_of"].date().isoformat(), pred_k=pred, weekly_k=weekly,
    )[["as_of", *KEYS, "pred_k", "weekly_k"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of")
    parser.add_argument("--data", type=Path)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--save", type=Path)
    parser.add_argument("--load", type=Path)
    args = parser.parse_args()
    if args.load:
        if args.as_of or args.data or args.save:
            parser.error("--load используется без --as-of, --data и --save")
        state = joblib.load(args.load)
    else:
        if not (args.as_of and args.data):
            parser.error("Обучение требует --as-of и --data или используйте --load")
        state = fit_release(read_table(args.data), args.as_of)
    plan = make_plan(state, read_table(args.request))
    if args.save:
        joblib.dump(state, args.save)
    plan.to_csv(args.out, index=False)


if __name__ == "__main__":
    main()
