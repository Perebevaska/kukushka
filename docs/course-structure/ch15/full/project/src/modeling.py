"""Model comparison, probabilities and the quarterly call decision."""
import numpy as np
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

from src.features import CATEGORICAL, FEATURES

RANDOM_STATE = 42
CALL_LIMIT = 150
HOLD = 0.5
MARGIN = 0.35
MONTHS = 12
CALL_COST = 1500
DISCOUNT = 0.2
NUMERIC = [column for column in FEATURES if column not in CATEGORICAL]


def preprocessor(columns, scale):
    categorical = [column for column in CATEGORICAL if column in columns]
    numeric = [column for column in columns if column not in categorical]
    return ColumnTransformer([
        ("category", OneHotEncoder(handle_unknown="ignore", sparse_output=False), categorical),
        ("numeric", StandardScaler() if scale else "passthrough", numeric),
    ])


def candidates():
    return {
        "dummy": make_pipeline(preprocessor(FEATURES, False), DummyClassifier(strategy="prior")),
        "logreg": make_pipeline(preprocessor(FEATURES, True), LogisticRegression(max_iter=2000)),
        "boosting": make_pipeline(preprocessor(FEATURES, False), HistGradientBoostingClassifier(
            max_depth=3, learning_rate=0.05, max_iter=200, random_state=RANDOM_STATE)),
        "knn": make_pipeline(preprocessor(FEATURES, True), KNeighborsClassifier(n_neighbors=25)),
    }


def compare(early, folds):
    sample = early.merge(folds, on="client_id", how="left", validate="many_to_one")
    if sample["fold"].isna().any():
        raise ValueError("Отсутствуют фолды для некоторых офисов")
    metrics = []
    oof = sample[["client_id", "cutoff", "churn"]].copy()
    for name, estimator in candidates().items():
        probability = np.empty(len(sample))
        for fold in sorted(sample["fold"].unique()):
            validation = sample["fold"].eq(fold)
            train, test = sample.loc[~validation], sample.loc[validation]
            model = clone(estimator).fit(train[FEATURES], train["churn"])
            p = model.predict_proba(test[FEATURES])[:, 1]
            probability[validation.to_numpy()] = p
            metrics.append({"model": name, "fold": fold, "roc_auc": roc_auc_score(test["churn"], p),
                            "pr_auc": average_precision_score(test["churn"], p)})
        oof[name] = probability
    scores = pd.DataFrame(metrics)
    best = scores.groupby("model")["roc_auc"].mean().idxmax()
    oof = oof.rename(columns={best: "p"})[["client_id", "cutoff", "p", "churn"]]
    return scores, best, oof


def compare_single_features(early, folds):
    sample = early.merge(folds, on="client_id", validate="many_to_one")
    rows = []
    for column in FEATURES:
        per_fold = []
        for fold in sorted(sample["fold"].unique()):
            validation = sample["fold"].eq(fold)
            train, test = sample.loc[~validation], sample.loc[validation]
            model = make_pipeline(preprocessor([column], True), LogisticRegression(max_iter=2000))
            model.fit(train[[column]], train["churn"])
            p = model.predict_proba(test[[column]])[:, 1]
            per_fold.append(roc_auc_score(test["churn"], p))
        rows.append({"feature": column, "roc_auc": np.mean(per_fold), "fold_std": np.std(per_fold)})
    return pd.DataFrame(rows).sort_values(["roc_auc", "feature"], ascending=[False, True])


def calibration(rows):
    groups = pd.qcut(rows["p"], 5, duplicates="drop")
    return rows.groupby(groups, observed=True).agg(offices=("p", "size"), risk=("p", "mean"),
                                                     churn=("churn", "mean"))


def money(risk, revenue, hold=HOLD, margin=MARGIN, months=MONTHS, call_cost=CALL_COST, discount=DISCOUNT):
    monthly = (revenue / 3).clip(lower=0)
    return risk * hold * margin * months * monthly - call_cost - discount * monthly


def ranked_offices(rows, **economics):
    return rows.assign(expected_profit=money(rows["p"], rows["revenue_90"], **economics)).sort_values(
        ["expected_profit", "client_id"], ascending=[False, True], kind="stable"
    )


def call_queue(rows, limit=CALL_LIMIT, **economics):
    if not 0 <= limit <= 150:
        raise ValueError("Лимит должен лежать от 0 до 150")
    ranked = ranked_offices(rows, **economics)
    return ranked.loc[ranked["expected_profit"].gt(0)].head(limit).reset_index(drop=True)
