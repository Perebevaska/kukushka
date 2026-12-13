"""Строит прогноз цифр и упорядоченную очередь для оператора."""

import argparse
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

PIXEL_COLUMNS = [f"p{i}" for i in range(64)]
OUTPUT_COLUMNS = ["position", "image_id", "prediction", "confidence"]


def read_batch(path):
    bytes_as_text = pd.read_csv(path, dtype={"image_id": str, "position": str})
    position = bytes_as_text["position"]
    if not position.str.fullmatch(r"[0-9]+", na=False).all():
        raise ValueError("position должна быть неотрицательным целым числом")
    batch = bytes_as_text.assign(position=position.astype("int64"))
    for name in ("position", "image_id"):
        if batch[name].isna().any() or batch[name].duplicated().any():
            raise ValueError(f"{name} должна быть заполнена и уникальна")
    return batch.sort_values("position", ignore_index=True)


def predict_batch(model, batch):
    pixels = batch[PIXEL_COLUMNS].to_numpy(dtype=float)
    if not np.isfinite(pixels).all() or ((pixels < 0) | (pixels > 16)).any():
        raise ValueError("Пиксели должны быть конечными числами от 0 до 16")
    if len(batch) == 0:
        return pd.DataFrame(columns=OUTPUT_COLUMNS)
    probabilities = model.predict_proba(pixels / 16)
    return batch[["position", "image_id"]].assign(
        prediction=model.classes_[probabilities.argmax(axis=1)],
        confidence=probabilities.max(axis=1),
    )


def build_queue(predictions, limit):
    return predictions.sort_values(["confidence", "position"]).head(limit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--limit", type=int, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--queue", type=Path, required=True)
    args = parser.parse_args()
    if args.limit < 0:
        parser.error("--limit должен быть неотрицательным")
    model = joblib.load(args.model)
    predictions = predict_batch(model, read_batch(args.input))
    queue = build_queue(predictions, args.limit)
    predictions.to_csv(args.predictions, index=False)
    queue.to_csv(args.queue, index=False)


if __name__ == "__main__":
    main()
