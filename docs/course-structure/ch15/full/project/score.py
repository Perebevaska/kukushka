"""Reproduce an office call queue from an SQLite snapshot and a released model."""
import argparse
from datetime import date
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
from tempfile import NamedTemporaryFile

import joblib
import numpy as np
import pandas as pd

from src.evaluation import release_view
from src.features import build_features, load_tables
from src.modeling import call_queue

MODEL_FOLDER = Path(__file__).resolve().parent / "models/office_churn/1.0"


def fingerprint(path, algorithm="md5"):
    with Path(path).open("rb") as source:
        return hashlib.file_digest(source, algorithm).hexdigest()


def load_release(folder=MODEL_FOLDER):
    card = json.loads((folder / "passport.json").read_text(encoding="utf-8"))
    installed = {"python": platform.python_version(), **{name: version(name) for name in card["packages"]}}
    saved = {"python": card["python"], **card["packages"]}
    differences = [f"{name}: {installed[name]} / {saved[name]}" for name in saved if installed[name] != saved[name]]
    if differences:
        raise ValueError(f"Версии окружения расходятся с паспортом: {', '.join(differences)}")
    model = joblib.load(folder / "model.joblib")
    if list(model.feature_names_in_) != card["features"]:
        raise ValueError("Порядок признаков модели расходится с паспортом")
    return card, model


def probabilities(model, card, frame):
    inputs = frame.loc[:, card["features"]]
    for column, expected in card["feature_types"].items():
        if expected == "number" and not pd.api.types.is_numeric_dtype(inputs[column]):
            raise ValueError(f"{column}: ожидается числовой столбец")
        if expected == "category" and not pd.api.types.is_string_dtype(inputs[column]):
            raise ValueError(f"{column}: ожидается строковый столбец")
    if inputs.empty:
        return np.empty(0)
    return model.predict_proba(inputs)[:, list(model.classes_).index(1)]


def verify_golden(card, model, path):
    control = pd.read_csv(path, dtype={"client_id": str}).set_index("client_id").sort_index()
    if len(control) != 20 or not control.index.is_unique or control.index.hasnans:
        raise ValueError("В контроле нужно ровно 20 уникальных офисов")
    p = probabilities(model, card, control)
    errors = pd.Series(np.abs(p - control["expected"].to_numpy()), index=control.index)
    if not np.isfinite(errors).all() or errors.max() > 1e-9:
        raise ValueError(f"Контрольный прогноз расходится: {errors.idxmax()} / {errors.max():.3g}")
    return errors


def write_csv(rows, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=output.parent, suffix=".csv", delete=False) as target:
        temp = Path(target.name)
    try:
        rows.to_csv(temp, index=False, float_format="%.3f")
        temp.replace(output)
    finally:
        temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cutoff", type=date.fromisoformat)
    parser.add_argument("--db", type=Path, default=Path("data/office.db"))
    parser.add_argument("--call-limit", type=int)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--verify-golden", action="store_true")
    parser.add_argument("--golden", type=Path, default=MODEL_FOLDER / "golden.csv")
    parser.add_argument("--allow-different-db", action="store_true")
    args = parser.parse_args()
    if args.cutoff is None and not args.verify_golden:
        parser.error("Укажите --cutoff или --verify-golden")
    try:
        card, model = load_release()
        if args.verify_golden:
            errors = verify_golden(card, model, args.golden)
            print(f"Контрольные ID: {len(errors)}. Макс. отклонение: {errors.max():.3g}")
        if args.cutoff is None:
            return
        if not args.allow_different_db and fingerprint(args.db, "sha256") != card["data_sha256"]:
            raise ValueError("SHA-256 базы расходится с зафиксированной выгрузкой")
        features = build_features(load_tables(args.db), args.cutoff).reset_index()
        p = probabilities(model, card, features)
        limit = card["call_limit"] if args.call_limit is None else args.call_limit
        selected = call_queue(features.assign(p=p), limit=limit, **card["economics"])
        suffix = "" if args.call_limit is None else f"_k{limit}"
        output = args.output or Path(f"reports/call_list_{args.cutoff}{suffix}.csv")
        write_csv(release_view(selected), output)
        print(f"Контакты: {len(selected)}. Ожидаемая чистая сумма: {round(float(selected['expected_profit'].sum()))} ₽")
    except (OSError, ValueError, KeyError, pd.errors.DatabaseError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
