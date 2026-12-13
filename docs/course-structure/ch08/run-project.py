"""Чистый запуск проверенных локальных блокнотов главы 8 в отдельных папках."""
import argparse
import csv
import hashlib
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile

import nbformat
from nbclient import NotebookClient

here = Path(__file__).resolve().parent
repo = here.parents[2]
student = here / 'student'


def check_recipients(data, csv_path):
    with sqlite3.connect(data.as_uri() + '?mode=ro', uri=True) as db:
        allowed = {row[0] for row in db.execute("""
            SELECT DISTINCT g.guest_id
            FROM guests AS g JOIN orders AS o ON o.guest_id=g.guest_id
            WHERE g.reg_date < '2026-06-01' AND o.ordered_at < '2026-07-01'
            AND NOT EXISTS (SELECT 1 FROM pilot p WHERE p.guest_id=g.guest_id)
        """)}
    with csv_path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        assert 'guest_id' in reader.fieldnames
        ids = [row['guest_id'] for row in reader]
    assert len(ids) == len(set(ids)) and set(ids) <= allowed
    print('Кандидаты, адресаты и расход, ₽', len(allowed), len(ids), len(ids) * 150)
    print('SHA-256 упорядоченных ID', hashlib.sha256('\n'.join(ids).encode()).hexdigest())
    return ids


def run(name, work, options):
    sites = name == 'sites'
    notebook = name + '.ipynb'
    data = work / 'data' / ('sites.csv' if sites else 'final1.db')
    data.parent.mkdir()
    shutil.copyfile(repo / 'site/data' / data.name, data)
    if options.future:
        assert not sites
        with sqlite3.connect(data) as db:
            changed = db.execute("UPDATE orders SET amount=amount+9000 WHERE ordered_at >= '2026-07-01'").rowcount
            sessions = db.execute("UPDATE app_sessions SET sessions=sessions+17 WHERE month >= '2026-07'").rowcount
        print('Изменены суммы поздних заказов и число июльских сессий', changed, sessions)
        assert changed and sessions
    for key in ('IPYTHONDIR', 'MPLCONFIGDIR', 'JUPYTER_CONFIG_DIR', 'JUPYTER_RUNTIME_DIR', 'JUPYTER_DATA_DIR'):
        os.environ[key] = str(work / key)
    nb = nbformat.read(student / notebook, as_version=4)
    for cell in nb.cells:
        if cell.cell_type == 'code':
            cell.outputs = []
            cell.execution_count = None
    NotebookClient(nb, kernel_name='python3', timeout=900).execute(cwd=str(work))
    nbformat.validate(nb)
    nbformat.write(nb, work / notebook)
    for cell in nb.cells:
        for output in cell.get('outputs', []):
            value = output.get('text') or output.get('data', {}).get('text/plain')
            if value:
                print(value[:1250])
    if not sites:
        ids = check_recipients(data, work / 'recipients.csv')
        assert ids == check_recipients(data, student / 'recipients.csv')
    if not options.future:
        subprocess.run([sys.executable, str(repo / 'site/notebooks/check_notebook.py'),
                        notebook, '--timeout', '900'], check=True, cwd=work)
        if not sites:
            assert ids == check_recipients(data, work / 'recipients.csv')
    if options.save:
        shutil.copyfile(work / notebook, student / notebook)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name', choices=['sites', 'final-project'])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--save', action='store_true')
    mode.add_argument('--future', action='store_true')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        run(args.name, Path(folder), args)
