"""Проверки главы 11 на сохранённом экспорте задач через общий исполнитель курса."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from textwrap import dedent
import warnings

from sklearn.exceptions import ConvergenceWarning

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "site/assets"))
import harness


def replace(code, old, new):
    if old not in code:
        raise ValueError(f"В новой редакции изменилась строка пробы: {old!r}")
    return code.replace(old, new, 1)


def probes(task, item):
    solution = item["solution"]
    yield "author", True, solution, None
    if task == "n-params":
        code = replace(solution, "n_in * n_out + n_out for n_in, n_out in zip(sizes[:-1], sizes[1:])",
                       "(n_in + 1) * n_out for n_in, n_out in zip(sizes, sizes[1:])")
        yield "adjacent-products", True, code, None
        yield "weights-only", False, replace(code, "(n_in + 1) * n_out", "n_in * n_out"), None
    elif task == "shapes":
        yield "one-and-five-rows", True, solution + dedent("""

            for rows in [1, 5]:
                values, layers = forward(X[:rows], Ws, bs)
                assert layers == [(rows, 16), (rows, 8), (rows, 1)]
                assert values.shape == (rows, 1)
            print("1 and 5 rows:", out_shape, [w.shape for w in Ws])
        """), None
        bad = replace(solution, "A = X", "A = X.reshape(100, 10)")
        yield "fixed-batch-shape", False, bad, None
    elif task == "he-layers":
        alt = dedent("""
            import numpy as np
            sizes = [784, 128, 64, 10]
            inputs = np.asarray(sizes[:-1])
            scales = np.sqrt(2 / inputs)
            own = np.sqrt(inputs) * scales
            shared = np.sqrt(inputs) * scales[0]
            he = scales.round(3).tolist()
            mult_he = own.round(3).tolist()
            mult_one = shared.round(3).tolist()
            shrink = round(float(np.prod(np.sqrt(inputs / inputs[0]))), 3)
            print(he, mult_he, mult_one, shrink)
        """)
        yield "vectorized-ratio", True, alt, None
        bad = replace(alt, "shared = np.sqrt(inputs) * scales[0]", "shared = np.sqrt(inputs) * round(float(scales[0]), 3)")
        yield "first-scale-rounded-early", False, bad, None
    elif task == "clip-norm":
        alt = replace(solution, "n = np.linalg.norm(g)", "n = float(np.sqrt(g @ g))")
        yield "scalar-dot-norm", True, alt, None
        bad = replace(solution, "return g * (max_norm / n)", "return np.clip(g, -max_norm, max_norm)")
        yield "componentwise-clip", False, bad, None
    elif task == "zero-init":
        alt = replace(solution, "np.outer(d2, w2)", "(d2[:, None] * w2[None, :])")
        yield "broadcast-gradients", True, alt, None
        yield "strict-relu-mask", False, replace(alt, "(Z1 >= 0)", "(Z1 > 0)"), None
        frozen = replace(alt, "b1 = b1 - lr * dH.sum(axis=0)", "b1 = b1")
        yield "hidden-bias-frozen", False, frozen + "\nprint(acc_const, same_neurons, b1)\n", None
        frozen = replace(alt, "w2 = w2 - lr * H.T @ d2", "w2 = w2")
        yield "output-weights-frozen", False, frozen + "\nprint(acc_const, same_neurons, w2)\n", None
    elif task == "lr":
        alt = dedent("""
            res, truth = {}, {}
            for rate in [0.05, 0.5, 5, 20]:
                loss, accuracy = train(rate, 2000)
                truth[rate] = loss, accuracy
                res[rate] = round(loss, 3), round(accuracy, 3)
            best_lr = min(truth, key=lambda rate: truth[rate][0])
            broken = [rate for rate in truth if truth[rate][1] < 0.85]
            print(res, best_lr, broken)
        """)
        early = alt.replace("key=lambda rate: truth[rate][0]", "key=lambda rate: res[rate][0]").replace("if truth[rate][1] < 0.85", "if res[rate][1] < 0.85")
        yield "raw-metrics", True, alt, None
        yield "premature-rounding-original", False, early, None
        boundary = dedent("""

            def boundary_train(rate, steps):
                loss, accuracy = {0.05: (0.50, 0.8496), 0.5: (0.0914, 0.8504),
                                  5: (0.0906, 0.95), 20: (0.796, 0.770)}[rate]
                return loss, accuracy
            train = _reference_train = boundary_train
        """)
        yield "raw-metrics-boundary", True, alt, boundary
        yield "premature-rounding-boundary", False, early, boundary
    elif task == "backprop-check":
        alt = replace(solution, "np.outer(d2, w2)", "(d2[:, None] * w2[None, :])")
        yield "broadcast-gradients", True, alt, None
        yield "wrong-element", False, alt.replace("[0, 1]", "[0, 0]"), None
    elif task == "first-mlp":
        alt = replace(solution, "model[-1].coefs_[0].size", "X_train.shape[1] * 16")
        alt += "\nprint(len(X_train), len(X_validation), X_train.shape[1], auc, n_weights)\n"
        yield "derive-weight-count", True, alt, None
        yield "hard-label-auc", False, replace(alt, "model.predict_proba(X_validation)[:, 1]", "model.predict(X_validation)"), None
        yield "training-auc", False, replace(alt, "y_validation, model.predict_proba(X_validation)", "y_train, model.predict_proba(X_train)"), None
    elif task == "arch-grid":
        alt = replace(solution, "import train_test_split, GridSearchCV", "import train_test_split, GridSearchCV, StratifiedKFold")
        alt = replace(alt, "cv=3, scoring=", "cv=StratifiedKFold(n_splits=3), scoring=")
        alt += dedent("""

            # Переставляем уже отложенные метки. Обучение и выбор сетки пересчитываем.
            import numpy as np
            shuffled = np.random.default_rng(7).permutation(y_test)
            repeat = GridSearchCV(pipe, grid.param_grid, cv=3, scoring="roc_auc").fit(X_train, y_train)
            assert repeat.best_params_ == best_params
            assert np.isclose(repeat.best_score_, grid.best_score_)
            print("AUC with permuted holdout labels:", round(roc_auc_score(shuffled, repeat.predict_proba(X_test)[:, 1]), 3))
        """)
        yield "folds-explicit-and-final-label-permutation", True, alt, None
        bad = replace(solution, "y_test, grid.predict_proba(X_test)", "y_train, grid.predict_proba(X_train)")
        yield "training-auc-as-final", False, bad, None
        test_choice = dedent("""

            from sklearn.base import clone
            from sklearn.model_selection import ParameterGrid
            candidates = []
            for params in ParameterGrid(grid.param_grid):
                candidate = clone(pipe).set_params(**params).fit(X_train, y_train)
                score = roc_auc_score(y_test, candidate.predict_proba(X_test)[:, 1])
                candidates.append((score, params))
            test_score, best_params = max(candidates, key=lambda item: item[0])
            row = grid.cv_results_["params"].index(best_params)
            cv_auc = round(grid.cv_results_["mean_test_score"][row], 3)
            test_auc = round(test_score, 3)
            print("Selected by test:", best_params, cv_auc, test_auc)
        """)
        yield "select-architecture-on-final-test", False, solution + test_choice, None
        leaked = replace(solution, "pipe = make_pipeline(StandardScaler(), ", "scaler = StandardScaler().fit(X)\npipe = make_pipeline(")
        leaked = replace(leaked, "grid.fit(X_train, y_train)", "grid.fit(scaler.transform(X_train), y_train)")
        leaked = replace(leaked, "grid.predict_proba(X_test)", "grid.predict_proba(scaler.transform(X_test))")
        leaked += dedent("""

            print("Scaling fit on all rows:", best_params, cv_auc, test_auc)
        """)
        yield "scale-all-before-split", False, leaked, None
    elif task == "zero-grad":
        alt = replace(solution, "        if zero_grad:\n            grad = 0.0\n", "")
        alt = replace(alt, "grad += ", "grad = (0 if zero_grad else grad) + ")
        yield "explicit-gradient-assignment", True, alt, None
        yield "always-accumulate", False, replace(alt, "0 if zero_grad else grad", "grad"), None
    elif task == "softmax-net":
        alt = replace(solution, "D @ W2.T", "np.einsum('nk,hk->nh', D, W2)")
        alt += "\nprint(acc, W1.shape, W2.shape, b1.shape, b2.shape)\n"
        yield "tensor-contraction", True, alt, None
        early = replace(solution, "    dH = D @ W2.T * (Z1 > 0)\n    W2 = W2 - 0.5 * H.T @ D", "    W2 = W2 - 0.5 * H.T @ D\n    dH = D @ W2.T * (Z1 > 0)")
        for name, bad in [
            ("update-output-early", early),
            ("freeze-output", replace(solution, "W2 = W2 - 0.5 * H.T @ D", "W2 = W2")),
            ("freeze-hidden", replace(solution, "W1 = W1 - 0.5 * X.T @ dH", "W1 = W1")),
            ("ignore-bias-at-inference", replace(solution, "P = softmax(np.maximum(0, X @ W1 + b1) @ W2 + b2)", "P = softmax(np.maximum(0, X @ W1) @ W2)")),
        ]:
            yield name, False, bad + "\nprint(acc)\n", None
    elif task == "start-loss":
        yield "scalar-math-log", True, "from math import log\n" + solution.replace("np.log(", "log("), None
        yield "logarithm-base-10", False, solution.replace("np.log(", "np.log10("), None
    elif task == "smoke-test":
        alt = solution + dedent("""

            check_two = smoke(step_a, n=5, steps=2, lr=0.1)
            params = init()
            for _ in range(2):
                params = step_a(params, X[:5], y[:5], 0.1)
            assert np.isclose(check_two[1], loss_of(params, X[:5], y[:5]))
            print(check_two)
        """)
        yield "check-small-transfer", True, alt, None
        bad = solution.replace("range(steps)", "range(300)").replace("X[:n], y[:n], lr", "X[:16], y[:16], 0.5").replace("X[:n], y[:n])", "X[:16], y[:16])")
        yield "ignore-function-arguments", False, bad, None
    elif task == "dropout":
        alt = replace(solution, "H * mask / (1 - rate)", "np.where(mask, H / (1 - rate), 0)")
        yield "masked-conditional", True, alt, None
        bad = solution.replace(">= rate", ">= 0.3").replace("/ (1 - rate)", "/ 0.7")
        yield "ignore-function-rate", False, bad, None
    elif task == "dropout-net":
        alt = solution.replace("H = H * M", "H *= M")
        yield "equivalent-hidden-multiplication", True, alt, None
        bad = dedent("""
            def accuracy(params, X, y):
                W1, b1, w2, b2 = params
                H = np.maximum(0, X @ W1 + b1)
                mask = np.random.default_rng(42).random(H.shape) >= 0.3
                return round(float((((H * mask / 0.7) @ w2 + b2 > 0) == y).mean()), 3)
        """) + "\n" + solution
        yield "dropout-still-on-at-evaluation", False, bad + "\nprint(res, best_rate)\n", None
    elif task == "errors":
        alt = replace(solution, "np.argsort(proba.max(1),kind='stable')[:37].tolist()", "sorted(range(len(proba)), key=lambda n: (proba[n].max(), n))[:37]")
        alt = replace(alt, "np.argsort(knn_proba.max(1),kind='stable')[:37].tolist()", "sorted(range(len(knn_proba)), key=lambda n: (knn_proba[n].max(), n))[:37]")
        alt += "\nprint(top_pair, n_errors, review_share, errors_caught, missed_mlp, missed_knn)\n"
        yield "explicit-position-tiebreaker", True, alt, None
        yield "reverse-knn-ties", False, replace(alt, "(knn_proba[n].max(), n)", "(knn_proba[n].max(), -n)"), None
        yield "swap-confusion-direction", False, replace(alt, "top_pair = (int(i), int(j))", "top_pair = (int(j), int(i))"), None
        bad = replace(solution, "return list(dict.fromkeys(phone for phone, review in zip(phone_ids,digit_review) if review))",
                      "return list(dict.fromkeys(str(int(phone)) if phone.isdigit() else phone for phone, review in zip(phone_ids, digit_review) if review))")
        bad += "\nprint(operator_queue(['010', '10', '003'], [True, True, True]))\n"
        yield "coerce-numeric-phone-ids", False, bad, None
    elif task == "blur-transfer":
        alt = replace(solution, 'rule_name="margin"', 'rule_name="confidence"')
        alt = replace(alt, "score=top[:,-1]-top[:,-2]", "score=top[:,-1]")
        alt = replace(alt, "где две наиболее вероятные цифры близки", "где наибольшая вероятность низкая")
        yield "confidence-rule", True, alt, None
        bad = replace(solution, "queue=np.argsort(score,kind=\"stable\")[:37].tolist()", "queue=np.argsort(-score,kind=\"stable\")[:37].tolist()")
        yield "most-confident-in-queue", False, bad, None


def trials(items, wanted):
    for item in items:
        task = item["id"]
        if item.get("kind") != "task" or not item["lesson"].startswith("ch11/") or task not in wanted:
            continue
        for label, expected, code, setup in probes(task, item):
            yield dict(lesson=item["lesson"], id=task, case=label, expected=expected,
                       files=item.get("files", []), code=code, check=item["check"],
                       setup=(item.get("setup") or "") + (setup or ""))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("task", nargs="*")
    parser.add_argument("--emit", action="store_true", help="Вывести программы для запуска в Pyodide")
    args = parser.parse_args()
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    warnings.filterwarnings("ignore", category=ConvergenceWarning)
    rows = json.loads(args.export.read_text())
    ids = ("n-params shapes he-layers clip-norm zero-init lr backprop-check first-mlp arch-grid "
           "zero-grad softmax-net start-loss smoke-test dropout dropout-net errors blur-transfer").split()
    wanted = set(args.task or ids)
    cases = list(trials(rows, wanted))
    if not cases:
        parser.error("В экспорте не найдено выбранных заданий главы 11")
    if args.emit:
        print(json.dumps(cases, ensure_ascii=False))
        return 0
    failures = 0

    with tempfile.TemporaryDirectory(prefix="ch11-expert-") as directory:
        os.chdir(directory)
        for case in cases:
            for name in case["files"]:
                shutil.copyfile(ROOT / "site/data" / name, name)
            result = harness.run(case["code"], case["check"], case["setup"])
            passed = result["check"]["passed"]
            failures += not result["ok"] and not (case["case"] in {"most-confident-in-queue", "reverse-knn-ties"} and result["error"]["type"] == "AssertionError")
            print(json.dumps({
                **{name: case[name] for name in ("lesson", "id", "case", "expected")},
                "accepted": passed, "ran": result["ok"], "message": result["check"]["msg"],
                "error": result.get("error"), "out": result.get("out"),
            }, ensure_ascii=False), flush=True)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
