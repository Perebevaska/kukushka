"""Адресные повторы на текущем экспорте. Используются только копии CSV."""
from pathlib import Path
import json
import shutil
import tempfile
import os
import sys
import hashlib

def probes(ordered_train=False):
    # ID, сценарий, ожидаемый зачёт, замены в тексте решения, добавка к коду.
    yield "roc-plot", "left", True, [('ax.set_title("ROC-кривая леса")', 'ax.set_title("ROC-кривая леса", loc="left")')], ""
    yield "final-test", "automatic-steps", True, [('final = search.best_estimator_', 'final = make_pipeline(*search.best_estimator_[:])')], ""
    yield "speed", "other-name", True, [('now = Pipeline', 'early = Pipeline'), ('now.predict_proba', 'early.predict_proba')], 'now = pd.Timestamp.now()'
    yield "cv-table", "another-column-order", True, [], "table = table[table.columns[::-1]]"
    yield "rf-gain", "unscaled", False, [('guest_encoder(), StandardScaler(), LogisticRegression', 'guest_encoder(), LogisticRegression')], ""
    yield "rf-gain", "mixed-order", False, [('lr = cross_val_score(', 'if "is_new" in X_train:\n        X_train = X_train[X_train.columns[::-1]]\n    lr = cross_val_score(')], ""

    # В новой версии 09/pipe исходный порядок обучающих строк указан в условии.
    yield "pipe", "reverse-fit-rows", not ordered_train, [('pre = make_pipeline', 'X_train, y_train = X_train.iloc[::-1], y_train.iloc[::-1]\npre = make_pipeline')], ""
    yield "top30", "ceil", False, [('int(len(p) * 0.3)', 'int(np.ceil(len(p) * 0.3))')], ""
    yield "grid", "two-nearest-scores", False, [], '''order = res.sort_values("mean_test_score").index
j = np.argmin(np.diff(res.loc[order, "mean_test_score"]))
rows = order[j:j+2]
res.loc[rows,"mean_test_score"] = res.loc[rows[::-1],"mean_test_score"].to_numpy()'''.replace('order =', 'import numpy as np\norder =')
    yield "grid", "wrong-C", False, [], 'res["param_model__C"] = res["param_model__C"].iloc[::-1].to_numpy()'
    yield "roc-plot", "hidden-diagonal", False, [('ax.plot([0, 1], [0, 1],', 'ax.plot([0, 1], [0, 1], transform=fig.transFigure,')], ""
    yield "roc-plot", "offset-curve", False, [('ax.plot(fpr, tpr)', 'from matplotlib.transforms import Affine2D\nax.plot(fpr, tpr, transform=Affine2D().translate(2, 0) + ax.transData)')], ""

def check(tasks, data, only):
    import harness, sklearn, pandas, numpy, matplotlib
    out = {'python':sys.version.split()[0], 'platform':sys.platform, 'sklearn':sklearn.__version__,
           'numpy':numpy.__version__, 'pandas':pandas.__version__, 'matplotlib':matplotlib.__version__, 'cases':[]}
    ordered_train = '--ordered-train' in only
    only = [name for name in only if name != '--ordered-train']
    if ordered_train:
        out['condition'] = '09/pipe требует исходный порядок строк CSV в обучающей части'
    for key, name, want, changes, extra in probes(ordered_train):
        if only and name not in only:
            continue
        row = tasks[key]
        source = row['solution']
        for before, after in changes:
            assert before in source, (name, before)
            source = source.replace(before, after)
        if extra:
            source += '\n' + extra
        if data:
            for file in row['files']:
                shutil.copyfile(data / file, file)
        result = harness.run(source, row['check'], row.get('setup'), row.get('display', False))
        actual = result.get('check') or {}
        case = {'id':key, 'name':name, 'expected':want, 'actual':actual.get('passed'),
                'message':actual.get('msg'), 'error':result['error'],
                'hash':hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()[:16]}
        out['cases'].append(case)
        print(name, case['actual'], case['message'], file=sys.stderr, flush=True)
    return json.dumps(out, ensure_ascii=False, indent=2)

def run(export, data=None, only=()):
    tasks = {r['id']:r for r in json.loads(Path(export).read_text())
             if r['lesson'].startswith('ch07/') and 'solution' in r}
    return check(tasks, data, only)

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[3]
    sys.path.insert(0, str(root / 'site/assets'))
    export = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as work:
        os.chdir(work)
        os.environ['MPLCONFIGDIR'] = work
        print(run(export, root / 'site/data', sys.argv[2:]))
