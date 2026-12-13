"""Evaluate frozen phase-A submissions against a chapter 9 export."""
import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FROZEN = HERE / 'before-export.json'


def tasks(path):
    return {t['lesson'].removeprefix('ch09/') + '/' + t['id']: t
            for t in json.loads(path.read_text())
            if t['lesson'].startswith('ch09/') and 'solution' in t}


def replace(source, old, new):
    if old not in source:
        raise ValueError(f'The frozen answer has no fragment {old!r}')
    return source.replace(old, new, 1)


def trials_for(frozen):
    trials = []

    def add(task, alternative, *errors):
        source = frozen[task]['solution']
        for label, update, expected in (
                ('author', None, True), ('alternative', alternative, True),
                *[(label, update, False) for label, update in errors]):
            if update is None:
                code = source
            elif isinstance(update, tuple):
                code = replace(source, *update)
            elif callable(update):
                code = update(source)
            else:
                code = source + '\n' + update
            trials.append(dict(id=task, case=label, expected=expected, code=code))

    add('01-vectors/neighbors-scale',
        ('''    d = np.linalg.norm(A - A[i], axis=1)
    d[i] = np.inf
    return [int(j) for j in np.argsort(d, kind="stable")[:k]]''', '''    candidates = [j for j in range(len(A)) if j != i]
    sq = np.square(A - A[i]).sum(axis=1)
    return sorted(candidates, key=lambda j: (sq[j], -j))[:k]'''),
        ('drop-first', ('''    d[i] = np.inf
    return [int(j) for j in np.argsort(d, kind="stable")[:k]]''',
                        '''    return np.argsort(d, kind="stable")[1:k+1].tolist()''')),
        ('drop-all-zeroes', ('''    d[i] = np.inf''', '''    d[d == 0] = np.inf''')))
    add('02-matrices/gram', ('G = X.T @ X', 'G = np.einsum("ij,ik->jk", X, X)'),
        ('divide-by-n', ('/ (n - 1)', '/ n')),
        ('population-covariance', lambda s: s.replace('/ (n - 1)', '/ n').replace('rowvar=False)', 'rowvar=False, ddof=0)')))
    add('02b-vectorize/best-of', ('''    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        f()
        times.append(time.perf_counter() - t0)
    return min(times)''', '''    def elapsed():
        start = time.perf_counter()
        f()
        return time.perf_counter() - start
    return min([elapsed() for _ in range(repeats)])'''),
        ('mean-time', ('return min(times)', 'return sum(times) / len(times)')))
    add('02b-vectorize/apply-col', ('''    return np.where(d["amount"] > 1500, 0,
                    np.where(d["items"] >= 4, 60, 15 * d["items"]))''',
                                   '''    allowed = 15 * np.minimum(d["items"], 4)
    return np.where(d["amount"] <= 1500, allowed, 0)'''),
        ('boundary-is-free', ('d["amount"] > 1500', 'd["amount"] >= 1500')))
    add('02b-vectorize/nearest-shop',
        ('D = np.column_stack([np.abs(orders - s).sum(axis=1) for s in shops])',
         'D = np.abs(orders[:, None, :] - shops[None, :, :]).sum(axis=2)'),
        ('use-euclidean', ('np.abs(orders - s).sum(axis=1)', 'np.linalg.norm(orders - s, axis=1)')),
        ('last-tie-wins', ('return D.argmin(axis=1)', 'return len(shops) - 1 - D[:, ::-1].argmin(axis=1)')),
        ('loop-over-orders', ('''    D = np.column_stack([np.abs(orders - s).sum(axis=1) for s in shops])   # 30 000 × 6
    return D.argmin(axis=1)''', '''    return np.array([np.abs(shops - orders[i]).sum(axis=1).argmin()
                     for i in range(len(orders))])''')))
    add('03-normal-equation/rank', lambda s: s.replace('np.linalg.matrix_rank', 'svd_rank').replace(
        'rank_full, cols_full', '''def svd_rank(A):
    singular = np.linalg.svd(A, compute_uv=False)
    return int(np.count_nonzero(singular > np.finfo(float).eps * max(A.shape) * singular[0]))
rank_full, cols_full''', 1),
        ('count-nonzero-columns', ('np.linalg.matrix_rank(full)', 'np.count_nonzero(np.linalg.norm(full, axis=0))')))
    add('03-normal-equation/many-solutions', ('np.linalg.lstsq(full, y, rcond=None)[0]', 'np.linalg.pinv(full) @ y'),
        ('non-optimal-pair', ('np.linalg.lstsq(full, y, rcond=None)[0]', 'np.zeros(full.shape[1])')))
    add('03-normal-equation/gd-preview', ('return np.linalg.solve(X1.T @ X1, X1.T @ y)',
                                         'return np.linalg.solve(np.einsum("ni,nj->ij", X1, X1), np.einsum("ni,n->i", X1, y))'),
        ('round-metres-weight-early', ('1000 * w_noisy[4]', '1000 * round(w_noisy[4], 2)')),
        ('omit-weight', 'w_noisy = w_noisy[:-1]'))
    add('03b-own-model/my-class', ('np.linalg.lstsq(X1, np.asarray(y, dtype=float), rcond=None)[0]',
                                  'np.linalg.pinv(X1) @ np.asarray(y, dtype=float)'),
        ('normal-equations', ('np.linalg.lstsq(X1, np.asarray(y, dtype=float), rcond=None)[0]',
                              'np.linalg.solve(X1.T @ X1, X1.T @ np.asarray(y, dtype=float))')))
    add('03b-own-model/group-mean', ('''        y = pd.Series(np.asarray(y, dtype=float), index=X.index)
        self.means_ = y.groupby(X["courier"]).mean()''', '''        paired = pd.DataFrame({"courier": X["courier"].to_numpy(), "minutes": np.asarray(y, dtype=float)})
        self.means_ = paired.groupby("courier")["minutes"].mean()'''),
        ('fit-before-split', ('''cv_courier = -cross_val_score(CourierMean(), Xc, y, cv=5, scoring="neg_mean_absolute_error")''',
                              '''from sklearn.model_selection import KFold
all_rows = CourierMean().fit(Xc, y)
cv_courier = np.array([np.abs(all_rows.predict(Xc.iloc[te]) - y.iloc[te].to_numpy()).mean()
                       for _, te in KFold(5).split(Xc)])''')))
    add('03b-own-model/class-cv', ('np.linalg.lstsq(X1, np.asarray(y, dtype=float), rcond=None)[0]',
                                  'np.linalg.pinv(X1) @ np.asarray(y, dtype=float)'),
        ('missing-scaler', 'pipe = make_pipeline(MyLinearRegression()).fit(X, y)'))
    add('04-transform/same-quality', lambda s: s.replace('LinearRegression()', 'LinearRegression(fit_intercept=True)').replace(
        'round(r2_score(y, pred_x), 4)', 'round(model_x.score(X, y), 4)').replace(
        'round(r2_score(y, pred_p), 4)', 'round(model_p.score(Xp, y), 4)'),
        ('second-fit-on-original', ('model_p = LinearRegression().fit(Xp, y)', 'model_p = LinearRegression().fit(X, y)')),
        ('misaligned-predictions', 'pred_p = pred_p[::-1]'))
    add('04-transform/weights', ('np.linalg.inv(P) @ w', 'np.linalg.solve(P, w)'),
        ('invert-direction', ('np.linalg.inv(P) @ w', 'P @ w')))
    add('04-transform/attack', lambda s: '''import numpy as np

def copied_fields(names, P):
    matrix = np.asarray(P)
    unit = np.eye(len(names), dtype=int)
    exact = (matrix.T[:, None, :] == unit[None, :, :]).all(axis=2).any(axis=0)
    return [name for name, present in zip(names, exact) if present]
''',
        ('compare-rows', ('for column in P.T', 'for column in P')),
        ('treat-rescale-as-copy', ('np.array_equal(column, unit)', 'np.array_equal(np.abs(column) > 0, unit > 0)')))
    add('05-project/hidden-quality', ('return bool(abs(hidden - base) <= tol)',
                                      'from math import isclose\n    return isclose(base, hidden, rel_tol=0, abs_tol=tol)'),
        ('round-inside', ('abs(hidden - base)', 'abs(round(hidden, 4) - round(base, 4))')),
        ('exclude-boundary', ('<= tol', '< tol')),
        ('second-fit-on-original', ('fit(X_train @ P, y_train)', 'fit(X_train, y_train)')),
        ('round-before-call', ('same = quality_equal(r2_base, r2_full)',
                               'same = quality_equal(round(r2_base, 4), round(r2_full, 4))')))
    add('05-project/weights', ('np.linalg.inv(P) @ w', 'np.linalg.solve(P, w)'),
        ('wrong-prediction-space', ('m2.predict(X_test @ P)', 'm2.predict(X_test)')),
        ('wrong-row-alignment', ('m2.predict(X_test @ P)', 'm2.predict((X_test @ P)[::-1])')))
    add('05-project/new-member', ('new = np.array([[1, 34, 95, 3]])',
                                 '''profile = {"income_k": 95, "gender": 1, "family_size": 3, "age": 34}
new = np.array([[profile[c] for c in ["gender", "age", "income_k", "family_size"]]])'''),
        ('swap-age-income', ('m_hidden.predict(new @ P)', 'm_hidden.predict(new[:, [0, 2, 1, 3]] @ P)')))
    add('05-project/bad-key', lambda s: s.replace('bad = P.copy()\nbad[:, 3] = bad[:, 0] + bad[:, 1]',
                                                  'bad = np.column_stack([P[:, :3], P[:, 0] + P[:, 1]])').replace(
        'r2_bad = round(r2_score(y_test, LinearRegression().fit(X_train @ bad, y_train).predict(X_test @ bad)), 4)\nloss = round(r2_base - r2_bad, 4)',
        'raw_bad = LinearRegression().fit(X_train @ bad, y_train).score(X_test @ bad, y_test)\nr2_bad = round(raw_bad, 4)\nloss = round(r2_base - raw_bad, 4)'),
        ('full-rank-fit', lambda s: s.replace('X_train @ bad', 'X_train @ P').replace('X_test @ bad', 'X_test @ P')),
        ('subtract-rounded-r2', 'loss = round(round(r2_base, 4) - r2_bad, 4)'))
    add('05-project/tree-hidden', lambda s: s.replace('r2_score(y_test, t_open.predict(X_test))', 't_open.score(X_test, y_test)').replace(
        'r2_score(y_test, t_hid.predict(X_test @ P))', 't_hid.score(X_test @ P, y_test)').replace('pd.DataFrame(rows).T', 'pd.DataFrame.from_dict(rows, orient="index").iloc[::-1]'),
        ('wrong-depth-label', 'trees.index = trees.index[::-1]'))
    add('05-project/attack', lambda s: '''def check_package(actual, allowed):
    received = set(actual)
    agreed = set(allowed)
    missing = sorted(name for name in agreed if name not in received)
    extra = sorted(name for name in received if name not in agreed)
    return missing, extra
''', ('compare-only-basenames', lambda s: '''from pathlib import PurePosixPath

def check_package(actual, allowed):
    received = {PurePosixPath(name).name for name in actual}
    agreed = {PurePosixPath(name).name for name in allowed}
    return sorted(agreed - received), sorted(received - agreed)
'''))
    return trials


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('export', type=Path)
    parser.add_argument('--prepare', action='store_true', help='write the Pyodide input payload')
    args = parser.parse_args()
    trials = trials_for(tasks(FROZEN))
    exported = tasks(args.export)
    current = {key: exported[key] for key in dict.fromkeys(t['id'] for t in trials)}
    if args.prepare:
        print(json.dumps({'current': current, 'trials': trials}, ensure_ascii=False))
        return

    os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1')
    sys.path.insert(0, str(ROOT / 'site/assets'))
    import harness
    import numpy
    import pandas
    import sklearn
    print(json.dumps({'python': sys.version.split()[0], 'numpy': numpy.__version__,
                      'pandas': pandas.__version__, 'sklearn': sklearn.__version__,
                      'trials': len(trials)}))
    names = {name for t in current.values() for name in t['files']}
    with tempfile.TemporaryDirectory(prefix='expert-') as directory:
        os.chdir(directory)
        try:
            for name in names:
                shutil.copyfile(ROOT / 'site/data' / name, Path(directory) / name)
            for trial in trials:
                t = current[trial['id']]
                result = harness.run(trial['code'], t['check'], t['setup'], t['display'])
                print(json.dumps({key: value for key, value in trial.items() if key != 'code'} | {
                    'passed': bool((result['check'] or {}).get('passed')),
                    'message': (result['check'] or {}).get('msg'),
                    'error': result['error'], 'out': result['out'],
                }, ensure_ascii=False), flush=True)
        finally:
            os.chdir(ROOT)


if __name__ == '__main__':
    main()
