"""Re-run the chapter 7 submission checks against any fresh course export."""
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

import matplotlib
import numpy as np
import pandas as pd
import sklearn


ROOT = Path(__file__).resolve().parents[3]
TASKS = (
    "02-precision-recall/report", "03-threshold/recall80", "03-threshold/roc-plot",
    "04-imbalance/cv-up", "06b-feature-check/rf-gain", "07-pipeline/prep-shape",
    "07-pipeline/cv-models", "08-tuning/cv-table", "08-tuning/final-test",
    "08-tuning/top30", "09-project/metric", "09-project/grid", "09-project/final",
    "09-project/speed",
)
FOCUS = {
    "02-precision-recall/report": ["rec1", "rec0", "support1", "macro_f1"],
    "03-threshold/recall80": ["best_t", "best_prec"],
    "06b-feature-check/rf-gain": ["lr_gain", "rf_gain", "rf_std"],
    "07-pipeline/prep-shape": ["n_cols", "test_mean"],
    "08-tuning/cv-table": ["n_close", "cw_close"],
    "08-tuning/top30": ["best_params", "best_top30"],
    "09-project/final": ["test_auc", "model_catch", "rule_share_test", "rule_catch_test", "model_same"],
    "09-project/speed": ["catch_now", "oleg_wait", "others_wait", "oleg_fast", "others_fast"],
}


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


CV_FIXTURE = """
# Preserve the eight parameter combinations but give two candidates equal ranks.
# The best-minus-its-SD cutoff is exactly 0.75.
search.cv_results_['mean_test_score'] = [0.625, 0.75, 0.50, 0.8125, 0.75, 0.4375, 0.6875, 0.5625]
search.cv_results_['std_test_score'] = [0.25, 0.03125, 0.0625, 0.0625, 0.125, 0.0625, 0.03125, 0.03125]
search.cv_results_['rank_test_score'] = [5, 2, 7, 1, 2, 8, 4, 6]
"""

CV_TABLE = """
import pandas as pd
results = pd.DataFrame(search.cv_results_)
columns = ['param_model__C', 'param_model__class_weight', 'mean_test_score', 'std_test_score']
table = results.sort_values('rank_test_score')[columns]
best_index = results['rank_test_score'].idxmin()
best = results.loc[best_index]
cutoff = best['mean_test_score'] - best['std_test_score']
close_rows = table.loc[table['mean_test_score'].ge(cutoff)]
n_close = len(close_rows)
cw_close = set(close_rows['param_model__class_weight'])
"""

CV_MANUAL = """
from sklearn.base import clone
from sklearn.metrics import roc_auc_score

def cv_mean_auc(estimator, X, y, folds):
    scores = []
    for tr, va in folds.split(X, y):
        current = clone(estimator)
        current.fit(X.iloc[tr].reset_index(drop=True), y.iloc[tr].reset_index(drop=True))
        probabilities = current.predict_proba(X.iloc[va].reset_index(drop=True))[:, 1]
        scores.append(roc_auc_score(y.iloc[va], probabilities))
    return sum(scores) / len(scores)
"""

CV_ARGSORT = """
import numpy as np
from sklearn.model_selection import GridSearchCV

def top30_recall(model, X, y):
    p = model.predict_proba(X)[:, 1]
    y = np.asarray(y)
    k = int(len(p) * 0.3)
    top = np.argsort(-p, kind='stable')[:k]
    return y[top].sum() / y.sum()

param_grid = {'model__C': [0.01, 0.1, 1], 'model__class_weight': [None, 'balanced']}
search = GridSearchCV(pipe, param_grid, scoring=top30_recall, cv=kf).fit(X_train, y_train)
best_params = search.best_params_
best_top30 = round(search.best_score_, 3)
"""

PIPE_SHAPE = """
pre = ColumnTransformer([
    ("categories", OneHotEncoder(handle_unknown="ignore"), cat[::-1]),
    ("numbers", make_pipeline(SimpleImputer(strategy="constant", fill_value=0), StandardScaler()), num[::-1]),
])
pre.fit(X_train)
Xt_train, Xt_test = pre.transform(X_train), pre.transform(X_test)
names = list(pre.get_feature_names_out())
n_cols = len(names)
test_mean = round(float(Xt_test[:, names.index("numbers__days_since_last")].mean()), 2)
"""

RF_ENCODER = """
def guest_encoder():
    numeric = ("passthrough", make_column_selector(dtype_include="number"))
    categories = (OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                  make_column_selector(dtype_exclude="number"))
    return make_column_transformer(categories, numeric)
"""

