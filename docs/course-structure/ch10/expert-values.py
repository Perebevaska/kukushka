"""Reproduce the chapter 10 calculations on the issued data."""

import argparse
import contextlib
import io
import json
import os
from pathlib import Path
import platform
import random
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = ROOT / 'site/data'
BASE = 'c42b0795'


def frozen_notebook(path):
    return json.loads(subprocess.check_output(['git', 'show', f'{BASE}:{path}'], cwd=ROOT))


def run_notebook(path):
    namespace = {}
    logfile = io.StringIO()
    for n, cell in enumerate(frozen_notebook(path)['cells']):
        if cell['cell_type'] == 'code':
            with contextlib.redirect_stdout(logfile):
                exec(compile(''.join(cell['source']), f'{path}:{n}', 'exec'), namespace)
    return namespace, logfile.getvalue()


def data_profile(table, keys, date=None):
    info = dict(rows=len(table), key=keys, extra_key_rows=int(table.duplicated(keys).sum()),
                repeated_full_rows=int(table.duplicated().sum()),
                nonzero_missing={str(k): int(v) for k, v in table.isna().sum().items() if v})
    if date:
        info['period'] = [str(table[date].min()), str(table[date].max())]
    return info


def rebuild_datasets():
    sys.path.insert(0, str(ROOT / 'tools'))
    import gen_data

    Path('regenerated').mkdir()
    gen_data.OUT = Path('regenerated')
    cases = [('deliveries.csv', gen_data.gen_chapter4, 4004),
             ('guests_churn.csv', gen_data.gen_chapter6, 6006),
             ('daily_sales.csv', gen_data.gen_chapter10, 10010)]
    results = {}
    with contextlib.redirect_stdout(io.StringIO()):
        for name, generator, seed in cases:
            generator(random.Random(seed))
            issued = (DATA / name).read_bytes()
            regenerated = (gen_data.OUT / name).read_bytes()
            results[name] = {'seed': seed, 'identical_bytes': regenerated == issued}
    return results


def execute(task):
    scope = {}
    with contextlib.redirect_stdout(io.StringIO()):
        exec(task['setup'], scope)
        exec(task['solution'], scope)
    return scope


