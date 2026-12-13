"""Recompute the chapter 6 cohorts, model comparisons, and data assumptions."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import GroupKFold, KFold, cross_val_score, train_test_split
from sklearn.tree import DecisionTreeClassifier


ROOT = Path(__file__).resolve().parents[3]
NAMES = ("deliveries", "guest_orders", "guests_churn", "guests_churn_dates", "guests_current")


def profile(data, key, date=None):
    info = {
        "rows": len(data), "distinct_keys": data[key].nunique(),
        "duplicate_keys": int(data[key].duplicated().sum()),
        "duplicate_rows": int(data.duplicated().sum()),
        "missing": {k: int(v) for k, v in data.isna().sum().items() if v},
    }
    if date:
        info["period"] = [str(data[date].min()), str(data[date].max())]
    return info


def delivery_metrics(d):
    ok = d[d["actual_min"].between(1, 299)].copy()
    ok["hour"] = pd.to_datetime(ok["created"]).dt.hour
    columns = ["distance_km", "items", "promised_min", "hour"]
    y = ok["actual_min"] > ok["promised_min"]
    dev, test, y_dev, y_test = train_test_split(ok[columns], y, test_size=.25, random_state=42)
    a, b, ya, yb = train_test_split(dev, y_dev, test_size=.25, random_state=43)
    split_sizes = [len(a), len(b), len(test)]

    depth = {
        k: DecisionTreeClassifier(max_depth=k, random_state=0).fit(a, ya).score(b, yb)
        for k in range(1, 13)
    }
    x = pd.get_dummies(ok[columns + ["courier", "weather", "shop_id"]], dtype=int)
    a, b, ya, yb = train_test_split(x, y, test_size=.25, random_state=42)
    p = LogisticRegression(max_iter=2000).fit(a, ya).predict_proba(b)[:, 1]
    cal = pd.DataFrame({"p": p, "late": yb})
    bins = [0, .25, .5, .75, 1]
    groups = cal.groupby(pd.cut(cal.p, bins, include_lowest=True), observed=True)
    yy = ok["actual_min"]
    train_x, test_x, train_y, test_y = train_test_split(x, yy, test_size=.25, random_state=42)
    linear = LinearRegression().fit(train_x, train_y)
    forest = RandomForestRegressor(n_estimators=50, random_state=0).fit(train_x, train_y)
    residual = test_y - forest.predict(test_x)
    return {
        "valid_rows": len(ok), "late_count": int(y.sum()), "late_share": float(y.mean()),
        "rule_courier_accuracy": float((ok["courier"].eq("пеший") == y).mean()),
        "train_validation_test_sizes": split_sizes,
        "validation_accuracy_by_depth": depth, "best_depth": max(depth, key=depth.get),
        "logistic_calibration": groups.agg(pred=("p", "mean"), fact=("late", "mean"), n=("p", "size"))
        .reset_index(drop=True).to_dict(orient="records"),
        "literal_boundary_bins": [str(v) for v in pd.cut(pd.Series(bins), bins, include_lowest=True)],
        "median_mae_min": mean_absolute_error(test_y, np.repeat(train_y.median(), len(test_y))),
        "linear_mae_min": mean_absolute_error(test_y, linear.predict(test_x)),
        "fraction_abs_residual_gt_10min": float(residual.abs().gt(10).mean()),
        "mean_residual_by_courier_min": residual.groupby(ok["courier"]).mean().to_dict(),
    }


def order_metrics(orders):
    x = orders[["weekday", "hour", "items", "amount", "distance_km"]]
    y = orders["dessert"]
    guest = orders["guest_id"]
    ordinary = list(KFold(5, shuffle=True, random_state=42).split(x))
    grouped = list(GroupKFold(5).split(x, y, guest))
    def overlaps(folds):
        return [len(set(guest.iloc[a]) & set(guest.iloc[b])) for a, b in folds]
    forest = RandomForestClassifier(n_estimators=50, random_state=0)
    logistic = LogisticRegression(max_iter=2000)
    return {
        "guest_count": guest.nunique(), "orders_per_guest_min_max": [int(v) for v in (guest.value_counts().min(), guest.value_counts().max())],
        "ordinary_shared_guest_counts": overlaps(ordinary),
        "grouped_shared_guest_counts": overlaps(grouped),
        "ordinary_accuracy": {name: float(cross_val_score(model, x, y, cv=ordinary).mean()) for name, model in (("forest", forest), ("logistic", logistic))},
        "grouped_accuracy": {name: float(cross_val_score(model, x, y, cv=grouped).mean()) for name, model in (("forest", forest), ("logistic", logistic))},
        "dessert_share": float(y.mean()),
    }


def queue(ids, score, budget):
    return pd.DataFrame({"guest_id": ids, "score": score}).sort_values(
        ["score", "guest_id"], ascending=[False, True]).head(budget).index


def churn_metrics(g, dates, current):
    label = g["churned"]
    safe = g.drop(columns=["guest_id", "churned", "card_blocked"]).fillna({"avg_check": 0})
    train, test = train_test_split(g.index, test_size=.25, random_state=42, stratify=label)
    x_train = pd.get_dummies(safe.loc[train], dtype=int)
    x_test = pd.get_dummies(safe.loc[test], dtype=int).reindex(columns=x_train.columns, fill_value=0)
    y_train, y_test = label.loc[train], label.loc[test]
    folds = list(KFold(5, shuffle=True, random_state=42).split(x_train))
    depths = {
        d: float(cross_val_score(DecisionTreeClassifier(max_depth=d, random_state=0), x_train, y_train, cv=folds).mean())
        for d in range(1, 11)
    }
    models = {
        "tree": DecisionTreeClassifier(max_depth=max(depths, key=depths.get), random_state=0),
        "forest": RandomForestClassifier(n_estimators=100, min_samples_leaf=3, random_state=0),
        "logistic": LogisticRegression(max_iter=2000),
    }
    cv = {name: [] for name in (*models, "recency_rule")}
    for a, b in folds:
        fit, valid = x_train.iloc[a], x_train.iloc[b]
        yf, yv = y_train.iloc[a], y_train.iloc[b]
        ids = g.loc[valid.index, "guest_id"]
        budget = len(valid) // 10
        for name, model in models.items():
            model.fit(fit, yf)
            probs = model.predict_proba(valid)[:, 1]
            chosen = queue(ids, probs, budget)
            cv[name].append({"accuracy": model.score(valid, yv), "found": int(yv.loc[chosen].sum()), "budget": budget})
        rule = valid["days_since_last"]
        chosen = queue(ids, rule, budget)
        cv["recency_rule"].append({"accuracy": float((rule.gt(45) == yv).mean()), "found": int(yv.loc[chosen].sum()), "budget": budget})

    model = models["forest"].fit(x_train, y_train)
    ids = g.loc[test, "guest_id"]
    days = x_test["days_since_last"]
    budget = len(x_test) // 10
    by_model = queue(ids, model.predict_proba(x_test)[:, 1], budget)
    by_days = queue(ids, days, budget)
    fresh = current.set_index("guest_id").drop(columns="snapshot_date").fillna({"avg_check": 0})
    fresh_x = pd.get_dummies(fresh, dtype=int).reindex(columns=x_train.columns, fill_value=0)
    fresh_ids = fresh.index.to_series().rename_axis(None)
    current_ids = queue(fresh_ids, model.predict_proba(fresh_x)[:, 1], len(fresh) // 10)
    dates_only = dates.drop(columns="guest_id").drop_duplicates()
    return {
        "historical_fresh_shared_ids": len(set(g.guest_id) & set(current.guest_id)),
        "date_and_historical_same_keys": set(g.guest_id) == set(dates.guest_id),
        "snapshot_contract": dates_only.to_dict(orient="records"),
        "safe_fields_match_fresh": set(safe) == set(fresh),
        "train_test_shared_ids": len(set(g.loc[train, "guest_id"]) & set(ids)),
        "train_test_sizes": [len(train), len(test)],
        "historical_churn_share": float(label.mean()),
        "zero_visits_missing_average_check_equivalence": bool(g.avg_check.isna().eq(g.visits_90d.eq(0)).all()),
        "churn_by_blocked": g.groupby("card_blocked")["churned"].mean().to_dict(),
        "depth_by_mean_cv_accuracy": depths,
        "cv_by_fold": cv,
        "cv_total_found": {name: sum(row["found"] for row in rows) for name, rows in cv.items()},
        "test": {"forest_accuracy": model.score(x_test, y_test), "constant_accuracy": float(y_test.eq(0).mean()),
                 "rule_accuracy": float(days.gt(45).eq(y_test).mean()), "budget_each": budget,
                 "actual_total_churn": int(y_test.sum()), "forest_found": int(y_test.loc[by_model].sum()),
                 "rule_found": int(y_test.loc[by_days].sum()), "rule_binary_candidates": int(days.gt(45).sum()),
                 "model_first_five": ids.loc[by_model].head().tolist(), "rule_first_five": ids.loc[by_days].head().tolist()},
        "fresh_output": {"budget": len(current_ids), "first_five_ids": current_ids[:5].tolist()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "site/data")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    paths = {name: args.data / f"{name}.csv" for name in NAMES}
    d, orders, historic, dates, current = [pd.read_csv(paths[name]) for name in NAMES]
    report = {
        "sha256": {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in paths.items()},
        "profiles": {
            "deliveries": profile(d, "delivery_id", "created"),
            "guest_orders": profile(orders, "order_id", "datetime"),
            "guests_churn": profile(historic, "guest_id"),
            "guests_churn_dates": profile(dates, "guest_id", "snapshot_date"),
            "guests_current": profile(current, "guest_id", "snapshot_date"),
        },
        "deliveries": delivery_metrics(d),
        "orders": order_metrics(orders),
        "churn": churn_metrics(historic, dates, current),
    }
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")


if __name__ == "__main__":
    main()
