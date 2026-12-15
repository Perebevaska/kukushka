"""Из корня курса. Проверить те же случаи в расширении %%task, с изолированными данными."""
from contextlib import chdir, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile

base = Path(__file__).resolve().parent
site = Path('site').resolve()
sys.path.insert(0, str(site/'notebooks'))
import dsc

probes = base.parent / 'probes.cjs'
if '--stage2' in sys.argv:
    probes = base.parents[3] / 'stage2/ch01/screen.cjs'
cases = json.loads(subprocess.check_output(['node', probes]))
with tempfile.TemporaryDirectory() as folder, chdir(folder):
    folder = Path(folder)
    for i, case in enumerate(cases):
        dsc.WORK = folder / str(i)
        dsc.DATA = folder / ('data-'+str(i))
        dsc.DATA.mkdir()
        for filename in ['orders.csv','orders_conflicts.csv']:
            content = (site/'data'/filename).read_text()
            if case['data'] and filename=='orders.csv':
                content = case['data']
            (dsc.DATA/filename).write_text(content)
        with redirect_stdout(StringIO()):
            result = dsc.run_task('ch01/'+case['lesson']+'/'+case['id'], case['code'], {})
        print(case['label'], result['passed'])
        assert result['passed']==case['expected'], result
print('Вердиктов совпало', len(cases))