FINAL_EXPLICIT = """
from sklearn.metrics import roc_auc_score
import numpy as np

scores = best.predict_proba(X_test)[:, 1]
test_auc = round(roc_auc_score(y_test, scores), 3)
queue = d.loc[X_test.index, ['lead_id', 'repeat_client', 'channel']].assign(
    deal=y_test, probability=scores).sample(frac=1, random_state=17)
rule = queue['repeat_client'].eq(1) | queue['channel'].eq('рекомендация')
ranked = queue.sort_values(['probability', 'lead_id'], ascending=[False, True])
contracts = queue['deal'].sum()
k = int(rule.sum())
model_ids = ranked.head(k)['lead_id'].tolist()
rule_ids = sorted(queue.loc[rule, 'lead_id'])
model_catch = round(ranked.head(int(len(queue)*0.3))['deal'].sum() / contracts, 3)
rule_share_test = round(rule.mean(), 3)
rule_catch_test = round(queue.loc[rule, 'deal'].sum() / contracts, 3)
model_same = round(ranked.head(k)['deal'].sum() / contracts, 3)
"""


def pairs(task, entry):
    solution = entry["solution"]
    yield "author", True, solution, ""
    if task == "02-precision-recall/report":
        alternative = add(solution, """
matrix = pd.DataFrame(report).T
rec0, rec1 = (round(matrix.loc[str(label), 'recall'], 3) for label in (0, 1))
support1 = int(matrix.loc['1', 'support'])
macro_f1 = round(matrix.loc[['0', '1'], 'f1-score'].mean(), 3)
""")
        yield "equal-weight-f1-from-two-classes", True, alternative, ""
        yield "weighted-f1-and-class-support", False, add(alternative, "macro_f1 = round(report['weighted avg']['f1-score'], 3)"), ""
        yield "fractional-support", False, add(alternative, "support1 += 0.5"), ""
    elif task == "03-threshold/recall80":
        alternative = add(solution, """
rows = []
for t in sorted(set(p), reverse=True):
    prediction = p >= t
    tp = (prediction & y_valid.eq(1).to_numpy()).sum()
    rows.append((t, tp / prediction.sum(), tp / y_valid.sum()))
curve = pd.DataFrame(rows, columns=['threshold', 'precision', 'recall'])
best = curve.loc[curve['recall'].ge(0.85)].nlargest(1, 'precision').iloc[0]
best_t, best_prec = round(best['threshold'], 3), round(best['precision'], 3)
""")
        yield "manual-threshold-counts-in-reverse-order", True, alternative, ""
        yield "reverse-only-the-threshold-labels", False, add(alternative, "curve['threshold'] = curve['threshold'].to_numpy()[::-1]"), ""
        yield "choose-on-final-test", False, changed(solution, "predict_proba(X_valid)", "predict_proba(X_test)").replace("precision_recall_curve(y_valid, p)", "precision_recall_curve(y_test, p)"), ""
    elif task == "03-threshold/roc-plot":
        full = changed(solution, "roc_curve(y_test, p)", "roc_curve(y_test, p, drop_intermediate=False)")
        scatter = changed(full, "ax.plot(fpr, tpr)", "ax.scatter(fpr[::-1], tpr[::-1], s=10)")
        yield "full-roc-as-reversed-scatter", True, scatter, ""
        yield "wrong-diagonal-midpoint", False, changed(scatter, "ax.plot([0, 1], [0, 1]", "ax.plot([0, .5, 1], [0, .7, 1]"), ""
        yield "hidden-diagonal", False, changed(scatter, 'color="grey", linestyle="--"', 'color="grey", linestyle="--", alpha=0'), ""
        yield "same-diagonal-using-line-collection", True, changed(scatter, 'ax.plot([0, 1], [0, 1], color="grey", linestyle="--")',
            'from matplotlib.collections import LineCollection\nax.add_collection(LineCollection([[(0, 0), (1, 1)]], colors="gray"))\nax.set(xlim=(0, 1), ylim=(0, 1))'), ""
    elif task == "04-imbalance/cv-up":
        yield "train-only-copies-per-fold", True, add(solution, """
scores = [
    f1_score(y_train.iloc[va], RandomForestClassifier(n_estimators=50, random_state=0)
             .fit(u.drop(columns='churned'), u['churned']).predict(X_train.iloc[va]))
    for tr, va in kf.split(X_train)
    for u in [upsample(train.iloc[tr])]
]
f1_right = round(float(np.mean(scores)), 3)
"""), ""
        yield "duplicate-before-validating", False, add(solution, "f1_right = f1_wrong"), ""
    elif task == "06b-feature-check/rf-gain":
        encoder_start = solution.index("def guest_encoder():")
        encoder_end = solution.index("g = pd.read_csv", encoder_start)
        cat_first = solution[:encoder_start] + RF_ENCODER + "\n" + solution[encoder_end:]
        yield "categories-before-numbers-in-both-experiments", True, cat_first, ""
        yield "reverse-numeric-columns-in-both-experiments", True, changed(solution,
            'make_column_selector(dtype_include="number")',
            'lambda df: df.select_dtypes(include="number").columns[::-1]'), ""
        yield "rf-std-of-extended-table", False, changed(solution, "rf_old.std()", "rf_new.std()"), ""
    elif task == "07-pipeline/prep-shape":
        source = add(entry["starter"], PIPE_SHAPE)
        yield "columns-and-names-reordered-together", True, source, ""
        yield "only-column-names-reordered", False, add(source, "names = names[::-1]"), ""
        yield "refit-on-test", False, changed(source, "pre.transform(X_test)", "pre.fit_transform(X_test)"), ""
    elif task == "07-pipeline/cv-models":
        start = solution.index("def cv_mean_auc(")
        end = solution.index("models =", start)
        alternative = solution[:start] + CV_MANUAL + "\n" + solution[end:]
        yield "manual-clone-with-reindexed-folds", True, alternative, ""
        yield "rounded-mean-inside-function", False, changed(alternative, "return sum(scores) / len(scores)", "return round(sum(scores) / len(scores), 3)"), ""
        yield "ignore-passed-sample-and-folds", False, changed(solution, "cross_val_score(estimator, X, y, cv=folds", "cross_val_score(estimator, X_train, y_train, cv=kf"), ""
        yield "fit-all-rows-before-folds", False, changed(solution, 'return cross_val_score(estimator, X, y, cv=folds, scoring="roc_auc").mean()',
            'prepared = estimator[0].fit_transform(X, y)\n    return cross_val_score(estimator[-1], prepared, y, cv=folds, scoring="roc_auc").mean()'), ""
    elif task == "08-tuning/cv-table":
        wrong = changed(CV_TABLE, "table['mean_test_score'].ge(cutoff)", "table['mean_test_score'].ge(best['mean_test_score'] - table['std_test_score'])")
        yield "one-cutoff-inclusive", True, CV_TABLE, ""
        yield "limit-with-each-rows-own-sd", False, wrong, ""
        yield "one-cutoff-on-different-grid", True, CV_TABLE, CV_FIXTURE
        yield "limit-with-each-rows-own-sd-on-different-grid", False, wrong, CV_FIXTURE
        yield "reverse-order-within-tied-ranks", True, changed(CV_TABLE, "results.sort_values('rank_test_score')[columns]",
            "results.sort_values(['rank_test_score', 'param_model__C'], ascending=[True, False])[columns]"), CV_FIXTURE
        yield "move-class-labels-leave-values", False, add(CV_TABLE, "table['param_model__class_weight'] = table['param_model__class_weight'].shift(1)"), ""
    elif task == "08-tuning/final-test":
        yield "equivalent-refit-of-best-pipeline", True, changed(solution, "final = search.best_estimator_",
            "from sklearn.base import clone\nfinal = clone(search.best_estimator_).fit(X_train, y_train)"), ""
        yield "refit-on-held-out-test", False, changed(solution, "final = search.best_estimator_",
            "from sklearn.base import clone\nfinal = clone(search.best_estimator_).fit(X_test, y_test)"), ""
    elif task == "08-tuning/top30":
        yield "stable-descending-score-sort", True, CV_ARGSORT, ""
        yield "use-queue-length-as-recall-denominator", False, changed(CV_ARGSORT, "y[top].sum() / y.sum()", "y[top].sum() / k"), ""
        yield "search-with-f1", False, changed(CV_ARGSORT, "scoring=top30_recall", "scoring='f1'"), ""
        yield "reordered-parameter-grid", True, changed(CV_ARGSORT, "[0.01, 0.1, 1]", "[1, 0.1, 0.01]"), ""
    elif task == "09-project/metric":
        alternative = changed(solution, 's.sort_index().sort_values(ascending=False, kind="stable")',
            's.rename("score").rename_axis("key").reset_index().sort_values(["score", "key"], ascending=[False, True]).set_index("key")')
        yield "sort-by-score-then-id-in-one-pass", True, alternative, ""
        yield "tie-by-position-instead-of-id", False, changed(solution, ".sort_index()", ""), ""
        yield "rebuild-k-from-rounded-share", False, changed(solution, "else int(k)", "else int(len(s) * round(k / len(s), 3))"), ""
    elif task == "09-project/grid":
        yield "reverse-candidate-order-and-table-rows", True, add(changed(solution, "[0.01, 0.1, 1, 10]", "[10, 1, 0.1, 0.01]"),
            "res = res.iloc[::-1].reset_index(drop=True)"), ""
        yield "values-attached-to-wrong-candidates", False, add(solution, "res['mean_test_score'] = res['mean_test_score'].to_numpy()[::-1]"), ""
        yield "submission-grid-fit-on-outer-test", False, add(solution, """
# Accidental second fit of the same search after recording the training results.
grid = GridSearchCV(pipe, params, cv=kf, scoring="roc_auc").fit(X_test, y_test)
"""), ""
    elif task == "09-project/final":
        yield "shuffle-aligned-rows-before-ranking-by-id", True, FINAL_EXPLICIT, ""
        yield "swap-two-ranked-ids-preserving-metrics", False, add(FINAL_EXPLICIT, "model_ids[0], model_ids[1] = model_ids[1], model_ids[0]"), ""
        yield "recover-k-from-reported-rule-share", False, changed(FINAL_EXPLICIT, "k = int(rule.sum())",
            "k = int(len(queue) * round(rule.mean(), 3))"), ""
    elif task == "09-project/speed":
        yield "predict-with-the-raw-response-column-absent", True, changed(solution,
            '.fit(X_train, y_train)\ncatch_now = round(catch_rate(y_test, now.predict_proba(X_test)',
            '.fit(X_train.drop(columns="response_hours"), y_train)\ncatch_now = round(catch_rate(y_test, now.predict_proba(X_test.drop(columns="response_hours"))'), ""
        yield "use-response-hours-in-the-intake-model", False, changed(solution, "for c in num if c != \"response_hours\"", "for c in num"), ""


