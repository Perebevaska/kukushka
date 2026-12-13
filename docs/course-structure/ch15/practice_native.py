import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

root = Path.cwd()
case_root = Path('/tmp/ds15')
sys.path.insert(0, str(root / 'site/assets'))
import harness
import pandas
import sklearn

print(sys.version.split()[0], 'pandas', pandas.__version__, 'sklearn', sklearn.__version__, file=sys.stderr)
tasks = {task['id']: task for task in json.loads((case_root / 'final.json').read_text())
         if task['lesson'] == 'ch15/06-final-project' and task['kind'] == 'task'}
failed = False
for case in json.loads((case_root / 'practice-cases.json').read_text()):
    task = tasks[case['task']]
    with tempfile.TemporaryDirectory(dir=case_root) as folder:
        os.chdir(folder)
        for file in task['files']:
            shutil.copy(root / 'site/data' / file, file)
        result = harness.run(case['code'], task['check'], task['setup'] + '\n' + case['setup_extra'])
        os.chdir(root)
    observed = result['check']['passed']
    failed |= not result['ok'] or observed != case['expected']
    print(json.dumps({key: case[key] for key in ('task', 'name', 'expected')} | dict(passed=observed, ok=result['ok'], msg=result['error'] or result['check']['msg']), ensure_ascii=False), flush=True)
sys.exit(failed)
