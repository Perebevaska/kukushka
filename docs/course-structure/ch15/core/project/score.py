"""Пакетный выпуск очереди из SQLite и сохранённой модели."""
import argparse
from datetime import date
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from src.features import build_features, load_tables
from src.policy import choose_queue, format_release, score_calls

ARTIFACT = Path(__file__).resolve().parent / "models" / "office_churn" / "1.0"


def load_artifact(folder=ARTIFACT):
    with (folder / "passport.json").open(encoding="utf-8") as file:
        passport = json.load(file)
    model = joblib.load(folder / "model.joblib")
    if list(model.feature_names_in_) != passport["features"]:
        raise ValueError("Порядок признаков модели отличается от паспорта")
    if type(model.steps[-1][1]).__name__ != passport["estimator_class"]:
        raise ValueError("Класс модели отличается от паспорта")
    return model, passport


def verify_golden(model, passport, golden_path):
    golden = pd.read_csv(golden_path, float_precision="round_trip").set_index("client_id")
    if len(golden) != 20 or not golden.index.is_unique:
        raise ValueError("Контрольный набор должен содержать 20 офисов")
    features = golden[passport["features"]]
    position = list(model.classes_).index(1)
    actual = pd.Series(model.predict_proba(features)[:, position], index=features.index)
    differences = (actual - golden["expected"]).abs()
    if not np.isfinite(differences).all() or differences.max() >= 1e-9:
        raise ValueError(f"Контрольный прогноз отличается у {differences.idxmax()}: {differences.max()}")
    return float(differences.max())


def score_snapshot(tables, cutoff, model, passport, call_limit):
    offices = build_features(tables, cutoff).reset_index()
    position = list(model.classes_).index(1)
    offices["p"] = (
        model.predict_proba(offices[passport["features"]])[:, position] if len(offices) else
        pd.Series(dtype=float)
    )
    return choose_queue(score_calls(offices, **passport["economics"]), call_limit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cutoff", required=True, type=date.fromisoformat)
    parser.add_argument("--db", default="data/office.db", type=Path)
    parser.add_argument("--call-limit", type=int)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    model, passport = load_artifact()
    limit = passport["call_limit"] if args.call_limit is None else args.call_limit
    if not 0 <= limit <= 150:
        parser.error("Лимит должен быть от 0 до 150")
    verify_golden(model, passport, ARTIFACT / "golden.csv")
    queue = score_snapshot(load_tables(args.db), args.cutoff, model, passport, limit)
    suffix = "" if args.call_limit is None else f"_k{limit}"
    output = args.output or Path(f"reports/call_list_{args.cutoff}{suffix}.csv")
    output.parent.mkdir(parents=True, exist_ok=True)
    format_release(queue).to_csv(output, index=False)
    print(f"{len(queue)} {round(float(queue['benefit'].sum()))}")


if __name__ == "__main__":
    main()
