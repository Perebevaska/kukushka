"""Recalculate chapter 7 data boundaries, reported scores, and queue comparisons."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, precision_recall_curve, roc_auc_score
from sklearn.model_selection import GridSearchCV, KFold, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler


ROOT = Path(__file__).resolve().parents[3]
DATA_FILES = ('guests_churn.csv', 'guest_tiers.csv', 'catering_leads.csv', 'catering_labels.csv')
NUMERIC = ["guests", "budget_pp", "days_to_event", "response_hours", "repeat_client", "tasting",
           "hour", "weekday", "evening"]
CATEGORY = ["channel", "event_type", "city", "company_size", "manager"]
GRID = {"logisticregression__C": [.01, .1, 1, 10], "logisticregression__class_weight": [None, "balanced"]}


def guest_metrics(guests, tiers):
    assert set(guests["guest_id"]) == set(tiers["guest_id"])
    guests.merge(tiers, on="guest_id", validate="one_to_one")
    y = guests["churned"]
    X = pd.get_dummies(guests.drop(columns=["guest_id", "churned", "card_blocked"]), dtype=int)
    missing = X["avg_check"].isna()
    assert missing.equals(X["visits_90d"].eq(0))
    X = X.fillna({"avg_check": 0})
    a, b, c, e = train_test_split(X, y, test_size=.25, random_state=42, stratify=y)
    forest = RandomForestClassifier(n_estimators=50, random_state=0).fit(a, c)
    predicted = forest.predict(b)
    report = classification_report(e, predicted, output_dict=True)
    split = {}
    for group, mask in (("newcomers", b["tenure_months"].le(3)), ("other", b["tenure_months"].gt(3))):
        tn, fp, fn, tp = confusion_matrix(e[mask], predicted[mask], labels=[0, 1]).ravel()
        split[group] = {
            "guests": int(mask.sum()), "tn_fp_fn_tp": [int(v) for v in (tn, fp, fn, tp)],
            "precision": float(tp / (tp + fp)), "recall": float(tp / (tp + fn)),
        }
    pool, _, pool_y, _ = train_test_split(X, y, test_size=.2, random_state=42, stratify=y)
    training, validation, train_y, valid_y = train_test_split(pool, pool_y, test_size=.25, random_state=43, stratify=pool_y)
    p = RandomForestClassifier(n_estimators=100, random_state=0).fit(training, train_y).predict_proba(validation)[:, 1]
    pr, rc, th = precision_recall_curve(valid_y, p)
    feasible = rc[:-1] >= .85
    best = feasible & (pr[:-1] == pr[:-1][feasible].max())
    outcomes = [{'threshold': float(t), 'precision': float(precision), 'recall': float(recall),
                 'selected': int((p >= t).sum()), 'true_positives': int((valid_y & (p >= t)).sum())}
                for t, precision, recall in zip(th[best], pr[:-1][best], rc[:-1][best])]
    return {
        "rows": len(guests), "churns": int(y.sum()), "nulls": nulls(guests),
        "card_tiers": {str(k): int(v) for k, v in tiers["card_tier"].value_counts().items()},
        "class_report": report, "groups_on_test": split,
        "pr_validation": {"rows": len(validation), "actual_positives": int(valid_y.sum()), "thresholds": len(th),
                          "max_precision_thresholds_under_min_recall": outcomes},
    }


def nulls(frame):
    return {str(k): int(v) for k, v in frame.isna().sum().items() if v}


def time_features(frame):
    frame = frame.copy()
    stamp = pd.to_datetime(frame["created"])
    return frame.assign(hour=stamp.dt.hour, weekday=stamp.dt.dayofweek, evening=stamp.dt.hour.ge(19).astype(int))


def pipeline(numeric=NUMERIC):
    preparation = ColumnTransformer([
        ("numeric", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), numeric),
        ("categorical", make_pipeline(SimpleImputer(strategy="constant", fill_value="не указан"),
                                      OneHotEncoder(handle_unknown="ignore")), CATEGORY),
    ])
    return make_pipeline(FunctionTransformer(time_features), preparation, LogisticRegression(max_iter=2000))


def pick(frame, score, k):
    chosen = frame.sort_values([score, "lead_id"], ascending=[False, True]).head(k)
    assert chosen["lead_id"].is_unique and len(chosen) == k
    return chosen


def summary(chosen, group):
    contracts = int(chosen["converted"].sum())
    return {"size": len(chosen), "contracts": contracts, "all_contracts": int(group["converted"].sum()),
            "recall": contracts / int(group["converted"].sum()), "precision": contracts / len(chosen),
            "ids": chosen["lead_id"].tolist()}


def catch(estimator, X, y):
    evaluation = pd.DataFrame({"lead_id": X.index, "converted": y.to_numpy(),
                               "score": estimator.predict_proba(X)[:, 1]})
    return float(pick(evaluation, "score", int(.3 * len(evaluation)))["converted"].sum() / y.sum())


def describe_period(part):
    return {"rows": len(part), "contracts": int(part["converted"].sum()),
            "created": [str(part["created"].min()), str(part["created"].max())],
            "label_available_at": [str(part["label_available_at"].min()), str(part["label_available_at"].max())]}


def crm_metrics(leads, dates):
    assert leads["lead_id"].notna().all() and dates["lead_id"].notna().all()
    assert set(leads["lead_id"]) == set(dates["lead_id"])
    d = leads.merge(dates, on="lead_id", validate="one_to_one", suffixes=("", "_date"))
    assert d["created"].equals(d["created_date"])
    for column in ("created", "target_end_exclusive", "label_available_at", "evaluation_date"):
        d[column] = pd.to_datetime(d[column])
    assert (d["target_end_exclusive"] == d["created"] + pd.Timedelta(days=30)).all()
    assert d["target_end_exclusive"].equals(d["label_available_at"])
    assert d["label_available_at"].lt(d["evaluation_date"]).all()
    assert d["contract_rub"].notna().equals(d["converted"].eq(1))
    test_from = d["created"].nlargest(750).min()
    is_final = d["created"].ge(test_from)
    is_train = d["label_available_at"].lt(test_from)
    is_waiting = ~(is_final | is_train)
    assert not (is_train & is_final).any()
    assert is_final.sum() == 750
    assert (is_train == d["created"].lt(test_from - pd.Timedelta(days=30))).all()
    X = leads.drop(columns=["contract_rub", "converted"]).set_index("lead_id")
    y = leads.set_index("lead_id")["converted"]
    a, b = X.loc[d.loc[is_train, "lead_id"]], X.loc[d.loc[is_final, "lead_id"]]
    c, e = y.loc[a.index], y.loc[b.index]
    folds = KFold(n_splits=5, shuffle=True, random_state=42)
    auc_search = GridSearchCV(pipeline(), GRID, cv=folds, scoring="roc_auc").fit(a, c)
    catch_search = GridSearchCV(pipeline(), GRID, cv=folds, scoring=catch).fit(a, c)
    now = pipeline([col for col in NUMERIC if col != "response_hours"]).fit(a.drop(columns="response_hours"), c)
    eval_set = b.reset_index().assign(
        score=auc_search.predict_proba(b)[:, 1],
        score_now=now.predict_proba(b.drop(columns="response_hours"))[:, 1],
        converted=e.to_numpy(),
    )
    eval_set["rule_priority"] = eval_set["repeat_client"].eq(1) | eval_set["channel"].eq("рекомендация")
    rule = eval_set.loc[eval_set["rule_priority"]].sort_values("lead_id")
    model_equal = pick(eval_set, "score", len(rule))
    model_top = pick(eval_set, "score", int(len(eval_set) * .3))
    now_top = pick(eval_set, "score_now", len(model_top))
    cf_old = set(model_top["lead_id"])
    cf_now = set(now_top["lead_id"])
    assert len(cf_now) == len(cf_old) == 225
    transfer = eval_set.sort_values("lead_id").tail(40).copy()
    # Explicit extension of the business rule to a fixed budget on another batch.
    # Take matching leads first, then remaining IDs in increasing order.
    quotas = {}
    for share in (.3, .2):
        k = int(len(transfer) * share)
        quotas[str(share)] = {
            "model_after_answer": summary(pick(transfer, "score", k), transfer),
            "model_at_registration": summary(pick(transfer, "score_now", k), transfer),
            "director_rule_with_equal_budget": summary(pick(transfer, "rule_priority", k), transfer),
        }
    first_response = d["created"] + pd.to_timedelta(d["response_hours"], unit="h")
    as_of = test_from + pd.Timedelta(days=1)
    final_registered = is_final & d["created"].le(as_of)
    oleg = d["manager"].eq("Олег")
    fast = d["response_hours"].le(2)
    return {
        "join_rows": len(d), "lead_nulls": nulls(leads), "passport_nulls": nulls(dates),
        "duplicate_created": int(d["created"].duplicated().sum()),
        "first_test_created": str(test_from), "latest_label": str(d["label_available_at"].max()),
        "periods": {name: describe_period(d.loc[mask]) for name, mask in
                    (("training", is_train), ("waiting", is_waiting), ("testing", is_final))},
        "availability_at_example_batch_time": {"timestamp": str(as_of), "registered": int(final_registered.sum()),
                                              "answered": int((final_registered & first_response.le(as_of)).sum())},
        "configuration_search": {
            "roc_auc": {"params": auc_search.best_params_, "validation_score": float(auc_search.best_score_)},
            "catch_at_30_percent": {"params": catch_search.best_params_, "validation_score": float(catch_search.best_score_)},
            "candidate_range": float(np.ptp(auc_search.cv_results_["mean_test_score"])),
        },
        "test_roc_auc": float(roc_auc_score(e, eval_set["score"])),
        "model_top_30": summary(model_top, eval_set),
        "model_same_budget": summary(model_equal, eval_set),
        "rule": summary(rule, eval_set),
        "model_without_response_top_30": summary(now_top, eval_set),
        "model_overlap_at_30_percent": len(cf_old & cf_now),
        "solely_at_registration": sorted(cf_now - cf_old),
        "solely_after_answer": sorted(cf_old - cf_now),
        "rule_size_from_rounded_share": int(len(eval_set) * round(len(rule) / len(eval_set), 3)),
        "speed_by_manager": {"Oleg": {"median_hours": float(d.loc[oleg, "response_hours"].median()),
                                      "fast_contracts": int(d.loc[oleg & fast, "converted"].sum()),
                                      "fast_leads": int((oleg & fast).sum())},
                             "others": {"median_hours": float(d.loc[~oleg, "response_hours"].median()),
                                        "fast_contracts": int(d.loc[~oleg & fast, "converted"].sum()),
                                        "fast_leads": int((~oleg & fast).sum())}},
        "unchanged_models_on_40_test_leads_at_two_quotas": quotas,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "site/data")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    guests, tiers, leads, dates = [pd.read_csv(args.data / name) for name in DATA_FILES]
    result = {
        "files": {name: hashlib.sha256((args.data / name).read_bytes()).hexdigest() for name in DATA_FILES},
        "runtime": {"python": sys.version.split()[0], "pandas": pd.__version__, "numpy": np.__version__, "sklearn": sklearn.__version__},
        "guest_data": guest_metrics(guests, tiers),
        "catering_project": crm_metrics(leads, dates),
    }
    contents = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(contents, encoding="utf-8")
    else:
        print(contents, end="")


if __name__ == "__main__":
    main()
