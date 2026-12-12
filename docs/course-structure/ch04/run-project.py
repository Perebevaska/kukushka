"""Проверка сдачи в новых ядрах Jupyter на трёх выгрузках. Запуск из корня."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import nbformat
from nbclient import NotebookClient
import pandas as pd

chapter = Path(__file__).resolve().parent
repo = chapter.parents[2]
original = chapter / 'student/main/delivery_delays.ipynb'
site = repo / 'site'
raw = pd.read_csv(site / 'data/deliveries.csv')
november = raw.loc[raw.created.str.startswith('2026-11')]
other = raw.copy()
other['courier'] = raw.courier.replace({'авто':'пеший','пеший':'авто'})

with tempfile.TemporaryDirectory() as work:
    for folder in ('IPYTHONDIR', 'JUPYTER_CONFIG_DIR', 'JUPYTER_RUNTIME_DIR', 'JUPYTER_DATA_DIR', 'MPLCONFIGDIR'):
        os.environ[folder] = str(Path(work) / folder)
    for variant, frame in [('autumn', raw), ('november', november), ('changed', other)]:
        root = Path(work) / variant
        data = root / 'data'
        data.mkdir(parents=True)
        if variant == 'autumn':
            shutil.copyfile(site / 'data/deliveries.csv', data / 'deliveries.csv')
        else:
            frame.to_csv(data / 'deliveries.csv', index=False)
        nb = nbformat.read(original, as_version=4)
        for cell in nb.cells:
            if cell.cell_type == 'code':
                cell.outputs = []
                cell.execution_count = None
        NotebookClient(nb, kernel_name='python3', timeout=150).execute(cwd=str(root))
        outputs = [o for c in nb.cells if c.cell_type == 'code' for o in c.outputs]
        figures = sum('image/png' in o.get('data', {}) for o in outputs)
        assert figures >= 7, (variant, figures)
        narrative = [o.data['text/markdown'] for o in outputs if 'text/markdown' in o.get('data', {})]
        text = re.sub(r'(?<=\d)[ \u00a0\u202f](?=\d{3}\b)', '', '\n'.join(narrative))
        print(variant, figures, 'графиков', len(narrative), 'динамических выводов', flush=True)
        print(text, flush=True)
        if variant == 'autumn':
            saved = root / original.name
            nbformat.write(nb, saved)
            subprocess.run([sys.executable, str(site/'notebooks/check_notebook.py'), saved.name,
                            '--project', 'ch04/09-project', '--course', str(repo)],
                           cwd=root, check=True)
            if '--save' in sys.argv:
                shutil.copyfile(saved, original)
