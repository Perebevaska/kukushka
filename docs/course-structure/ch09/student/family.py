"""Эксперимент с прогнозом годовых трат по синтетическим анкетам."""

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split


FEATURES = ["gender", "age", "income_k", "family_size"]


def split_positions(data):
    """Разбивает позиции в исходном порядке, независимо от индекса DataFrame."""
    ids = data["member_id"]
    if ids.isna().any() or not ids.is_unique:
        raise ValueError("member_id должен быть заполнен и уникален")
    return train_test_split(np.arange(len(data)), test_size=0.25, random_state=42)


def compare(data, P, member):
    """Возвращает сверку по тестовым ID и два прогноза новой анкеты в тыс. ₽."""
    P = np.asarray(P, dtype=float)
    if P.shape != (len(FEATURES), len(FEATURES)):
        raise ValueError("Ожидается матрица P формы 4 × 4")
    train, test = split_positions(data)
    X = data[FEATURES].to_numpy(dtype=float)
    y = data["spend_k"].to_numpy(dtype=float)
    new = np.array([[member[name] for name in FEATURES]], dtype=float)

    model_open = LinearRegression().fit(X[train], y[train])
    model_mix = LinearRegression().fit(X[train] @ P, y[train])
    pred_open = pd.Series(
        model_open.predict(X[test]), index=data["member_id"].iloc[test], name="pred_open"
    )
    pred_mix = pd.Series(
        model_mix.predict(X[test] @ P), index=data["member_id"].iloc[test], name="pred_mix"
    )
    table = pd.concat([pred_open, pred_mix], axis=1).reset_index()
    table["abs_diff"] = (table["pred_open"] - table["pred_mix"]).abs()
    return (
        table,
        float(model_open.predict(new)[0]),
        float(model_mix.predict(new @ P)[0]),
    )
