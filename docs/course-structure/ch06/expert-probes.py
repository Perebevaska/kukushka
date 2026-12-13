"""Run chapter 6 code/check pairs against a chapter or full course export."""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np
import pandas as pd
import sklearn


ROOT = Path(__file__).resolve().parents[3]
TASKS = (
    "02-split/depth-curve", "03-tree/leaf-size", "04-categorical/dummies",
    "04-categorical/shop-rate", "05-forest/vote", "05-forest/avg-proba",
    "06-logistic/threshold", "06b-probabilities/calib", "07-regression/residuals",
    "08b-groups-speed/group-split", "08b-groups-speed/group-cv",
    "09-project/final", "09-project/top",
)
DATA = ("deliveries.csv", "guest_orders.csv", "guests_churn.csv",
        "guests_churn_dates.csv", "guests_current.csv")


def harness():
    spec = importlib.util.spec_from_file_location("course_harness", ROOT / "site/assets/harness.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def changed(source, old, new):
    if old not in source:
        raise ValueError(f"Фрагмент исходного решения изменился: {old}")
    return source.replace(old, new, 1)


def add(source, fragment):
    return source + "\n" + fragment.strip() + "\n"


def top_explicit():
    return """
import pandas as pd
risk = pd.Series(model.predict_proba(X_test)[:, 1], index=X_test.index)
candidates = g.loc[X_test.index, ["guest_id"]].assign(
    risk=risk, days_since_last=X_test["days_since_last"], churned=y_test)
k = int(len(candidates) * 0.1)
picked = candidates.sort_values(["risk", "guest_id"], ascending=[False, True]).head(k)
top = picked.set_index("guest_id")[["risk"]]
top_ids = top.index.tolist()
top_rate = round(picked["churned"].mean(), 3)
lift = round(picked["churned"].mean() / y_test.mean(), 1)
already_gone = round(picked["days_since_last"].gt(45).mean(), 3)
rule = candidates.sort_values(["days_since_last", "guest_id"], ascending=[False, True]).head(k)
rule_top_ids = rule["guest_id"].tolist()
rule_top_rate = round(rule["churned"].mean(), 3)
fresh = pd.read_csv("guests_current.csv").set_index("guest_id")
fresh["avg_check"] = fresh["avg_check"].fillna(0)
features = pd.get_dummies(fresh.drop(columns="snapshot_date"), dtype=int)
features = features.reindex(columns=model.feature_names_in_, fill_value=0)
current_risk = pd.Series(model.predict_proba(features)[:, 1], index=fresh.index)
current_ids = (current_risk.rename("risk").reset_index()
               .sort_values(["risk", "guest_id"], ascending=[False, True])
               .head(int(len(fresh) * 0.1))["guest_id"].tolist())
risk = risk.sort_index(ascending=False)
current_risk = current_risk.sort_index(ascending=False)
"""


def pairs(task, solution):
    if task == "02-split/depth-curve":
        yield "min-depth-on-validation", True, add(solution, """
best_depth = min(range(1, 11), key=lambda k: (-validation_scores[k-1], k))
"""), None
        yield "choose-on-final-test", False, add(solution, """
validation_scores = [
    DecisionTreeClassifier(max_depth=k, random_state=0).fit(X_train, y_train).score(X_test, y_test)
    for k in range(1, 11)
]
best_depth = 1 + validation_scores.index(max(validation_scores))
"""), None
    if task == "03-tree/leaf-size":
        yield "take-best-by-validation", True, solution, None
        yield "optimize-final-test", False, add(solution, """
validation_by_leaf = {
    k: round(DecisionTreeClassifier(min_samples_leaf=k, random_state=0).fit(X_train, y_train).score(X_test, y_test), 3)
    for k in (1, 5, 20, 50, 100)
}
best_leaf = max(validation_by_leaf, key=validation_by_leaf.get)
"""), None
    if task == "04-categorical/dummies":
        clean = """
import pandas as pd
d = pd.read_csv("deliveries.csv")
ok = d[d["actual_min"].between(1, 299)]
dm = pd.get_dummies(ok["courier"].sort_index(ascending=False), dtype=bool)
n_walk = dm["пеший"].sum()
"""
        yield "bare-bool-flags-permuted-together", True, clean, None
        yield "same-count-wrong-row-flags", False, add(clean, """
dm["пеший"] = dm["пеший"].sort_values().to_numpy()
"""), None
        yield "includes-unclosed-and-anomalous-rows", False, add(clean, """
dm = pd.get_dummies(d["courier"], dtype=bool)
n_walk = dm["пеший"].sum()
"""), None
    if task == "04-categorical/shop-rate":
        yield "reordered-rows-retain-id", True, add(solution, """
X_train = X_train.sort_index(ascending=False)
X_test = X_test.sort_index(ascending=False)
y_train = y_train.sort_index(ascending=False)
y_test = y_test.sort_index(ascending=False)
"""), None
        yield "reordered-shop-only", False, add(solution, """
X_test["shop_id"] = X_test["shop_id"].sort_values().to_numpy()
"""), None
    if task == "05-forest/vote":
        yield "sum-majority-full-precision", True, add(solution, """
acc_vote = round(((np.sum(votes, axis=0) >= 4) == y_test).mean(), 3)
"""), None
        yield "tree-accuracy-rounded-before-submit", False, add(solution, """
tree_accs = [round(a, 3) for a in tree_accs]
"""), None
        yield "tree-accuracy-order-lost", False, add(solution, """
tree_accs = sorted(tree_accs)
"""), None
    if task == "05-forest/avg-proba":
        yield "mean-soft-votes", True, solution, None
        yield "hard-votes-for-soft-votes", False, add(solution, """
manual = np.mean([t.predict(X_test.to_numpy()) for t in forest.estimators_], axis=0)
max_diff = float(np.max(np.abs(manual - forest.predict_proba(X_test)[:, 1])))
"""), None
        yield "library-result-as-manual-mean", False, add(solution, """
manual = forest.predict_proba(X_test)[:, 1]
max_diff = 0.0
"""), None
    if task == "06-logistic/threshold":
        yield "validation-retains-holdout", True, solution, None
        yield "choose-cutoff-on-holdout", False, changed(
            solution, "p = LogisticRegression", "X_valid, y_valid = X_test, y_test\np = LogisticRegression"
        ), None
    if task == "06b-probabilities/calib":
        yield "reordered-calibration-bins", True, add(solution, """
cal = cal.iloc[::-1].copy()
"""), None
        yield "fractional-count", False, add(solution, """
cal["n"] = cal["n"] + 0.1
"""), None
        yield "p0-and-p1-both-included", True, solution, "calibration"
        yield "p0-removed", False, changed(solution, "include_lowest=True", "include_lowest=False"), "calibration"
    if task == "07-regression/residuals":
        yield "row-permutation-preserves-keys", True, add(solution, """
res = res.sort_index(ascending=False)
"""), None
        yield "permute-predictions-only", False, add(solution, """
res["pred"] = res["pred"].sort_values().to_numpy()
"""), None
        yield "key-by-real-delivery-id", True, add(solution, """
res = res.join(ok["delivery_id"]).set_index("delivery_id")
"""), None
    if task == "08b-groups-speed/group-split":
        yield "balanced-groups", True, solution, "groups"
        yield "balanced-row-split-instead-of-group", False, add(solution, """
train_idx, test_idx = train_test_split(np.arange(len(groups)), test_size=0.25, random_state=4)
n_test_rows = len(test_idx)
n_test_guests = groups.iloc[test_idx].nunique()
common = len(set(groups.iloc[train_idx]) & set(groups.iloc[test_idx]))
""").replace("import pandas as pd", "import numpy as np\nimport pandas as pd", 1), "groups"
    if task == "08b-groups-speed/group-cv":
        yield "same-folds-materialized-as-split-list", True, changed(
            solution, "cv=GroupKFold(5), groups=groups",
            "cv=list(GroupKFold(5).split(X, y, groups=groups))"), None
        yield "each-order-is-its-own-group", False, changed(
            solution, "groups=groups", 'groups=o["order_id"]'), None
    if task == "09-project/final":
        yield "accuracy-via-match-count", True, add(solution, """
test_acc = round(float((model.predict(X_test) == y_test.to_numpy()).mean()), 3)
"""), None
        yield "fit-on-train-and-holdout", False, changed(
            solution, ".fit(X_train, y_train)", ".fit(pd.concat([X_train, X_test]), pd.concat([y_train, y_test]))"
        ), None
    if task == "09-project/top":
        yield "guest-id-column-or-index-and-reordered-risks", True, top_explicit(), None
        yield "new-current-pool-with-ties", True, top_explicit(), "current"
        yield "guess-tie-by-file-order", False, changed(
            top_explicit(), '.sort_values(["risk", "guest_id"], ascending=[False, True])\n               .head',
            '.sort_values("risk", ascending=False, kind="stable")\n               .head'), "current"
        yield "swap-risk-between-ids", False, add(top_explicit(), """
risk = pd.Series(risk.to_numpy()[::-1], index=risk.index)
"""), None


def make_fixtures(directory):
    orders = pd.read_csv(directory / "guest_orders.csv")
    balanced = orders.groupby("guest_id", sort=True).head(2).copy()
    balanced.to_csv(directory / "groups.csv", index=False)

    current = pd.read_csv(directory / "guests_current.csv").head(40)
    tied = current.iloc[[0] * len(current)].copy()
    tied["guest_id"] = sorted(current["guest_id"], reverse=True)
    tied.to_csv(directory / "current.csv", index=False)

    from sklearn.model_selection import train_test_split
    deliveries = pd.read_csv(directory / "deliveries.csv")
    valid = deliveries.index[deliveries["actual_min"].between(1, 299)]
    _, held_out = train_test_split(valid, test_size=0.25, random_state=42)
    deliveries.loc[held_out[0], "promised_min"] = 10000000
    deliveries.loc[held_out[1], "distance_km"] = 10000000
    deliveries.to_csv(directory / "calibration.csv", index=False)


def run_probe(module, task, source, fixture, data_dir, fixture_dir):
    substitutions = {
        "groups": "guest_orders.csv",
        "current": "guests_current.csv",
        "calibration": "deliveries.csv",
    }
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        for file in DATA:
            original = fixture_dir / (fixture + ".csv") if substitutions.get(fixture) == file else data_dir / file
            shutil.copyfile(original, work / file)
        previous = Path.cwd()
        try:
            os.chdir(work)
            return module.run(source, task["check"], task.get("setup"), show_last=bool(task.get("display")))
        finally:
            os.chdir(previous)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("--data", type=Path, default=ROOT / "site/data")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    data_dir = args.data.resolve()
    raw = args.export.read_bytes()
    chapter = [entry for entry in json.loads(raw) if entry["lesson"].startswith("ch06/")]
    tasks = {
        f'{entry["lesson"].split("/")[1]}/{entry["id"]}': entry
        for entry in chapter if entry["kind"] == "task"
    }
    runtime = harness()
    results = []
    with tempfile.TemporaryDirectory() as fixtures:
        fixtures = Path(fixtures)
        for file in DATA:
            shutil.copyfile(data_dir / file, fixtures / file)
        make_fixtures(fixtures)
        for key in TASKS:
            task = tasks[key]
            for label, expect, source, fixture in pairs(key, task["solution"]):
                result = run_probe(runtime, task, source, fixture, data_dir, fixtures)
                check = result.get("check") or {}
                results.append({
                    "task": key, "case": label, "fixture": fixture, "expected": expect,
                    "accepted": check.get("passed", False), "message": check.get("msg"),
                    "error": result.get("error"),
                })
    report = {
        "export_sha256": hashlib.sha256(raw).hexdigest(),
        "coverage": dict(Counter(entry["kind"] for entry in chapter)),
        "runtime": {"python": sys.version.split()[0], "pandas": pd.__version__,
                    "numpy": np.__version__, "sklearn": sklearn.__version__},
        "mismatches": sum(result["expected"] != result["accepted"] or bool(result["error"]) for result in results),
        "cases": results,
    }
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return int(bool(report["mismatches"]))


if __name__ == "__main__":
    raise SystemExit(main())
