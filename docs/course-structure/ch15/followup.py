"""После дневников. Сравнить независимость версий и связность пар из golden.csv."""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np

here = Path(__file__).resolve().parent
site = here.parents[2]/'site'
sys.path.insert(0,str(site/'assets'))
import harness

old = json.loads((here/'before-export.json').read_text())
new = json.loads(Path(sys.argv[1]).read_text())
answer = next(row['code'] for row in map(json.loads,(here/'previous.jsonl').read_text().splitlines())
              if row['id']=='01-artifact/golden')
reverse = answer.replace(".to_csv('golden.csv'", ".iloc[::-1].to_csv('golden.csv'")
unpaired = reverse.replace("model.predict_proba(inputs)[:,1]", "model.predict_proba(inputs)[:,1][::-1]")
assert answer != reverse != unpaired

for label, items in [('before',old),('after',new)]:
    rows = {r['id']:r for r in items if r['lesson']=='ch15/01-artifact'}
    with tempfile.TemporaryDirectory() as work:
        previous = Path.cwd()
        os.chdir(work)
        shutil.copy(site/'data/guests_churn.csv','.')
        try:
            for part in ('cell9','versions'):
                env = {}
                code = rows[part]['code' if part=='cell9' else 'setup']
                exec(code,env)
                a,b,X = env['v10'],env['v11'],env['X_train']
                shared = a.named_steps['prep'] is b.named_steps['prep']
                before = a.predict_proba(env['X_test'])
                b.fit(X.assign(visits_90d=X.visits_90d+10),env['y_train'])
                delta = np.max(abs(a.predict_proba(env['X_test'])-before))
                print(label,part,'shared',shared,'max delta',delta)
                assert shared == (label=='before')
                assert (delta > 0) == shared
            row = rows['golden']
            for name, program, expected in [('nominal',answer,True),('paired',reverse,label=='after'),
                                            ('answers only',unpaired,False)]:
                result = harness.run(program,row['check'],row['setup'])
                assert result['ok'] and result['check']['passed'] == expected, result
                print(label,name,'accepted',expected)
        finally:
            os.chdir(previous)
