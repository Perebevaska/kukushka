import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

import nbformat
from IPython.core.interactiveshell import InteractiveShell
from IPython.utils.capture import capture_output

root = Path.cwd()
workspace = tempfile.TemporaryDirectory()
checks = Path(workspace.name)
os.environ.update(MPLBACKEND='Agg', MPLCONFIGDIR=str(checks/'mpl'), IPYTHONDIR=str(checks/'ipython'))
for folder in ('notebooks/tasks', 'assets', 'data', 'submission/data'):
    (checks / folder).mkdir(exist_ok=True, parents=True)
for source, target in (
    ('site/notebooks/dsc.py', 'notebooks/dsc.py'),
    ('site/notebooks/tasks/ch04.json', 'notebooks/tasks/ch04.json'),
    ('site/assets/harness.py', 'assets/harness.py'),
    ('site/data/deliveries.csv', 'data/deliveries.csv'),
    ('site/data/deliveries.csv', 'submission/data/deliveries.csv'),
):
    shutil.copyfile(root / source, checks / target)
sys.path.insert(0, str(checks / 'notebooks'))
import dsc
os.chdir(checks / 'submission')

mode = sys.argv[1]
lesson = 'ch04/09-project'
project = {row['id']: row for row in json.loads((root / sys.argv[2]).read_text()) if row['lesson'] == lesson}
template = nbformat.read(root / 'site/notebooks/ch04-project-template.ipynb', as_version=4)
setup = next(cell.source for cell in template.cells if cell.cell_type == 'code')
nb = nbformat.v4.new_notebook(cells=[nbformat.v4.new_code_cell(setup)])
for row in project.values():
    step = row['id']
    if step == 'report' and mode == 'without':
        continue
    code = row['solution'].replace('pd.read_csv("deliveries.csv",', 'pd.read_csv(DATA / DELIVERIES_FILE,')
    if step == 'report' and mode == 'broken':
        code += '\ndef delivery_report(raw):\n    return {}\n'
    nb.cells.append(nbformat.v4.new_code_cell(code))
nbformat.validate(nb)

shell = InteractiveShell.instance()
with capture_output():
    for cell in nb.cells:
        shell.run_cell(cell.source).raise_error()
    results = dsc.check_project(lesson, shell.user_ns, show=False)
assert [r['id'] for r in results] == list(project)
assert all(r['status'] in {'ok', 'partial'} for r in results[:-1]), [(r['id'], r['status'], r['msg']) for r in results]
assert results[-1]['status'] == {'without': 'optional', 'with': 'ok', 'broken': 'fail'}[mode], results[-1]
assert all(r['id'] != 'review' for r in results)
print(mode, [(r['id'], r['status']) for r in results])
