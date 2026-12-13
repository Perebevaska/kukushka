"""Запуск проверенной работы в отдельной папке и независимая сверка по ID."""
from argparse import ArgumentParser
import importlib.util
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
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[2] / 'site'
STUDENT = HERE / 'student'
FIELDS = ['gender', 'age', 'income_k', 'family_size']
TOL = 1e-8
P = np.random.default_rng(42).normal(size=(4, 4))
DEMO = {'train_features.csv', 'test_features.csv', 'train_target.csv'}


def close(actual, expected):
    assert np.shape(actual) == np.shape(expected)
    assert np.isfinite(actual).all()
    np.testing.assert_allclose(actual, expected, rtol=0, atol=TOL)


def align(df, ids, columns):
    assert set(df.columns) == {'member_id', *columns}
    assert df.member_id.is_unique and set(df.member_id) == set(ids)
    return df.set_index('member_id').loc[ids, columns]


def verify_package(folder, train, test):
    parts = pd.read_csv(folder / 'split.csv')
    split = align(parts, list(train.index) + list(test.index), ['part'])
    assert split.loc[train.index, 'part'].eq('train').all()
    assert split.loc[test.index, 'part'].eq('test').all()
    demo = folder / 'demo'
    assert {f.name for f in demo.iterdir()} == DEMO
    for filename in sorted(DEMO):
        table = pd.read_csv(demo / filename)
        rows = train if filename.startswith('train') else test
        target = filename == 'train_target.csv'
        assert list(table) == (['spend_k'] if target else ['z1', 'z2', 'z3', 'z4'])
        expected = rows[['spend_k']].to_numpy() if target else rows[FIELDS].to_numpy() @ P
        close(table.to_numpy(), expected)


def check_comparison(table, train, test, matrix, member=None):
    columns = ['pred_open', 'pred_mix', 'abs_diff']
    values = align(table, test.index[::-1], columns)
    x = train[FIELDS].to_numpy()
    y = train.spend_k.to_numpy()
    xt = test.loc[values.index, FIELDS].to_numpy()
    models = []
    forecasts = []
    for transform in (np.eye(4), matrix):
        model = LinearRegression().fit(x @ transform, y)
        models.append(model)
        forecasts.append(model.predict(xt @ transform))
    gap = abs(forecasts[0] - forecasts[1])
    close(values.to_numpy(), np.column_stack([*forecasts, gap]))
    assert values.abs_diff.ge(0).all()
    rank = np.linalg.matrix_rank(matrix)
    assert bool((gap <= TOL).all()) == (rank == 4)  # Для выбранных матриц и этой таблицы.
    print('Ранг, строк, максимальная разница, за пределами допуска',
          rank, len(values), gap.max(), int((gap > TOL).sum()))
    if member is not None:
        row = np.array([[member[f] for f in FIELDS]])
        return np.array([models[0].predict(row)[0], models[1].predict(row @ matrix)[0]])


def check_controls(work, train, test):
    def reject(check, change):
        try:
            check()
        except AssertionError:
            print('Обнаружено изменение', change)
        else:
            raise AssertionError(f'Пропущено изменение {change}')

    table = pd.read_csv(work / 'compare.csv').iloc[::-1].copy()
    check_comparison(table, train, test, P)
    ends = [table.pred_mix.idxmin(), table.pred_mix.idxmax()]
    table.loc[ends, 'pred_mix'] = table.loc[ends[::-1], 'pred_mix'].to_numpy()
    table['abs_diff'] = (table.pred_open - table.pred_mix).abs()
    reject(lambda: check_comparison(table, train, test, P), 'переставлены прогнозы без ID')

    # Меняем только временную копию, по одному полю в каждом опыте.
    for file, field in [('train_target.csv', 'age'), ('test_features.csv', 'member_id')]:
        path = work / 'demo' / file
        original = path.read_bytes()
        try:
            changed = pd.read_csv(path)
            changed[field] = 0
            changed.to_csv(path, index=False)
            reject(lambda: verify_package(work, train, test), f'{file} + {field}')
        finally:
            path.write_bytes(original)
    verify_package(work, train, test)


def recipient(work, data, train, test):
    spec = importlib.util.spec_from_file_location('family', work / 'family.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    swap = np.eye(4)[:, [0, 2, 1, 3]]
    singular = np.diag([1., 1., 0., 1.])
    results = []
    for matrix, amount in [(P, 95), (swap, 90), (singular, 90), (singular, 110)]:
        row = dict(family_size=2, income_k=amount, gender=1, age=30)
        if amount == 95:
            row.update(age=34, family_size=3)
        table, plain, mixed = module.compare(data.copy(), matrix.copy(), row.copy())
        expected = check_comparison(table, train, test, matrix, row)
        close([plain, mixed], expected)
        print('Новая анкета', row, plain, mixed)
        results.append((plain, mixed))
    assert abs(results[-1][0] - results[-2][0]) > TOL
    assert abs(results[-1][1] - results[-2][1]) <= TOL


def run(work, save):
    for key in ('IPYTHONDIR', 'MPLCONFIGDIR', 'JUPYTER_CONFIG_DIR', 'JUPYTER_RUNTIME_DIR', 'JUPYTER_DATA_DIR'):
        os.environ[key] = str(work / key)
    source = SITE / 'data/family_members.csv'
    (work / 'data').mkdir()
    shutil.copyfile(source, work / 'data' / source.name)
    shutil.copyfile(STUDENT / 'family.py', work / 'family.py')
    data = pd.read_csv(source)
    train, test = train_test_split(data.set_index('member_id'), test_size=0.25, random_state=42)
    assert len(train) == 3750 and len(test) == 1250
    notebook = STUDENT / 'family.ipynb'
    nb = nbformat.read(notebook, as_version=4)
    for cell in nb.cells:
        if cell.cell_type == 'code':
            cell.outputs = []
            cell.execution_count = None
    NotebookClient(nb, kernel_name='python3', timeout=300).execute(cwd=str(work))
    nbformat.validate(nb)
    nbformat.write(nb, work / notebook.name)
    for path in (STUDENT, work):
        verify_package(path, train, test)
        check_comparison(pd.read_csv(path / 'compare.csv'), train, test, P)
    subprocess.run([sys.executable, str(SITE / 'notebooks/check_notebook.py'),
                    notebook.name, '--timeout', '300'], check=True, cwd=work)
    check_controls(work, train, test)
    with tempfile.TemporaryDirectory() as isolated:
        clean = Path(isolated)
        shutil.copyfile(work / 'family.py', clean / 'family.py')
        prior = Path.cwd()
        try:
            os.chdir(clean)
            recipient(clean, data, train, test)
            print('Другой порядок столбцов и индекс DataFrame, прежний порядок участников')
            recipient(clean, data[data.columns[::-1]].set_axis(range(10, len(data) + 10)), train, test)
        finally:
            os.chdir(prior)
    if save:
        # В архиве вместо случайного пути временного ядра оставляем путь из README.
        for cell in nb.cells:
            for output in cell.get('outputs', []):
                if output.output_type == 'stream':
                    output.text = output.text.replace(str(work.resolve()) + os.sep, './')
        nbformat.write(nb, notebook)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--save', action='store_true')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        run(Path(folder), args.save)
