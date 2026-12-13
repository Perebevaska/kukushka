"""Воспроизведение проверенного комплекта главы 10. Из корня репозитория."""
import argparse
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import random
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
ROOT = HERE.parents[2]
STUDENT = HERE / 'student'
PROJECT = STUDENT / 'project'
SALES = ROOT / 'site/data/daily_sales.csv'
KEY = ['date', 'shop_id']
REQUEST = KEY + ['city', 'format', 'holiday', 'promo']
PREDICTIONS = ['pred_k', 'weekly_k']
JULY = '2025-07-01'
END = '2026-01-01'
TOL = 1e-8


def chronology():
    rows = [json.loads(line) for line in (STUDENT / 'chronology.jsonl').read_text().splitlines()]
    names = ['design.md', 'selection.md', 'project/plan.csv', 'transfer-plan.md', 'august.csv', 'open.md']
    assert [r['file'] for r in rows] == names[:len(rows)]
    assert len(rows) in (5, 6)
    for row in rows:
        digest = hashlib.sha256((STUDENT / row['file']).read_bytes()).hexdigest()
        assert digest == row['sha256'], row['file']
    print('Проверены зафиксированные файлы', len(rows))


def keyed(frame):
    assert not frame[KEY].isna().any().any()
    assert not frame.duplicated(KEY).any()
    return frame.set_index(KEY).sort_index()


def reference(sales, start, end):
    """Зафиксированный на валидации рецепт HGB. Факты горизонта отделены от календаря."""
    frame = sales.sort_values(['shop_id', 'date'])
    history = frame.loc[frame.date < start].copy()
    future = frame.loc[(frame.date >= start) & (frame.date < end), REQUEST].copy()
    for part in history, future:
        part['weekday'] = part.date.dt.weekday
        part['month'] = part.date.dt.month
        part['weekend'] = (part.weekday >= 5).astype(int)
        part['day_n'] = (part.date - pd.Timestamp('2024-01-01')).dt.days
    for field in ['temp', 'rain']:
        future[field] = future.month.map(history.groupby('month')[field].mean())
    lookup = history.groupby(['shop_id', 'weekday']).revenue_k.last()
    future['weekly_k'] = [lookup.loc[key] for key in zip(future.shop_id, future.weekday)]
    fields = ['temp', 'rain', 'holiday', 'promo', 'weekday', 'month', 'weekend', 'day_n', 'shop_id', 'format']
    train = pd.get_dummies(history[fields], dtype=int)
    query = pd.get_dummies(future[fields], dtype=int).reindex(columns=train.columns, fill_value=0)
    model = HistGradientBoostingRegressor(random_state=0).fit(train, history.revenue_k)
    future['pred_k'] = model.predict(query)
    return keyed(future)[PREDICTIONS]


def compare(path, start, expected):
    frame = pd.read_csv(path, parse_dates=['date', 'as_of'])
    assert set(frame) == set(KEY + PREDICTIONS + ['as_of'])
    assert (frame.as_of == pd.Timestamp(start)).all()
    got = keyed(frame)[PREDICTIONS]
    pd.testing.assert_index_equal(got.index, expected.index)
    assert np.isfinite(got).all().all()
    np.testing.assert_allclose(got, expected, rtol=0, atol=TOL)
    return got


def report(sales, start, end, plan):
    actual = keyed(sales.loc[(sales.date >= start) & (sales.date < end)]).revenue_k
    pd.testing.assert_index_equal(plan.index, actual.index)
    error = plan.sub(actual, axis=0)
    assert error.notna().all().all()
    print(start, end, len(plan), 'MAE', error.abs().mean().round(8).to_dict(),
          'RMSE', np.sqrt((error**2).mean()).round(8).to_dict())


def call(folder, *args):
    result = subprocess.run([sys.executable, '-B', 'forecast.py', *args], cwd=folder,
                            capture_output=True, text=True, timeout=180)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)


def recipient(sales, start, end, saved=None, trained=None):
    """Запуски команды из чистой папки. Прогноз по истории и после подмены будущего."""
    expected = reference(sales, start, end)
    with tempfile.TemporaryDirectory() as name:
        work = Path(name)
        shutil.copyfile(PROJECT / 'forecast.py', work / 'forecast.py')
        request = sales.loc[(sales.date >= start) & (sales.date < end), REQUEST]
        request.sample(frac=1, random_state=8).to_csv(work / 'request.csv', index=False)
        history = sales.loc[sales.date < start]
        history.to_csv(work / 'history.csv', index=False)
        if saved is not None:
            compare(saved, start, expected)
        if start == JULY and saved is not None:
            for file, ref in [('history.csv', history), ('request.csv', request)]:
                raw = pd.read_csv(PROJECT / file, parse_dates=['date'])
                assert set(raw.columns) == set(ref.columns)
                pd.testing.assert_frame_equal(keyed(raw), keyed(ref), check_like=True, check_dtype=False)
        if trained is not None:
            # Только модели, созданные самим участником текущего прохождения.
            shutil.copyfile(trained, work / 'saved.joblib')
            call(work, '--load', 'saved.joblib', '--request', 'request.csv', '--out', 'saved.csv')
            compare(work / 'saved.csv', start, expected)
        call(work, '--data', 'history.csv', '--as-of', start, '--request', 'request.csv',
             '--save', 'model.joblib', '--out', 'plan.csv')
        plan = compare(work / 'plan.csv', start, expected)
        call(work, '--load', 'model.joblib', '--request', 'request.csv', '--out', 'repeat.csv')
        compare(work / 'repeat.csv', start, plan)
        for tag in ('original', 'changed'):
            data = sales.copy()
            if tag == 'changed':
                future = data.date >= start
                data.loc[future, ['temp', 'revenue_k']] = [88., 1_000_000.]
                data.loc[future, 'rain'] = 1 - data.loc[future, 'rain']
            data.to_csv(work / 'all.csv', index=False)
            call(work, '--data', 'all.csv', '--as-of', start, '--request', 'request.csv',
                 '--save', 'other.joblib', '--out', tag + '.csv')
            compare(work / (tag + '.csv'), start, plan)
        if start == '2025-08-01':
            try:
                report(sales, start, end, plan.iloc[1:])
            except AssertionError:
                print('Оценка на неполном августе остановлена до вычисления ошибок')
            else:
                raise AssertionError('Пропущен ключ августовского плана')
        report(sales, start, end, plan)


