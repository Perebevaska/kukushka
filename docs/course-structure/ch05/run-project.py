"""Проверка сдачи на копиях данных. --save сохраняет только исходное исполнение."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import nbformat
from nbclient import NotebookClient
import pandas as pd

chapter = Path(__file__).resolve().parent
repo = chapter.parents[2]
notebook = chapter / 'student/promise.ipynb'
site = repo / 'site'
source = site / 'data/ab_promise.csv'
raw = pd.read_csv(source)

with tempfile.TemporaryDirectory() as work:
    for folder in ('IPYTHONDIR', 'JUPYTER_CONFIG_DIR', 'JUPYTER_RUNTIME_DIR', 'JUPYTER_DATA_DIR', 'MPLCONFIGDIR'):
        os.environ[folder] = str(Path(work) / folder)
    for extra in (0, 80, -80):
        root = Path(work) / str(extra)
        data = root / 'data'
        data.mkdir(parents=True)
        dst = data / source.name
        if extra:
            frame = raw.copy()
            buyers = frame.group.eq('B') & frame.ordered.eq(1)
            frame.loc[buyers, 'amount'] += extra
            assert frame.amount.min() >= 0
            frame.to_csv(dst, index=False)
        else:
            shutil.copyfile(source, dst)
        nb = nbformat.read(notebook, as_version=4)
        for cell in nb.cells:
            if cell.cell_type == 'code':
                cell.outputs = []
                cell.execution_count = None
        NotebookClient(nb, kernel_name='python3', timeout=150).execute(cwd=str(root))
        outputs = [o for c in nb.cells if c.cell_type == 'code' for o in c.outputs]
        figures = sum('image/png' in o.get('data', {}) for o in outputs)
        assert figures >= 1, (extra, figures)
        print('Изменение чека B', extra, 'рисунков', figures, flush=True)
        for o in outputs:
            if 'text/markdown' in o.get('data', {}):
                print(o.data['text/markdown'], flush=True)
            elif o.get('name') == 'stdout':
                print(o.text[-600:], flush=True)
        if extra == 0:
            saved = root / notebook.name
            nbformat.write(nb, saved)
            subprocess.run([sys.executable, str(site/'notebooks/check_notebook.py'), saved.name,
                            '--project', 'ch05/09-project', '--course', str(repo)], cwd=root, check=True)
            if '--save' in sys.argv:
                shutil.copyfile(saved, notebook)
