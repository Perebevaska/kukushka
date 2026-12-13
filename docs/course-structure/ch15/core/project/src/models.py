"""Спецификации моделей и проверка на сохранённых фолдах."""
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.features import MODEL_FEATURES

RANDOM_STATE = 42
CATEGORICAL = ["plan", "city", "industry"]
NUMERIC = [column for column in MODEL_FEATURES if column not in CATEGORICAL]


def prepare(scaled):
    numbers = StandardScaler() if scaled else "passthrough"
    return ColumnTransformer([
        ("num", numbers, NUMERIC),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL),
    ])


def model_candidates():
    return {
        "dummy": DummyClassifier(strategy="prior"),
        "logreg": make_pipeline(prepare(True), LogisticRegression(max_iter=2000)),
        "boosting": make_pipeline(prepare(False), HistGradientBoostingClassifier(
            max_depth=3, learning_rate=0.05, max_iter=200, random_state=RANDOM_STATE,
        )),
        "knn": make_pipeline(prepare(True), KNeighborsClassifier(n_neighbors=25)),
    }


def compare_models(panel, folds):
    sample = panel.merge(folds, on="client_id", validate="many_to_one", sort=False)
    assert len(sample) == len(panel) and sorted(sample["fold"].unique()) == list(range(1, 6))
    features, target = sample[MODEL_FEATURES], sample["churn"]
    scores = []
    predictions = pd.DataFrame(index=sample.index)
    for name, template in model_candidates().items():
        predictions[name] = float("nan")
        for fold in sorted(sample["fold"].unique()):
            test = sample["fold"].eq(fold)
            model = clone(template).fit(features.loc[~test], target.loc[~test])
            probability = model.predict_proba(features.loc[test])[:, 1]
            predictions.loc[test, name] = probability
            scores.append({
                "model": name, "fold": fold,
                "roc_auc": roc_auc_score(target.loc[test], probability),
                "pr_auc": average_precision_score(target.loc[test], probability),
            })
    metrics = pd.DataFrame(scores)
    best = metrics.groupby("model")["roc_auc"].mean().idxmax()
    oof = sample[["client_id", "cutoff", "churn"]].assign(p=predictions[best])
    return best, metrics, oof[["client_id", "cutoff", "p", "churn"]]


def single_feature_scores(panel, folds):
    sample = panel.merge(folds, on="client_id", validate="many_to_one", sort=False)
    scores = []
    for column in MODEL_FEATURES:
        preparation = OneHotEncoder(handle_unknown="ignore") if column in CATEGORICAL else StandardScaler()
        aucs = []
        for fold in sorted(sample["fold"].unique()):
            test = sample["fold"].eq(fold)
            model = make_pipeline(clone(preparation), LogisticRegression(max_iter=2000))
            model.fit(sample.loc[~test, [column]], sample.loc[~test, "churn"])
            p = model.predict_proba(sample.loc[test, [column]])[:, 1]
            aucs.append(roc_auc_score(sample.loc[test, "churn"], p))
        scores.append((column, sum(aucs) / len(aucs)))
    return pd.Series(dict(scores), name="mean_roc_auc").sort_values(ascending=False)


def calibration(oof):
    groups = pd.qcut(oof["p"], 5, duplicates="drop")
    return oof.groupby(groups, observed=True).agg(
        offices=("churn", "size"), risk=("p", "mean"), churn=("churn", "mean"),
    )
