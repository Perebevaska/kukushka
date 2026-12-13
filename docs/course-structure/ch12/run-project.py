"""После просмотра кода запустить из корня проекта в учебной среде Python."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import nbformat
from nbclient import NotebookClient
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[2] / 'site'
STUDENT = HERE / 'student'
PROJECT = STUDENT / 'project'
ORDERS = SITE / 'data/app_orders.csv'
ISSUE = pd.Timestamp('2026-07-31 20:00')
H = pd.Timedelta(hours=1)


def chronology():
    records = [json.loads(row) for row in (STUDENT / 'chronology.jsonl').read_text().splitlines()]
    steps = [('rule', 'rule.md'), ('day', 'day.csv'), ('day', 'day.py'),
             ('transfer', 'issued.md'), ('transfer', 'issued.py'), ('transfer', 'issued.csv'),
             ('truth', 'transfer.md'), ('open', 'open.md')]
    assert [(r['stage'], r['file']) for r in records] == steps
    for r in records:
        assert hashlib.sha256((STUDENT / r['file']).read_bytes()).hexdigest() == r['sha256']
    print('Зафиксированные материалы', len(records))


def read(path):
    s = pd.read_csv(path, parse_dates=['datetime'], index_col='datetime').orders
    assert s.index.is_unique
    return s.sort_index()


def check(path, expected):
    dates = ['datetime'] + (['issued_at'] if 'issued_at' in expected else [])
    df = pd.read_csv(path, parse_dates=dates, index_col='datetime')
    assert set(df) == set(expected)
    pd.testing.assert_frame_equal(df[expected.columns], expected, check_names=False,
                                  check_dtype=False, check_freq=False, atol=1e-8, rtol=0)


def staff(values):
    return np.maximum(1, np.ceil(values / 6)).where(values.index.hour.isin(range(7, 23)), 0)


def weeks(past, grid):
    return pd.DataFrame({k: past.reindex(grid - k * 168 * H).to_numpy()
                         for k in range(1, 5)}, index=grid)


def plan(past, transfer):
    grid = pd.date_range('2026-09-01' if transfer else '2026-08-01', periods=24, freq='h')
    samples = weeks(past, grid)
    m = samples.mean(axis=1)
    if transfer:
        return pd.DataFrame(dict(week=samples[1], mean4w=m, n_weeks=samples.count(axis=1),
                                 staff_week=staff(samples[1]), staff_mean4w=staff(m)))
    return pd.DataFrame(dict(mean4w=m, staff=staff(m), y=np.nan))


def scripts(past, transfer):
    stem = 'issued' if transfer else 'day'
    expected = plan(past, transfer)
    check(STUDENT / (stem + '.csv'), expected)
    changed = past.copy()
    changed.loc['2026-08-25 16:00' if transfer else '2026-07-25 16:00'] += 28
    assert not plan(changed, transfer).equals(expected)
    for data in (past, past.sample(frac=1, random_state=17), changed.sample(frac=1, random_state=23)):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            data.to_csv(folder / 'history.csv', date_format='%Y-%m-%d %H:%M')
            shutil.copyfile(STUDENT / (stem + '.py'), folder / 'plan.py')
            subprocess.run([sys.executable, '-B', 'plan.py', 'history.csv', 'out.csv'],
                           cwd=folder, check=True, timeout=60)
            check(folder / 'out.csv', plan(data, transfer))
    print(stem, '24 строки, сохранённый план, два порядка строк и новый спрос')
    return expected


def other_day():
    history = read(HERE / 'history.csv')
    assert history.index[-1] == pd.Timestamp('2026-08-31 18:00')
    df = scripts(history, True)
    assert (df.n_weeks == 3).sum() == 1 and df.n_weeks.iloc[20] == 3
    assert history.loc['2026-08-11 12:00'] == 0
    y = read(HERE / 'facts.csv')
    assert y.index.equals(df.index)
    y = y.between_time('07:00', '22:00')
    assert len(y) == 16 and list(staff(y).iloc[:2]) == [1, 2]
    for k in ('week', 'mean4w'):
        wape = (df.loc[y.index, k] - y).abs().sum() / y.sum()
        delta = df.loc[y.index, 'staff_' + k] - staff(y)
        short, extra = -delta.clip(upper=0).sum(), delta.clip(lower=0).sum()
        print(k, 'WAPE, дефицит, избыток, 1/1, 4/1', wape, short, extra,
              short + extra, 4 * short + extra)


def features(past, grid, lag):
    def back(n):
        return past.reindex(grid - n * H).to_numpy()
    promo = grid.strftime('%m-%d').isin(['04-17', '05-22', '06-19', '07-24', '08-21'])
    return pd.DataFrame(dict(hour=grid.hour, dow=grid.dayofweek,
        weekend=(grid.dayofweek >= 5).astype(int),
        promo=(promo & grid.hour.isin(range(10, 21))).astype(int),
        lag_48=back(48), lag_168=back(168),
        roll=np.mean([back(i) for i in range(lag, lag + 24)], axis=0),
        mean4w=weeks(past, grid).mean(axis=1)), index=grid)


def forecasts(y, start, template):
    past = y[y.index < start]
    lag = int((pd.Timestamp('2026-08-01 23:00') - past.index[-1]) / H)
    train = features(past, past.index, lag).dropna()
    assert len(train) == 3500 - int((ISSUE - start) / H)
    models = {}
    for key, params in [('model', {}), ('q80', dict(loss='quantile', quantile=.8))]:
        if template and key == 'q80':
            continue
        model = HistGradientBoostingRegressor(random_state=0, learning_rate=.05,
                                              max_depth=3, **params)
        models[key] = model.fit(train, past.loc[train.index])
    batches = []
    for t in pd.date_range(start, periods=1 if template else 31):
        grid = pd.date_range(t.normalize() + 24 * H, periods=24, freq='h')
        x = features(y[y.index < t], grid, lag)
        assert x.notna().all().all()
        batch = pd.DataFrame(dict(issued_at=t, mean4w=x.mean4w, y=np.nan))
        for key, estimator in models.items():
            batch[key] = estimator.predict(x).clip(0)
        batches.append(batch)
    df = pd.concat(batches)
    if template:
        return df
    assert df.index.equals(pd.date_range('2026-08-01', periods=744, freq='h'))
    df['y'] = y.loc[df.index]
    assert len(df.between_time('07:00', '22:00')) == 496
    for source, name in [('mean4w', 'base'), ('model', 'model'), ('q80', 'q80')]:
        df['staff_' + name] = staff(df[source])
        e = df['staff_' + name] - staff(df.y)
        shortage, extra = -e.clip(upper=0).sum(), e.clip(lower=0).sum()
        print(source, 'RMSE, стоимость 3/1 и 1/1', ((df[source] - df.y)**2).mean()**.5,
              3 * shortage + extra, shortage + extra)
    return df


def notebook(y, template=False, early=False, save=False):
    first = ISSUE - H if early else ISSUE
    expected = forecasts(y, first, template)
    source = SITE / 'notebooks/ch12-project-template.ipynb' if template else PROJECT / 'project.ipynb'
    output = 'release-2026-08-01.csv' if template else 'august.csv'
    if not template:
        check(PROJECT / output, expected)
    with tempfile.TemporaryDirectory() as name:
        root = Path(name)
        for key in ('MPLCONFIGDIR', 'IPYTHONDIR', 'JUPYTER_CONFIG_DIR', 'JUPYTER_RUNTIME_DIR',
                    'JUPYTER_DATA_DIR'):
            os.environ[key] = str(root / key)
        work = root / 'work'
        (work / 'data').mkdir(parents=True)
        shutil.copy(ORDERS, work / 'data')
        nb = nbformat.read(source, 4)
        for c in nb.cells:
            if c.cell_type == 'code':
                c.outputs = []
                c.execution_count = None
                if early:
                    c.source = c.source.replace('2026-07-31 20:00', '2026-07-31 19:00')
        path = work / source.name
        nbformat.write(nb, path)
        NotebookClient(nb, kernel_name='python3', timeout=240).execute(cwd=str(work))
        nbformat.validate(nb)
        check(work / output, expected)
        if not template:
            issued = expected[['issued_at', 'mean4w', 'model', 'q80']].assign(y=np.nan)
            check(work / 'release-2026-08-01.csv', issued.iloc[:24])
            check(work / 'august-issued.csv', issued)
        for cell in nb.cells:
            for out in cell.get('outputs', []):
                if out.output_type == 'stream':
                    out.text = out.text.replace(str(work.resolve()) + '/', '')
                    out.text = out.text.replace(str(work) + '/', '')
        nbformat.write(nb, path)
        if not template:
            subprocess.run([sys.executable, str(SITE / 'notebooks/check_notebook.py'),
                            path.name, '--timeout', '240'], cwd=work, check=True, timeout=600)
            check(work / output, expected)
            if save:
                shutil.copyfile(path, source)
        print(source.name, first, 'совпало строк', len(expected),
              'исполнено ячеек', sum(c.cell_type == 'code' and c.execution_count is not None
                                    for c in nb.cells))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--template', action='store_true', help='Проверить два часа выпуска в шаблоне')
    mode.add_argument('--save', action='store_true', help='Записать выводы проверенного проекта')
    mode.add_argument('--save-project', action='store_true',
                      help='До выдачи переноса проверить только блокнот и сохранить выводы')
    args = parser.parse_args()
    orders = read(ORDERS)
    if args.template:
        for earlier in (False, True):
            notebook(orders, template=True, early=earlier)
    elif args.save_project:
        notebook(orders, save=True)
    else:
        chronology()
        scripts(orders[orders.index < ISSUE], False)
        other_day()
        notebook(orders, save=args.save)
        chronology()
