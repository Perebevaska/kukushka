"""Обучает модели и сохраняет прогнозы и очереди по пакету без меток."""

import argparse
from pathlib import Path
import shutil

import joblib
import numpy as np
import pandas as pd
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier

PIXELS = [f"p{i}" for i in range(64)]
BUDGET = 37
COLUMNS = ["position", "image_id", "prediction", "confidence"]


def read_tables(data_dir):
    train = pd.read_csv(data_dir / "train.csv", dtype={"image_id": str})
    batch = pd.read_csv(data_dir / "batch.csv", dtype={"image_id": str})
    if len(train) != 1347 or len(batch) != 450:
        raise ValueError("Ожидалось 1 347 обучающих и 450 итоговых строк")
    if set(batch["position"]) != set(range(450)):
        raise ValueError("Ожидались уникальные позиции от 0 до 449")
    for frame in (train, batch):
        if frame["image_id"].isna().any() or frame["image_id"].duplicated().any():
            raise ValueError("Строковый image_id должен быть заполнен и уникален")
    if not set(train["image_id"]).isdisjoint(batch["image_id"]):
        raise ValueError("Обучающая и итоговая выборки пересекаются")
    if "label" in batch:
        raise ValueError("Итоговый пакет должен быть без меток")
    return train, batch.sort_values("position", ignore_index=True)


def predict(model, batch):
    probabilities = model.predict_proba(batch[PIXELS].to_numpy(dtype=float) / 16)
    if probabilities.shape != (len(batch), 10) or not np.isfinite(probabilities).all():
        raise ValueError("Ожидалось 10 конечных вероятностей на строку")
    if (probabilities < 0).any() or not np.allclose(probabilities.sum(axis=1), 1):
        raise ValueError("Вероятности должны быть неотрицательны и давать сумму 1")
    predictions = batch[["position", "image_id"]].assign(
        prediction=model.classes_[probabilities.argmax(axis=1)],
        confidence=probabilities.max(axis=1),
    )
    queue = predictions.sort_values(["confidence", "position"]).head(BUDGET)
    if len(queue) != BUDGET or queue["position"].nunique() != BUDGET:
        raise ValueError("Очередь должна содержать 37 разных позиций")
    return predictions[COLUMNS], queue[COLUMNS]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_dir", type=Path)
    parser.add_argument("student_dir", type=Path)
    args = parser.parse_args()
    train, batch = read_tables(args.data_dir)
    project = args.student_dir / "project"
    project.mkdir(parents=True, exist_ok=True)
    predictors = {
        "knn": KNeighborsClassifier(n_neighbors=3),
        "mlp": MLPClassifier(
            hidden_layer_sizes=(64,), alpha=1e-3, max_iter=500, random_state=0
        ),
    }
    X = train[PIXELS].to_numpy(dtype=float) / 16
    queues = []
    for name, model in predictors.items():
        model.fit(X, train["label"])
        predictions, queue = predict(model, batch)
        predictions.to_csv(args.student_dir / f"{name}.csv", index=False)
        queues.append(f"- {name.upper()} — " + ", ".join(map(str, queue["position"])))
        if name == "mlp":
            predictions.to_csv(project / "predictions.csv", index=False)
            queue.to_csv(project / "queue.csv", index=False)
            joblib.dump(model, project / "model.joblib")
    shutil.copyfile(args.data_dir / "batch.csv", project / "batch.csv")
    note = [
        "# Очереди до открытия фактов",
        "",
        "У каждой модели порядок по confidence и затем по целой position по возрастанию.",
        "При расчёте очереди применил ключ position из задания batch. В первом правиле",
        "я предлагал строковый ID. Здесь image_id остаётся постоянным ключом для сверки",
        "строк. В очереди 37 позиций, confidence сохранена без округления.",
        "",
        *queues,
        "",
    ]
    (args.student_dir / "queues.md").write_text("\n".join(note), encoding="utf-8")


if __name__ == "__main__":
    main()
