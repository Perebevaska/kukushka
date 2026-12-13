"""Проверка самостоятельного отчёта. Команды приведены в technical.md."""
from pathlib import Path
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

import nbformat
from nbclient import NotebookClient
import pandas as pd

here = Path(__file__).resolve().parent
repo = here.parents[2]
student = here / 'student'
source = repo / 'site/data'
campaign = 'guests_for_campaign.csv'


def prepare(root, changed):
    data = root / 'data'
    if changed:
        from variant import make_variant
        make_variant(data)
    else:
        data.mkdir(parents=True)
        for name in ('guests_churn.csv', 'guests_churn_dates.csv', 'guests_current.csv'):
            shutil.copyfile(source / name, data / name)
    return data


def run(root, changed, save):
    data = prepare(root, changed)
    nb = nbformat.read(student / 'churn.ipynb', as_version=4)
    for cell in nb.cells:
        if cell.cell_type == 'code':
            cell.outputs = []
            cell.execution_count = None
    NotebookClient(nb, kernel_name='python3', timeout=240).execute(cwd=str(root))
    submitted = pd.read_csv(root / campaign)
    fresh = pd.read_csv(data / 'guests_current.csv')
    assert list(submitted.columns) == ['guest_id']
    assert len(submitted) == submitted.guest_id.nunique() == len(fresh) // 10
    assert submitted.guest_id.isin(fresh.guest_id).all()
    print('Изменённые данные' if changed else 'Исходные данные', len(submitted), flush=True)
    for cell in nb.cells:
        for output in cell.get('outputs', []):
            value = output.get('text') or output.get('data', {}).get('text/plain')
            if value:
                print(value[:1700], flush=True)
    if changed:
        by_days = fresh.sort_values(['days_since_last', 'guest_id'], ascending=[False, True])
        print('Совпадение с очередью по давности', submitted.guest_id.tolist() == by_days.guest_id.tolist()[:240])
        return
    filename = root / 'churn.ipynb'
    nbformat.write(nb, filename)
    subprocess.run([sys.executable, str(repo / 'site/notebooks/check_notebook.py'), filename.name],
                   check=True, cwd=root)
    pd.testing.assert_frame_equal(submitted, pd.read_csv(root / campaign))
    if save:
        shutil.copyfile(filename, student / filename.name)
        shutil.copyfile(root / campaign, student / campaign)
    else:
        pd.testing.assert_frame_equal(submitted, pd.read_csv(student / campaign))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--save', action='store_true')
    parser.add_argument('--changed', action='store_true')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        for folder in ('IPYTHONDIR', 'JUPYTER_CONFIG_DIR', 'JUPYTER_RUNTIME_DIR', 'JUPYTER_DATA_DIR', 'MPLCONFIGDIR'):
            os.environ[folder] = str(Path(work) / folder)
        run(Path(work), args.changed, args.save)
