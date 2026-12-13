"""Проверка в отдельных папках и процессах. Запускать только для проверенного кода ученика."""
import argparse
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
from sklearn.model_selection import GridSearchCV, KFold

here = Path(__file__).resolve().parent
repo = here.parents[2]
student = here / 'student'
notebook = 'catering.ipynb'
model = 'catering.joblib'
module = 'lead_features.py'
queues = 'queues.csv'


def prepare(work):
    data = work / 'data'
    data.mkdir()
    for name in ('catering_leads.csv', 'catering_labels.csv'):
        shutil.copyfile(repo / 'site/data' / name, data / name)
    for name in (notebook, module):
        shutil.copyfile(student / name, work / name)
    for key in ('IPYTHONDIR', 'MPLCONFIGDIR', 'JUPYTER_CONFIG_DIR', 'JUPYTER_RUNTIME_DIR', 'JUPYTER_DATA_DIR'):
        os.environ[key] = str(work / key)


def independent(work):
    spec = importlib.util.spec_from_file_location('reference', here / 'expert-data.py')
    ref = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ref)
    leads = pd.read_csv(work / 'data/catering_leads.csv', index_col='lead_id')
    dates = pd.read_csv(work / 'data/catering_labels.csv', index_col='lead_id').loc[leads.index]
    assert leads.created.equals(dates.created)
    target = leads.converted
    raw = leads.drop(columns=['converted', 'contract_rub'])
    start = pd.to_datetime(raw.created).nlargest(750).min()
    train = pd.to_datetime(dates.label_available_at) < start
    test = pd.to_datetime(raw.created) >= start
    assert (train.sum(), (~(train | test)).sum(), test.sum()) == (1869, 381, 750)
    grid = GridSearchCV(ref.pipeline(), ref.GRID, scoring='roc_auc',
                        cv=KFold(5, shuffle=True, random_state=42))
    grid.fit(raw[train], target[train])
    print('Поиск', grid.best_params_, grid.best_score_)
    history = raw[test]
    priority = history.repeat_client.eq(1) | history.channel.eq('рекомендация')
    rule_ids = sorted(history[priority].index)
    scores = grid.predict_proba(history)[:, 1]
    order = [key for _, key in sorted(zip(scores, history.index), key=lambda x: (-x[0], x[1]))]
    expected = pd.DataFrame({'model_id': order[:len(rule_ids)], 'rule_id': rule_ids})
    pd.testing.assert_frame_equal(pd.read_csv(work / queues), expected)
    print('Договоры в 225, при равном k и у правила', target.loc[order[:225]].sum(),
          target.loc[order[:len(rule_ids)]].sum(), target.loc[rule_ids].sum(), 'из', target[test].sum())
    print('Обе очереди совпали целиком', len(expected))
    # В отдельную папку передаются только модуль, модель и сырые поля.
    cases = history.iloc[:3, ::-1].copy()
    cases['created'] = ['2026-11-02 18:59', '2026-11-02 19:00', '2026-11-03 02:15']
    cases['channel'] = ['новый канал', 'новый канал', 'сайт']
    cases['budget_pp'] = np.nan
    inputs = pd.concat([history.iloc[:, ::-1], cases], ignore_index=True)
    deployed = work / 'predict'
    deployed.mkdir()
    for name in (model, module):
        shutil.copyfile(work / name, deployed / name)
    inputs.to_csv(deployed / 'raw.csv', index=False)
    subprocess.run([sys.executable, '-B', '-c', """
import joblib
import pandas as pd
import numpy as np
pipe = joblib.load('catering.joblib')
np.save('predictions.npy', pipe.predict_proba(pd.read_csv('raw.csv'))[:, 1])
"""], cwd=deployed, check=True)
    actual = np.load(deployed / 'predictions.npy')
    np.testing.assert_allclose(actual, grid.predict_proba(inputs)[:, 1], atol=1e-6, rtol=1e-6)
    print('Предсказания из нового процесса', len(actual), actual[-3:])


def run(work, save):
    prepare(work)
    nb = nbformat.read(work / notebook, as_version=4)
    for cell in nb.cells:
        if cell.cell_type == 'code':
            cell.outputs = []
            cell.execution_count = None
    NotebookClient(nb, kernel_name='python3', timeout=240).execute(cwd=str(work))
    nbformat.write(nb, work / notebook)
    for cell in nb.cells:
        for output in cell.get('outputs', []):
            value = output.get('text') or output.get('data', {}).get('text/plain')
            if value:
                print(value[:500])
    independent(work)
    produced = (work / queues).read_bytes()
    subprocess.run([sys.executable, str(repo / 'site/notebooks/check_notebook.py'), notebook],
                   check=True, cwd=work)
    assert (work / queues).read_bytes() == produced
    if save:
        for name in (notebook, queues, model):
            shutil.copyfile(work / name, student / name)
    else:
        pd.testing.assert_frame_equal(pd.read_csv(work / queues), pd.read_csv(student / queues))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--save', action='store_true')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        run(Path(directory), args.save)
