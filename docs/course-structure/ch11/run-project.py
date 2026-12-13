"""После просмотра кода проверить проект ученика из корня репозитория.

По умолчанию для CLI используем заново обученную модель. Ключ --check-own-model
только для доверенного файла текущей учебной сессии. Файлы joblib содержат код.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import joblib
import nbformat
from nbclient import NotebookClient
import numpy as np
import pandas as pd
from sklearn.datasets import load_digits
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier

HERE = Path(__file__).resolve().parent
STUDENT = HERE / 'student'
PROJECT = STUDENT / 'project'
CHECK = HERE.parents[2] / 'site/notebooks/check_notebook.py'
PIXELS = [f'p{i}' for i in range(64)]
KEY = ['position', 'image_id']


def chronology():
    records = list(map(json.loads, (STUDENT / 'chronology.jsonl').read_text().splitlines()))
    expected = [('rule', 'rule.md')] + [('batch', name) for name in (
        'queues.md', 'mlp.csv', 'knn.csv', 'project/batch.csv',
        'project/predictions.csv', 'project/queue.csv'
    )] + [('numbers', 'numbers.md'), ('truth', 'transfer.md'), ('open', 'open.md')]
    assert 7 <= len(records) <= len(expected)
    assert [(r['stage'], r['file']) for r in records] == expected[:len(records)]
    for row in records:
        assert hashlib.sha256((STUDENT / row['file']).read_bytes()).hexdigest() == row['sha256']
    print('Зафиксированные материалы', len(records))


def scores(model, batch):
    ordered = batch.sort_values('position').reset_index(drop=True)
    proba = model.predict_proba(ordered[PIXELS].to_numpy() / 16.)
    result = ordered[KEY].copy()
    result['prediction'] = model.classes_[proba.argmax(axis=1)]
    result['confidence'] = proba.max(axis=1)
    return result


def queue(frame, limit):
    return frame.sort_values(['confidence', 'position']).head(limit).reset_index(drop=True)


def check(path, expected):
    got = pd.read_csv(path, dtype={'image_id': str})
    pd.testing.assert_frame_equal(got, expected, check_dtype=False, atol=1e-8, rtol=0)


def baseline():
    x, y = load_digits(return_X_y=True)
    train, test = train_test_split(np.arange(len(y)), test_size=.25, random_state=42, stratify=y)
    batch = pd.DataFrame(x[test].astype(int), columns=PIXELS)
    batch.insert(0, 'image_id', [f'{i:04d}' for i in test])
    batch.insert(0, 'position', np.arange(len(test)))
    check(PROJECT / 'batch.csv', batch)
    mlp = MLPClassifier(hidden_layer_sizes=(64,), alpha=1e-3, max_iter=500, random_state=0)
    for name, model in [('knn', KNeighborsClassifier(3)), ('mlp', mlp)]:
        model.fit(x[train] / 16., y[train])
        full = scores(model, batch)
        first = queue(full, 37)
        check(STUDENT / (name + '.csv'), full)
        line = f"- {name.upper()} — " + ", ".join(map(str, first.position))
        assert line in (STUDENT / 'queues.md').read_text().splitlines()
        wrong = full.prediction.to_numpy() != y[test]
        caught = wrong[first.position].sum()
        print(name, 'ошибок, найдено, осталось', wrong.sum(), caught, wrong.sum() - caught)
    check(PROJECT / 'predictions.csv', full)
    check(PROJECT / 'queue.csv', first)
    cm = confusion_matrix(y[test], full.prediction)
    np.fill_diagonal(cm, 0)
    print('MLP, первая пара', list(map(int, np.unravel_index(cm.argmax(), cm.shape))),
          'частота', cm.max(), 'ниже 0.9', (full.confidence < .9).sum())
    return mlp, batch


def run_cli(model, batch, trusted):
    extra = batch.iloc[np.repeat(np.arange(8), 3)].reset_index(drop=True)
    extra['image_id'] = ['012', '12'] + [f'{i:04d}' for i in range(22)]
    extra['position'] = np.random.default_rng(42).permutation(len(extra))
    extra['p28'] = 16 - extra.p28
    for data, limit, seed in [(batch, 37, 2), (batch, 11, 3), (extra, 5, 6),
                              (extra, 5, 7), (extra, 0, 8), (extra, 28, 9)]:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            shutil.copy(PROJECT / 'review_digits.py', root)
            if trusted:
                shutil.copy(PROJECT / 'model.joblib', root)
            else:
                joblib.dump(model, root / 'model.joblib')
            data.sample(frac=1, random_state=seed).to_csv(root / 'batch.csv', index=False)
            subprocess.run([sys.executable, 'review_digits.py', '--model', 'model.joblib',
                            '--input', 'batch.csv', '--limit', str(limit), '--predictions',
                            'predictions.csv', '--queue', 'queue.csv'], cwd=root, check=True, timeout=90)
            expected = scores(model, data)
            check(root / 'predictions.csv', expected)
            check(root / 'queue.csv', queue(expected, limit))
            print('Партия, лимит, перестановка', len(data), limit, seed, 'OK')


def codes():
    data = pd.read_csv(HERE / 'codes.csv', dtype={'doc_id': str, 'prediction': str})
    truth = pd.read_csv(HERE / 'answers.csv', dtype=str).set_index('doc_id').code
    assert truth.index.is_unique and set(data.doc_id) == set(truth.index)
    assert data.position.is_unique and not data.duplicated(['doc_id', 'slot']).any()
    data = data.sort_values(['doc_id', 'slot'])
    for limit in [0, 4, 2]:
        selected = queue(data, limit)
        found = data.copy()
        for row in selected.itertuples():
            found.loc[found.position == row.position, 'prediction'] = truth[row.doc_id][row.slot - 1]
        assembled = found.groupby('doc_id').prediction.sum().reindex(truth.index)
        correct = sum(a == b for a, b in zip(''.join(assembled), ''.join(truth), strict=True))
        print('Лимит', limit, 'позиции', selected.position.tolist(), 'анкеты',
              selected.doc_id.unique().tolist(), 'верных цифр', correct,
              'документов', (assembled == truth).sum(), assembled.to_dict())


def notebook(save):
    with tempfile.TemporaryDirectory() as name:
        root = Path(name)
        for key in ('MPLCONFIGDIR', 'IPYTHONDIR', 'JUPYTER_CONFIG_DIR', 'JUPYTER_RUNTIME_DIR',
                    'JUPYTER_DATA_DIR'):
            os.environ[key] = str(root / key)
        work = root / 'work'
        work.mkdir()
        for f in PROJECT.iterdir():
            if f.is_file() and f.suffix not in ('.joblib', '.csv'):
                shutil.copy(f, work)
        path = work / 'project.ipynb'
        nb = nbformat.read(path, 4)
        for cell in nb.cells:
            if cell.cell_type == 'code':
                cell.outputs = []
                cell.execution_count = None
        NotebookClient(nb, kernel_name='python3', timeout=240).execute(cwd=str(work))
        nbformat.validate(nb)
        nbformat.write(nb, path)
        for file in ('predictions.csv', 'queue.csv'):
            if (work / file).exists():
                check(work / file, pd.read_csv(PROJECT / file, dtype={'image_id': str}))
        subprocess.run([sys.executable, str(CHECK), path.name, '--timeout', '240'],
                       cwd=work, check=True, timeout=600)
        if save:
            shutil.copyfile(path, PROJECT / path.name)
        print('Выполнено ячеек кода', sum(c.cell_type == 'code' for c in nb.cells))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-own-model', action='store_true')
    parser.add_argument('--save', action='store_true')
    args = parser.parse_args()
    chronology()
    net, original = baseline()
    run_cli(net, original, args.check_own_model)
    codes()
    notebook(args.save)
    chronology()