def assess():
    import numpy as np
    import pandas as pd
    import sklearn
    from sklearn.base import clone
    from sklearn.ensemble import GradientBoostingRegressor
    from sklearn.metrics import mean_absolute_error
    from sklearn.model_selection import train_test_split

    d = pd.read_csv(DATA / 'deliveries.csv', parse_dates=['created'])
    filtered = d[d['actual_min'].between(1, 299)].copy()
    guests = pd.read_csv(DATA / 'guests_churn.csv')
    sales = pd.read_csv(DATA / 'daily_sales.csv', parse_dates=['date'])
    report = {
        'data_generation': rebuild_datasets(),
        'versions': dict(python=sys.version.split()[0], numpy=np.__version__, pandas=pd.__version__,
                         scikit_learn=sklearn.__version__, machine=platform.machine(), system=platform.system()),
        'deliveries': data_profile(d, ['delivery_id'], 'created') | dict(
            no_duration=int(d.actual_min.isna().sum()), below_one=int(d.actual_min.lt(1).sum()),
            at_least_300=int(d.actual_min.ge(300).sum()), kept=len(filtered)),
        'guests': data_profile(guests, ['guest_id']) | dict(
            snapshot='2026-10-01', label_window=['2026-10-01', '2026-11-30'],
            churned=int(guests.churned.sum())),
        'sales': data_profile(sales, ['shop_id', 'date'], 'date') | dict(
            observed_shops=int(sales.shop_id.nunique()), observed_days=int(sales.date.nunique()),
            revenue_range=[float(sales.revenue_k.min()), float(sales.revenue_k.max())]),
    }
    exported = json.loads((HERE / 'before-export.json').read_text())
    tasks = {(r['lesson'].removeprefix('ch10/'), r['id']): r
             for r in exported if r['kind'] == 'task'}

    stop = execute(tasks['01-gradient', 'stop-rule'])
    stop_context = {'steps': stop['steps'], 'weights': stop['w_found'], 'tiny': stop['stop_diagnostics']}
    for eta in [0.001, 0.1, 1e-12]:
        next_w = -eta * stop['grad'](0.)
        stop_context[f'one_step_{eta}'] = [next_w, stop['loss'](next_w)]
    stop_context['exact_w'] = float(stop['km'] @ stop['minutes'] / (stop['km'] @ stop['km']))
    stop_context['mse_at_zero'] = float(stop['loss'](0.))
    report['stop'] = stop_context

    promise = execute(tasks['01b-numeric', 'promise-time'])
    report['promise'] = {key: promise.get(key) for key in ['promise', 'late_at_promise', 'q90', 'slowest']}
    report['promise']['fractions'] = {}
    for kind, group in filtered.groupby('courier'):
        minute = promise['promise'][kind]
        report['promise']['fractions'][kind] = [len(group), int(group.actual_min.gt(minute - 1).sum()),
                                                int(group.actual_min.gt(minute).sum())]

    report['matrix'] = {}
    for name in ['grad-vec', 'one-step']:
        ns = execute(tasks['02-gd-many', name])
        report['matrix'][name] = {
            field: np.asarray(ns[field]).tolist()
            for field in ['g', 'direction', 'w_new', 'mse_before', 'mse_after'] if field in ns}
    two_X = np.array([[1., 1.], [1., 2.]])
    two_y, start_w = np.array([3., 5.]), np.zeros(2)
    per_row = 2 * (two_X @ start_w - two_y)[:, None] * two_X
    report['matrix']['two_rows'] = {'contributions': per_row.tolist(), 'gradient': per_row.mean(axis=0).tolist()}

    decay = execute(tasks['02-gd-many', 'decay'])
    report['decay'] = {field: decay[field] for field in ('last5_const', 'last5_decay', 'jitter')}
    report['decay']['batches_per_epoch'] = (len(filtered) + 31) // 32
    report['decay']['last_batch_rows'] = len(filtered) % 32 or 32

    adam = execute(tasks['02b-optimizers', 'adam-step'])
    report['adam'] = {field: np.asarray(adam[field]).tolist() for field in ['history', 'first_step', 'raw_first']}
    adam_step = adam['adam_step']
    first = adam_step(np.array([3.]), np.array([-2.]), np.zeros(1), np.zeros(1), 1,
                      lr=0.2, b1=0.5, b2=0.5, eps=1e-8)
    report['adam']['first_with_grad_negative'] = [v.tolist() for v in first]
    for g2 in [-2., 2.]:
        report['adam'][f'second_grad_{g2}'] = [v.tolist() for v in
            adam_step(first[0], np.array([g2]), first[1], first[2], 2,
                      lr=0.2, b1=0.5, b2=0.5, eps=1e-8)]

    toy = execute(tasks['03-boosting', 'toy-boost'])
    report['toy_boost'] = {'history': toy['history'], 'gap': toy['gap_left']}
    train, first_eta = np.array([20., 24., 38., 42.]), 0.3
    previous = np.mean(train)
    average_residual = np.repeat([np.mean(train[:2] - previous), np.mean(train[2:] - previous)], 2)
    report['toy_boost']['first_prediction_halved_eta'] = (previous + first_eta / 2 * average_residual).tolist()

    early = execute(tasks['04-tuning', 'early-stop'])
    y_validation = early['y_val']
    X_validation, X_test, y_test = early['X_val'], early['X_test'], early['y_test']
    staged_validation = list(early['gb'].staged_predict(X_validation))
    staged_test = list(early['gb'].staged_predict(X_test))
    test_perturbed = staged_test[0].copy()
    tree = lambda y, curves: int(np.argmin([mean_absolute_error(y, p) for p in curves])) + 1
    official = GradientBoostingRegressor(n_estimators=2000, learning_rate=.1, max_depth=3,
                n_iter_no_change=20, validation_fraction=.15, random_state=0).fit(early['X_train'], early['y_train'])
    X_fit_teaching, X_val_teaching, y_fit_teaching, y_val_teaching = train_test_split(
        early['X_train'], early['y_train'], test_size=.15, random_state=0)
    full_teaching = GradientBoostingRegressor(n_estimators=200, learning_rate=.1, max_depth=3,
                     random_state=0).fit(X_fit_teaching, y_fit_teaching)
    calendar_curve = [np.mean((y_val_teaching - p)**2) for p in full_teaching.staged_predict(X_val_teaching)]
    report['early_stop'] = dict(best_n=tree(y_validation, staged_validation),
        teaching_n=int(official.n_estimators_), teaching_val_size=len(y_val_teaching),
        teaching_best_validation_mse_tree=int(np.argmin(calendar_curve))+1,
        teaching_mae=mean_absolute_error(y_test, official.predict(X_test)),
        fit_rows=len(early['X_fit']), validation_rows=len(y_validation), test_rows=len(X_test),
        test_mae=float(early['test_mae']), select_test_tree=tree(y_test, staged_test),
        best_n_after_test_label_change=tree(y_validation, staged_validation),
        changed_test_mae=mean_absolute_error(test_perturbed, early['final'].predict(X_test)),
        choose_mutated_test_tree=tree(test_perturbed, staged_test))

    baselines = execute(tasks['05-project', 'baselines'])
    report['apr_baselines'] = {key: baselines[key] for key in ['mae_lag7', 'mae_lin', 'lin_better']}
    compare = execute(tasks['05-project', 'compare'])
    release_fn = execute(tasks['05-project', 'release-row'])['baseline_at']
    X0, tr0, y0 = compare['X'].copy(), compare['tr'].copy(), compare['y'].copy()
    report['compare'] = compare['table'][['rmse', 'mae', 'val_rmse']].to_dict(orient='index')
    report['best'] = compare['best']
    report['chronology'] = {}
    for name, mask in [('april_fit', sales.date.lt('2025-04-01')),
                       ('april_validation', sales.date.between('2025-04-01', '2025-07-01', inclusive='left')),
                       ('july_final_evaluation', sales.date.ge('2025-07-01'))]:
        report['chronology'][name] = {'rows': int(mask.sum()), 'period': [str(sales.date[mask].min().date()),
                                                                       str(sales.date[mask].max().date())]}

    model = compare['models'][compare['best']]
    for release, beginning, end in [('2025-07-01', '2025-07-01', '2025-12-31'),
                                    ('2025-08-01', '2025-08-08', '2025-08-31')]:
        requests = sales[sales.date.between(beginning, end)].sort_values(['shop_id', 'date']).copy()
        historical = sales.loc[sales.date.lt(release)].copy()
        request_x = compare['prep'](requests, as_of=release)
        known_x = compare['prep'](historical, as_of=release)
        forecast = clone(model).fit(known_x, historical.revenue_k).predict(request_x)
        baseline = [release_fn(historical, release, t.date, t.shop_id)[1] for t in requests.itertuples()]
        ahead = sales.date.ge(release)
        revision = sales.copy()
        revision.loc[ahead, ['revenue_k', 'temp']] += 1000
        revision.loc[ahead, 'rain'] = 1 - revision.loc[ahead, 'rain']
        revision.to_csv('daily_sales.csv', index=False)
        revised_rows = revision.loc[requests.index]
        revised_history = revision.loc[historical.index]
        revised_x = compare['prep'](revised_rows, as_of=release)
        revised_known_x = compare['prep'](revised_history, as_of=release)
        revised_forecast = clone(model).fit(revised_known_x, revised_history.revenue_k).predict(revised_x)
        revised_baseline = [release_fn(revision, release, t.date, t.shop_id)[1] for t in requests.itertuples()]
        pd.testing.assert_frame_equal(revised_x, request_x)
        np.testing.assert_array_equal(revised_forecast, forecast)
        np.testing.assert_array_equal(revised_baseline, baseline)
        report[f'release_{release}'] = {
            'days': [beginning, end], 'rows': len(requests),
            'last_known_date': str(historical.date.max().date()),
            'calendar_mae': mean_absolute_error(requests.revenue_k, baseline),
            'hgb_mae': mean_absolute_error(requests.revenue_k, forecast),
            'after_replacing_future_sales_temp_rain': 'unchanged',
        }
        shutil.copyfile(DATA / 'daily_sales.csv', 'daily_sales.csv')
    assert X0.shape[0] == len(y0) and tr0.sum() == 3282
    source_date, reference = release_fn(sales, '2025-08-01', '2025-08-08', 'PRM-1')
    report['release_anchor'] = {'source': str(source_date.date()), 'revenue_k': reference}

    report['speed_table'] = []
    for _ in range(2):
        speed = execute(tasks['06-libraries', 'speed-table'])
        report['speed_table'].append({'train_rows': len(speed['X_tr']),
            'test_rows': len(speed['X_te']), 'table': speed['table'].to_dict(orient='index'),
            'best': speed['best'], 'fastest_fit': speed['fastest_fit']})
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native-notebooks', action='store_true',
                        help='run the source notebook cells with CatBoost and LightGBM installed')
    args = parser.parse_args()
    saved = Path.cwd()
    with tempfile.TemporaryDirectory(prefix='expert-values-') as folder:
        os.chdir(folder)
        try:
            for name in ('daily_sales.csv', 'deliveries.csv', 'guests_churn.csv'):
                shutil.copyfile(DATA / name, Path(folder) / name)
            if args.native_notebooks:
                Path('data').mkdir()
                shutil.copyfile(DATA / 'daily_sales.csv', 'data/daily_sales.csv')
                project, project_stdout = run_notebook('site/notebooks/ch10-project-template.ipynb')
                path = 'site/notebooks/extra/ch10-catboost-lightgbm.ipynb'
                runs = []
                for _ in range(2):
                    extra, extra_stdout = run_notebook(path)
                    runs.append({'table': extra['table'].to_dict(orient='index'), 'stdout': extra_stdout})
                report = {'project': {'stdout': project_stdout, 'rows': len(project['sales'])},
                          'comparison': runs}
            else:
                report = assess()
            print(json.dumps(report, ensure_ascii=False, indent=2))
        finally:
            os.chdir(saved)


if __name__ == '__main__':
    main()
