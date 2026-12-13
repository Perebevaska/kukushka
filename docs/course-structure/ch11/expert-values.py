"""Данные, проверка градиентов на другом входе и перенос очереди на составные номера."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import platform
import random
import sys
import tempfile
import warnings

import matplotlib
import numpy as np
import pandas as pd
import scipy
import sklearn
from sklearn.datasets import load_digits
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "site/data"
sys.path.insert(0, str(ROOT / "tools"))
import gen_data


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def describe_csv(frame, key):
    return {
        "rows": len(frame),
        "null_counts": {k: int(v) for k, v in frame.isna().sum().items() if v},
        "duplicate_rows": int(frame.duplicated().sum()),
        "duplicate_keys": int(frame[key].duplicated().sum()),
    }


def source_values():
    guests = pd.read_csv(DATA / "guests_churn.csv")
    delivery = pd.read_csv(DATA / "deliveries.csv", parse_dates=["created"])
    x = pd.get_dummies(guests.drop(columns=["guest_id", "churned", "card_blocked"]), dtype=int)
    _, initial_validation = train_test_split(guests.guest_id, test_size=0.25, random_state=42, stratify=guests.churned)
    _, arch_test = train_test_split(guests.guest_id, test_size=0.25, random_state=42, stratify=guests.churned)
    original_out = gen_data.OUT
    with tempfile.TemporaryDirectory(prefix="ch11-data-") as directory:
        try:
            gen_data.OUT = Path(directory)
            gen_data.gen_chapter4(random.Random(4004))
            gen_data.gen_chapter6(random.Random(6006))
        finally:
            gen_data.OUT = original_out
        regenerated = {file: sha(Path(directory) / file) == sha(DATA / file) for file in ("guests_churn.csv", "deliveries.csv")}
    return {
        "guests": {
            **describe_csv(guests, "guest_id"),
            "label_counts": {int(k): int(v) for k, v in guests.churned.value_counts().items()},
            "features": list(x.columns),
            "missed_avg_check_equals_no_visits": bool(guests.avg_check.isna().equals(guests.visits_90d.eq(0))),
            "same_first_validation_and_arch_final": bool(initial_validation.equals(arch_test)),
            "size_of_intersection": len(set(initial_validation) & set(arch_test)),
        },
        "deliveries": {
            **describe_csv(delivery, "delivery_id"),
            "created": [str(delivery.created.min()), str(delivery.created.max())],
            "nonpositive_actual_min": int(delivery.actual_min.le(0).sum()),
            "actual_min_at_least_300": int(delivery.actual_min.ge(300).sum()),
            "actual_min_between_1_and_299": int(delivery.actual_min.between(1, 299).sum()),
        },
        "csv_regenerated_byte_for_byte": regenerated,
        "csv_sha256": {file: sha(DATA / file) for file in regenerated},
    }


def calculation_probe():
    X = np.array([[2.0, 1.0]])
    W1, W2 = np.eye(2), np.array([[0.5], [1.0]])

    def loss(a, b):
        return float(np.sum((X @ a @ b - 1) ** 2) / 2)

    H = X @ W1
    prediction = H @ W2
    error = prediction - 1
    g1 = X.T @ (error @ W2.T)
    g2 = H.T @ error
    W1_new, W2_new = W1 - 0.1 * g1, W2 - 0.1 * g2
    checked = []
    eps = 1e-5
    for target, grad in enumerate((g1, g2)):
        current = [W1, W2]
        plus, minus = [v.copy() for v in current], [v.copy() for v in current]
        for index in np.ndindex(grad.shape):
            plus[target][index] += eps
            minus[target][index] -= eps
            numeric = (loss(*plus) - loss(*minus)) / (2 * eps)
            checked.append(abs(numeric - grad[index]))
            plus[target][index] = minus[target][index] = current[target][index]
    return {
        "pred": prediction.item(), "grad_W1": g1.tolist(), "grad_W2": g2.tolist(),
        "max_finite_difference_error": max(checked),
        "updated_W1": W1_new.tolist(), "updated_W2": W2_new.tolist(),
        "prediction_after_both_updates": (X @ W1_new @ W2_new).item(),
        "prediction_if_only_W1_updated": (X @ W1_new @ W2).item(),
        "prediction_if_only_W2_updated": (X @ W1 @ W2_new).item(),
        "five_row_shapes": [list(np.repeat(X, 5, axis=0).shape), list((np.repeat(X, 5, axis=0) @ W1_new).shape),
                            list((np.repeat(X, 5, axis=0) @ W1_new @ W2_new).shape)],
    }


def digits_probe():
    digits = load_digits()
    ids = np.arange(len(digits.target))
    fit, final = train_test_split(ids, test_size=0.25, random_state=42, stratify=digits.target)
    inputs, labels = digits.data / 16, digits.target
    common = {"hidden_layer_sizes": (64,), "alpha": 1e-3, "max_iter": 500, "random_state": 0}
    model = MLPClassifier(**common).fit(inputs[fit], labels[fit])
    probabilities = model.predict_proba(inputs[final])
    pred = probabilities.argmax(1)
    mistakes = pred != labels[final]
    confidence = probabilities.max(1)
    offdiag = confusion_matrix(labels[final], pred)
    np.fill_diagonal(offdiag, 0)
    k_prob = KNeighborsClassifier(n_neighbors=3).fit(inputs[fit], labels[fit]).predict_proba(inputs[final])

    def ordered(scores, limit):
        return np.lexsort((np.arange(len(scores)), scores))[:limit]

    def count_outside(scores, error, limit):
        queue = ordered(scores, limit)
        return int(error.sum() - error[queue].sum())

    return {
        "origin": next(line.strip() for line in digits.DESCR.splitlines() if "UCI" in line),
        "rows": len(labels), "pixel_min": int(digits.data.min()), "pixel_max": int(digits.data.max()),
        "class_counts": np.bincount(labels).tolist(), "pixel_missing": int(np.isnan(digits.data).sum()),
        "duplicate_images": int(len(labels) - len(np.unique(digits.data, axis=0))),
        "partitions": [len(fit), len(final)], "split_overlap": len(set(fit) & set(final)),
        "top_pair_truth_prediction": [int(v) for v in np.unravel_index(offdiag.argmax(), offdiag.shape)],
        "top_pair_count": int(offdiag.max()),
        "mlp": {
            "accuracy": float((~mistakes).mean()), "errors": int(mistakes.sum()),
            "threshold_0_9": {"queue": int((confidence < 0.9).sum()), "caught": int((mistakes & (confidence < 0.9)).sum())},
            "missed_by_budget": {limit: count_outside(confidence, mistakes, limit) for limit in [0, 7, 37, 61]},
        },
        "knn": {
            "accuracy": float((k_prob.argmax(1) == labels[final]).mean()),
            "missed_by_budget": {limit: count_outside(k_prob.max(1), k_prob.argmax(1) != labels[final], limit) for limit in [0, 7, 37, 61]},
        },
    }


def document_probe():
    # Сначала фиксируем ранжирование по прогнозам и позициям, затем берём эталон.
    ids = ["010", "10", "010", "003", "10", "003", "105", "105"]
    positions = [0, 0, 1, 0, 1, 1, 0, 1]
    model = list("81500918")
    confidence = [0.21, 0.22, 0.25, 0.30, 0.45, 0.50, 0.50, 0.98]
    everyone = list(dict.fromkeys(ids))
    order = sorted(range(len(confidence)), key=lambda index: (confidence[index], index))
    queues = {limit: order[:limit] for limit in [0, 2, 3, 6, 8]}
    truth = list("01300718")

    def as_documents(values):
        rows = sorted(zip(ids, positions, values), key=lambda row: row[1])
        return {key: "".join(value for row_key, _, value in rows if row_key == key) for key in everyone}

    target_docs = as_documents(truth)
    report = {}
    for limit, queue in queues.items():
        fixed_digits = [truth[i] if i in queue else value for i, value in enumerate(model)]
        docs = as_documents(fixed_digits)
        report[limit] = {
            "digit_positions": queue,
            "unique_document_ids": list(dict.fromkeys(ids[i] for i in queue)),
            "incorrect_digits": sum(left != right for left, right in zip(fixed_digits, truth)),
            "incorrect_documents": sum(docs[key] != target_docs[key] for key in docs),
        }
    return {"digit_total": len(ids), "document_total": len(everyone), "target_documents": target_docs, "budgets": report}


if __name__ == "__main__":
    warnings.filterwarnings("ignore", category=sklearn.exceptions.ConvergenceWarning)
    import contextlib
    with contextlib.redirect_stdout(sys.stderr):
        source = source_values()
    print(json.dumps({
        "version": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
                    "scipy": scipy.__version__, "sklearn": sklearn.__version__, "matplotlib": matplotlib.__version__},
        "source": source, "one_step": calculation_probe(), "digits": digits_probe(), "documents": document_probe(),
    }, ensure_ascii=False, indent=2))