def exercise_map(entries):
    return {
        f'{entry["lesson"].split("/")[1]}/{entry["id"]}': entry
        for entry in entries if entry["kind"] == "task" and entry["lesson"].startswith("ch07/")
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("--data", type=Path, default=ROOT / "site/data")
    parser.add_argument("--source-export", type=Path, help="Reuse probe code from a baseline export with the current checks")
    parser.add_argument("--task", action="append", choices=TASKS, help="Run only the selected task ID")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--list", action="store_true", help="List expected verdicts without importing the harness or running checks")
    args = parser.parse_args()
    data_dir = args.data.resolve()
    raw = args.export.read_bytes()
    chapter = [entry for entry in json.loads(raw) if entry["lesson"].startswith("ch07/")]
    tasks = exercise_map(chapter)
    sources = exercise_map(json.loads(args.source_export.read_bytes())) if args.source_export else tasks
    runtime = None if args.list else harness()
    report = {
        "export_sha256": hashlib.sha256(raw).hexdigest(),
        "coverage": dict(Counter(entry["kind"] for entry in chapter)),
        "runtime": {"python": sys.version.split()[0], "pandas": pd.__version__,
                    "numpy": np.__version__, "sklearn": sklearn.__version__, "matplotlib": matplotlib.__version__},
        "cases": [],
    }
    data_files = sorted({file for task in tasks.values() for file in task["files"]})
    if args.source_export:
        report["source_export_sha256"] = hashlib.sha256(args.source_export.read_bytes()).hexdigest()
    for key in args.task or TASKS:
        task = tasks[key]
        for label, expect, source, fixture in pairs(key, sources[key]):
            if label == "author":
                source = task["solution"]
            case = {"task": key, "case": label, "expected": expect}
            report["cases"].append(case)
            if args.list:
                continue
            with tempfile.TemporaryDirectory() as work:
                previous = Path.cwd()
                try:
                    for name in data_files:
                        shutil.copyfile(data_dir / name, Path(work) / name)
                    os.chdir(work)
                    setup = task.get("setup") or ""
                    result = runtime.run(add(source, f"print({{{', '.join(repr(k) + ': ' + k for k in FOCUS.get(key, ()))}}})"),
                                         task["check"], add(setup, fixture), show_last=bool(task.get("display")))
                finally:
                    os.chdir(previous)
            check = result.get("check") or {}
            case.update(accepted=check.get("passed", False), message=check.get("msg"), error=result.get("error"))
            if key in FOCUS:
                lines = result["out"].strip().splitlines()
                case["output"] = lines[-1] if lines else ""
    if not args.list:
        report["mismatches"] = sum(case["expected"] != case["accepted"] or bool(case["error"]) for case in report["cases"])
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return int(bool(report.get("mismatches")))


if __name__ == "__main__":
    raise SystemExit(main())