def notebook(save, check_own_models, shuffle=False):
    with tempfile.TemporaryDirectory() as name:
        work = Path(name)
        for key in ('IPYTHONDIR', 'MPLCONFIGDIR', 'JUPYTER_CONFIG_DIR', 'JUPYTER_RUNTIME_DIR', 'JUPYTER_DATA_DIR'):
            os.environ[key] = str(work / key)
        shutil.copytree(PROJECT, work, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__'))
        if not check_own_models:
            call(work, '--data', 'history.csv', '--as-of', JULY, '--request', 'request.csv',
                 '--save', 'model.joblib', '--out', 'recreated.csv')
        if shuffle:
            request = pd.read_csv(work / 'request.csv')
            request.sample(frac=1, random_state=8).to_csv(work / 'request.csv', index=False)
        path = work / 'project.ipynb'
        source = path.read_bytes()
        nb = nbformat.read(path, 4)
        for cell in nb.cells:
            if cell.cell_type == 'code':
                cell.outputs = []
                cell.execution_count = None
        # Получаем метрики без округления. Эту служебную ячейку не сохраняем.
        nb.cells.append(nbformat.v4.new_code_cell(
            "pd.DataFrame(predictions).to_csv('values.csv')\n"
            "results.set_index('модель')[['val_rmse', 'rmse', 'mae']].to_csv('scores.csv')"
        ))
        NotebookClient(nb, kernel_name='python3', timeout=240).execute(cwd=name)
        nb.cells.pop()
        scores = pd.read_csv(work / 'scores.csv', index_col=0, float_precision='round_trip').sort_index()
        values = pd.read_csv(work / 'values.csv', float_precision='round_trip')
        keys = ['as_of', 'date', 'shop_id']
        values = values.set_index(keys).sort_index()
        recorded = pd.read_csv(work / 'plan.csv').set_index(keys).sort_index()
        assert values.index.is_unique and recorded.index.is_unique
        pd.testing.assert_index_equal(values.index, recorded.index)
        assert sorted(values.columns) == list(scores.index)
        assert np.isfinite(values).all().all()
        assert list(scores.index) == ['forest', 'gradient', 'hist', 'linear', 'trend_hist']
        assert np.isfinite(scores).all().all()
        if shuffle:
            return scores, values
        nbformat.validate(nb)
        for cell in nb.cells:
            for out in cell.get('outputs', []):
                if out.output_type == 'stream':
                    out.text = out.text.replace(str(work.resolve()) + os.sep, './')
        nbformat.write(nb, path)
        checker = ROOT / 'site/notebooks/check_notebook.py'
        subprocess.run([sys.executable, str(checker), path.name, '--timeout', '240'], cwd=name, check=True)
        if save:
            assert (PROJECT / path.name).read_bytes() == source, 'Исходный блокнот изменился за время проверки'
            shutil.copyfile(path, PROJECT / path.name)
        return scores, values


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--save', action='store_true')
    parser.add_argument('--no-notebook', action='store_true')
    parser.add_argument('--check-own-models', action='store_true',
                        help='Также загрузить собственные доверенные модели текущего прохождения')
    args = parser.parse_args()
    chronology()
    data = pd.read_csv(SALES, parse_dates=['date'])
    assert (PROJECT / 'data/daily_sales.csv').read_text() == SALES.read_text()
    if not args.no_notebook:
        initial, first_values = notebook(args.save, args.check_own_models)
        shuffled, next_values = notebook(False, args.check_own_models, shuffle=True)
        pd.testing.assert_frame_equal(initial, shuffled, check_exact=True)
        pd.testing.assert_frame_equal(first_values, next_values, check_exact=True)
        print('Сверено прогнозов без округления', first_values.size)
        print('Метрики пяти процедур совпали после перестановки request.csv')
        print(initial.round(8).to_string(index_names=False))
    recipient(data, JULY, END, PROJECT / 'plan.csv',
              PROJECT / 'model.joblib' if args.check_own_models else None)
    recipient(data, '2025-08-01', '2025-09-01', STUDENT / 'august.csv',
              STUDENT / 'august.joblib' if args.check_own_models else None)
    recipient(data, '2025-09-01', '2025-10-01')
    # Другие синтетические суммы и погода, тот же заранее выбранный рецепт.
    sys.path.insert(0, str(ROOT / 'tools'))
    import gen_data
    with tempfile.TemporaryDirectory() as folder:
        gen_data.OUT = Path(folder)
        with contextlib.redirect_stdout(io.StringIO()):
            gen_data.gen_chapter10(random.Random(10110))
        other = pd.read_csv(gen_data.OUT / 'daily_sales.csv', parse_dates=['date'])
        print('Дополнительная синтетическая касса, seed 10110')
        recipient(other, JULY, END)
