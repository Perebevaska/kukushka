"""Проверка трёх выгрузок из чистых папок. Требуются pandas, nbclient, nbformat и ipykernel."""
from pathlib import Path
import os
import re
import shutil
import subprocess
import sys
import tempfile

import nbformat
import pandas as pd
from nbclient import NotebookClient

chapter = Path(__file__).resolve().parent
site = chapter.parents[2] / 'site'
original = chapter / ('preliminary' if '--preliminary' in sys.argv else 'student') / 'guests.ipynb'

with tempfile.TemporaryDirectory() as work:
    for folder in ('IPYTHONDIR', 'JUPYTER_CONFIG_DIR', 'JUPYTER_RUNTIME_DIR', 'JUPYTER_DATA_DIR', 'MPLCONFIGDIR'):
        os.environ[folder] = str(Path(work) / folder)
    original_metrics = (307, 293, 88.7, 1007, 1183)
    for variant, expected in [('base', original_metrics), ('new', (310, 294, 88.4, 1008, 1185)),
                              ('numeric', original_metrics)]:
        root = Path(work) / variant
        data = root / 'data'
        data.mkdir(parents=True)
        for file in ('orders_3m.csv', 'shops.csv', 'clients_raw.csv'):
            shutil.copyfile(site / 'data' / file, data / file)
        nb = nbformat.read(original, as_version=4)
        code = [c for c in nb.cells if c.cell_type == 'code']
        for c in code:
            c.outputs = []
            c.execution_count = None
        if variant == 'new':
            raw = pd.read_csv(data / 'clients_raw.csv')
            mask = raw.client_id.str.strip().str.upper().eq('C1000')
            latest = raw.loc[mask].sort_values('signup_date').tail(1).assign(
                client_id=' c1000 ', city='Пермь', source='от друзей', signup_date='2026-11-30')
            extra = latest.assign(client_id='C-PROBE-NO-ORDERS')
            pd.concat([raw, latest, extra, extra]).to_csv(data / 'crm_next.csv', index=False)
            code[0].source = code[0].source.replace('clients_raw.csv', 'crm_next.csv')
        if variant == 'numeric':
            raw = pd.read_csv(data / 'clients_raw.csv', dtype={'phone': str})
            raw.assign(bonus=100).to_csv(data / 'clients_raw.csv', index=False)
        NotebookClient(nb, timeout=100, kernel_name='python3').execute(cwd=str(root))
        narrative = [o.data['text/markdown'] for cell in code for o in cell.outputs
                     if 'text/markdown' in o.get('data', {})]
        print(variant, *narrative, sep='\n', flush=True)
        cleaned = pd.read_csv(root / 'private/clients_clean.csv')
        assert len(cleaned) == expected[1] and cleaned.client_id.is_unique
        if variant == 'numeric':
            assert cleaned.bonus.eq(100).all()
        # Числа могут стоять в разных разделах и содержать пробелы между разрядами.
        text = re.sub(r'(?<=\d)[ \u00a0\u202f](?=\d{3}\b)', '', '\n'.join(narrative)).replace(',', '.')
        missing = [v for v in expected if str(v) not in text]
        if missing:
            print('Проверить вручную в таблицах и текстовых ячейках', missing)
        if variant == 'base':
            saved = root / 'guests.ipynb'
            nbformat.write(nb, saved)
            subprocess.run([sys.executable, str(site / 'notebooks/check_notebook.py'), saved.name],
                           cwd=root, check=True)
            if '--save' in sys.argv:
                shutil.copyfile(saved, original)
