"""Дополнительные пробы передачи по плану главы. Запуск из корня с путём к экспорту."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import joblib
import pandas as pd

site = Path('site').resolve()
tasks = {t['id']: t for t in json.loads(Path(sys.argv[1]).read_text())
         if t['lesson'].startswith('ch15/') and t['kind']=='task'}


def run(task):
    ns = {}
    t = tasks[task]
    for name in t['files']:
        shutil.copy(site/'data'/name, '.')
    exec(t['setup']+'\n'+t['solution'], ns)
    return ns


with tempfile.TemporaryDirectory() as work:
    os.chdir(work)
    release = run('release')
    joblib.dump(release['good'], 'lesson.joblib')
    subprocess.run([sys.executable,'-c',"""
import joblib
import pandas as pd
model = joblib.load('lesson.joblib')
control = pd.read_csv('golden.csv')
control.index = ['sample-'+str(i) for i in range(len(control))]
rows = control.drop(columns='expected').iloc[::-1]
proba = pd.Series(model.predict_proba(rows)[:,1], index=rows.index)
assert (proba-control.expected).abs().le(1e-9).all()
control.loc['sample-3','expected'] += .01
assert (proba-control.expected).abs().gt(1e-9).loc[lambda s:s].index.tolist()==['sample-3']
print('01 release, reversed order, one incorrect probability detected')
"""],check=True)
    service = run('batch')
    inputs = list(enumerate(service['batch_requests']))[::-1]
    inputs.insert(7, ('new', dict(inputs[0][1],visits_90d=-1)))
    batch = service['predict_batch']([request for _,request in inputs])
    assert batch.iloc[7].status == 422
    for i,(key,request) in enumerate(inputs):
        if key == 'new':
            continue
        row = service['res'].iloc[key]
        assert row.status == batch.iloc[i].status
        if row.status == 200:
            assert row.proba == batch.iloc[i].proba and row.in_campaign == batch.iloc[i].in_campaign
        else:
            assert row.errors == batch.iloc[i].errors
    print('02b batch, reversed order, one extra invalid input, matched', len(inputs)-1)
    daily = run('idempotent')
    assert daily['_file_runs'].count((os.path.abspath('export_14.csv'), os.path.abspath('out'), '2026-12-14')) == 2
    assert daily['rows_after_1'] == daily['rows_after_2']
    total = pd.read_csv('out/all_scores.csv')
    assert total.guest_id.value_counts().eq(2).all()
    print('04 daily',daily['rows_after_2'],'append',len(total))
