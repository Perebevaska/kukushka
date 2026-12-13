"""Run predeclared chapter 10 submissions against a frozen or fresh export."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FROZEN = HERE / 'before-export.json'
THREAD_LIMITS = dict(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1',
                     VECLIB_MAXIMUM_THREADS='1')


def records(path):
    return {f"{t['lesson'].removeprefix('ch10/')}/{t['id']}": t
            for t in json.loads(path.read_text())
            if t['lesson'].startswith('ch10/') and t['kind'] == 'task'}


def replace(code, old, new):
    if old not in code:
        raise ValueError(f'The frozen answer has no fragment {old!r}')
    return code.replace(old, new, 1)


def substitute_fit(code):
    code = replace(code, '    fit_s = timed_fit(', '    measured = LinearRegression()\n    fit_s = timed_fit(')
    code = replace(code, 'timed_fit(name, model, ', 'timed_fit(name, measured, ')
    code = replace(code, 'pred, predict_ms = timed_predict(name, model, ', '_, predict_ms = timed_predict(name, measured, ')
    if 'X_te)' in code:
        return replace(code, '    rmse =', '    pred = model.fit(X_tr, y_tr).predict(X_te)\n    rmse =') + '\n'
    return replace(code, '    rows.append', '    pred = model.fit(X[tr], y[tr]).predict(X[~tr])\n    rows.append')


def submissions(frozen):
    def one(task, label, expected, edit=None, fixture=None):
        answer = frozen[task]['solution']
        if isinstance(edit, tuple):
            answer = replace(answer, *edit)
        elif callable(edit):
            answer = edit(answer)
        elif edit:
            answer += '\n' + edit
        return dict(id=task, case=label, expected=expected, fixture=fixture, code=answer)

    def cases(task, alternative, *errors):
        yield one(task, 'author', True)
        yield one(task, 'alternative', True, alternative)
        for label, change in errors:
            yield one(task, label, False, change)

    yield from cases('01-gradient/stop-rule',
        ('    w, prev = 0.0, loss(0.0)\n'
         '    for step in range(1, max_steps + 1):\n'
         '        w = w - lr * grad(w)\n'
         '        cur = loss(w)\n'
         '        if abs(prev - cur) < tol:\n'
         '            return w, step\n'
         '        prev = cur',
         '    w, prev, step = 0.0, loss(0.0), 0\n'
         '    while step < max_steps:\n'
         '        candidate = w - lr * grad(w)\n'
         '        cur = loss(candidate)\n'
         '        step += 1\n'
         '        change = abs(cur - prev)\n'
         '        w, prev = candidate, cur\n'
         '        if change < tol:\n'
         '            return w, step'),
        ('claim-convergence', ("'small_step_not_minimum' if abs(grad(_tiny_w)) > 1e-3 else 'small_gradient'",
                               "'small_gradient'")),
        ('signed-loss-change', ('abs(prev - cur) < tol', 'prev - cur < tol')),
        ('ignore-max-steps', lambda s: s + '\n_computed_descend = descend\n'
             'def descend(lr, tol=1e-6, max_steps=10000):\n'
             '    return _computed_descend(lr, tol)\n'))
    promise = '01b-numeric/promise-time'
    search = 'next(t for t in range(301) if np.mean(a > t) <= .10)'
    bisect = (search, 'first_feasible(lambda minute: np.mean(a > minute) <= .10, 0, 300)')
    percentile = (search, 'int(np.ceil(np.quantile(a, 0.9)))')
    yield from cases(promise, bisect,
        ('one-minute-late', (search, search + ' + 1')),
        ('all-couriers', ('a = g["actual_min"].values', 'a = ok["actual_min"].values')))
    yield one(promise, 'alternative-boundary', True, bisect, 'promise-boundary')
    yield one(promise, 'linear-percentile-boundary', False, percentile, 'promise-boundary')
    yield from cases('02-gd-many/grad-vec',
        ('g =', 'order = [2, 0, 1]\nX1, y = X1[order], y[order]\ng ='),
        ('move-features-only', ('g =', 'X1 = X1[[2, 0, 1]]\ng =')))
    yield from cases('02-gd-many/one-step',
        ('g = 2 / n * X1.T @ (X1 @ w - y)',
         'g = np.mean([2 * (row @ w - actual) * row for row, actual in zip(X1, y)], axis=0)'),
        ('gradient-ascent', ('w - lr * g', 'w + lr * g')))
    decay = '02-gd-many/decay'
    first_batch = ('    t = 0', '    t = 1')
    yield from cases(decay,
        lambda s: s.replace('    t = 0', '    from itertools import count\n    batch_number = count()')
                   .replace('            lr =', '            t = next(batch_number)\n            lr =')
                   .replace('            t += 1\n', ''),
        ('first-batch-is-one', first_batch),
        ('restart-per-epoch', ('    t = 0\n    history = []\n    for _ in range(epochs):',
                               '    history = []\n    for _ in range(epochs):\n        t = 0')),
        ('rounded-range', 'jitter = {"const": round(max(last5_const) - min(last5_const), 3),\n'
                          '          "decay": round(max(last5_decay) - min(last5_decay), 3)}'))
    yield one(decay, 'first-batch-is-one-short-data', False, first_batch, 'short-deliveries')
    yield from cases('02b-optimizers/adam-step',
        lambda s: s.replace('m = b1 * m', 'moment = b1 * m').replace('s = b2 * s', 'squared = b2 * s')
                   .replace('m_hat = m /', 'm_hat = moment /').replace('s_hat = s /', 's_hat = squared /')
                   .replace('return w, m, s', 'return w, moment, squared'),
        ('return-adjusted-state', ('return w, m, s', 'return w, m_hat, s_hat')),
        ('round-moments', ('return w, m, s', 'return w, m.round(12), s.round(12)')),
        ('omit-epsilon', ('np.sqrt(s_hat) + eps', 'np.sqrt(s_hat)')))
    yield from cases('03-boosting/toy-boost',
        ('    stump = np.where(walk == 1, r[walk == 1].mean(), r[walk == 0].mean())',
         '    leaves = {group: r[walk == group].mean() for group in np.unique(walk)}\n'
         '    stump = np.array([leaves[group] for group in walk])'),
        ('reorder-target-without-courier', ('lr = 0.3', 'lr = 0.3\ny = y[[0, 2, 1, 3]]')),
        ('round-internal-forecast', ('f = f + lr * stump', 'f = (f + lr * stump).round(2)')),
        ('one-starting-number', ('history = [f.round(2).tolist()]', 'history = [float(f[0])]')),
        ('apply-to-initial-forecast', ('f = f + lr * stump', 'f = y.mean() + lr * stump')))
    early = '04-tuning/early-stop'
    yield from cases(early,
        ('best_n = int(np.argmin(val_curve)) + 1',
         'best_n, _ = min(enumerate(val_curve, start=1), key=lambda point: point[1])'),
        ('pick-from-test', ('mean_absolute_error(y_val, p) for p in gb.staged_predict(X_val)',
                            'mean_absolute_error(y_test, p) for p in gb.staged_predict(X_test)')),
        ('zero-based-best-tree', ('int(np.argmin(val_curve)) + 1', 'int(np.argmin(val_curve))')))
    yield from cases('05-project/split',
        ('return result.reindex(columns=schema, fill_value=0)',
         'return result.reindex(columns=sorted(schema), fill_value=0)'),
        ('actual-future-weather', ('s.loc[future, weather] = s.loc[future,\'date\'].dt.month.map(climate)',
                                   's.loc[future, weather] = s.loc[future, weather]')),
        ('outcome-as-feature', 'X["temp"]=s["revenue_k"]'),
        ('reverse-train-mask', 'tr = ~tr'))
    yield from cases('05-project/baselines',
        ('lag7 = pd.Series([last.loc[(r.shop_id,r.date.weekday())] for r in s.itertuples()], index=s.index)',
         'keys = pd.MultiIndex.from_arrays([s["shop_id"], s["date"].dt.weekday])\n'
         'lag7 = pd.Series(last.reindex(keys).to_numpy(), index=s.index)'),
        ('rolling-with-future-actuals', ('mae_lag7 =',
         'lag7 = s.groupby("shop_id")["revenue_k"].shift(7)\nmae_lag7 =')),
        ('forecast-row-order', ('mae_lag7 =', 'lag7 = pd.Series(lag7.iloc[::-1].to_numpy(), index=s.index)\nmae_lag7 =')),
        ('network-average', ('lag7 = pd.Series([last.loc[(r.shop_id,r.date.weekday())] for r in s.itertuples()], index=s.index)',
                             'lag7 = s["date"].dt.weekday.map(last.groupby(level=1).mean())')))
    compare = '05-project/compare'
    yield from cases(compare,
        ('np.sqrt(mean_squared_error(y[validation],vp))', 'np.sqrt(np.mean(np.square(y[validation] - vp)))'),
        ('mislabelled-models', 'table.index = table.index[::-1]'),
        ('choose-final-winner', 'best = table["rmse"].idxmin()'),
        ('july-weather-for-april', ("validation_X = prep(s, as_of='2025-04-01')", 'validation_X = X')),
        ('invent-fit-time', 'table["fit_s"] = 90.0\nnightly_ok = False'),
        ('time-another-estimator', substitute_fit))
    yield from cases('05-project/release-row',
        ('last = same_day.loc[same_day["date"].idxmax()]',
         'last = same_day.sort_values("date", ascending=False).iloc[0]'),
        ('include-release-day', ('< pd.Timestamp(as_of)', '<= pd.Timestamp(as_of)')),
        ('ignore-target-weekday', ('weekday = pd.Timestamp(target).weekday()', 'weekday = pd.Timestamp(as_of).weekday()')),
        ('constant-revenue', ('float(last["revenue_k"])', '69.6')))
    wrapper = '''class MeasuredModel:
    def __init__(self, base):
        self.base = base

    def fit(self, features, actual):
        self.base.fit(features, actual)
        return self

    def predict(self, features):
        return self.base.predict(features)

'''
    yield from cases('06-libraries/speed-table',
        lambda s: s.replace('models = {', wrapper + 'models = {', 1)
                   .replace('    fit_s = timed_fit', '    model = MeasuredModel(model)\n    fit_s = timed_fit', 1)
                   .replace('np.sqrt(mean_squared_error(y_te, pred))', 'np.sqrt(np.mean(np.square(y_te - pred)))', 1),
        ('mislabelled-models', 'table.index = table.index[::-1]'),
        ('invent-fit-time', 'table["fit_s"] = 0.01\nfastest_fit = table["fit_s"].idxmin()'),
        ('time-another-estimator', lambda s: substitute_fit('from sklearn.linear_model import LinearRegression\n' + s)),
        ('use-another-split', ('test_size=0.25, random_state=42', 'test_size=0.25, random_state=11')))


def fixture(name, path):
    import pandas as pd

    if name == 'short-deliveries':
        deliveries = pd.read_csv(path)
        selected = pd.concat([group.iloc[:37] for _, group in deliveries.groupby('courier')])
        selected.to_csv(path, index=False)
    if name == 'promise-boundary':
        rows = [(c, actual) for c, values in [('авто', [5] * 9 + [25]), ('вело', [8] * 9 + [28]),
                                              ('пеший', [10] * 9 + [30])]
                for actual in values]
        pd.DataFrame(rows, columns=['courier', 'actual_min']).to_csv(path, index=False)


def metadata(trial):
    return {key: value for key, value in trial.items() if key != 'code'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('export', type=Path)
    parser.add_argument('--prepare', action='store_true', help='emit submissions and exports as an unexecuted payload')
    args = parser.parse_args()
    current = records(args.export)
    trials = list(submissions(records(FROZEN)))
    if args.prepare:
        print(json.dumps({'current': {t['id']: current[t['id']] for t in trials}, 'trials': trials},
                         ensure_ascii=False))
        return 0

    os.environ.update(THREAD_LIMITS)
    sys.path.insert(0, str(ROOT / 'site/assets'))
    import harness
    import numpy as np
    import pandas as pd
    import sklearn

    print(json.dumps(dict(python=sys.version.split()[0], numpy=np.__version__, pandas=pd.__version__,
                          sklearn=sklearn.__version__, trials=len(trials), export=str(args.export)),
                     ensure_ascii=False), flush=True)
    stats = Counter()
    original_dir = Path.cwd()
    with tempfile.TemporaryDirectory(prefix='expert-') as folder:
        os.chdir(folder)
        try:
            for trial in trials:
                exported = current[trial['id']]
                for name in exported['files']:
                    shutil.copyfile(ROOT / 'site/data' / name, Path(folder) / name)
                    if trial['fixture'] and name == 'deliveries.csv':
                        fixture(trial['fixture'], Path(folder) / name)
                verdict = harness.run(trial['code'], exported['check'], exported['setup'], exported['display'])
                check = verdict['check'] or {}
                passed = bool(check.get('passed'))
                stats['matched' if passed == trial['expected'] else 'unexpected'] += 1
                print(json.dumps(metadata(trial) | dict(passed=passed, message=check.get('msg'),
                      error=verdict['error'], out=verdict['out']), ensure_ascii=False), flush=True)
        finally:
            os.chdir(original_dir)
    print(json.dumps(dict(stats)), flush=True)
    return int(bool(stats['unexpected']))


if __name__ == '__main__':
    raise SystemExit(main())
