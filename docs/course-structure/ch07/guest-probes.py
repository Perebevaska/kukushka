"""Сверка ключей CRM и реакции на попытку превратить ключ в число."""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

repo = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(repo / 'site/assets'))
import harness

task, = [x for x in json.loads(Path(sys.argv[1]).read_text())
         if x['lesson'] == 'ch07/07-pipeline' and x.get('id') == 'new-guests']
source = task['solution']
cases = [
    ('original', True, source),
    ('separate', True, 'keys = new.pop("guest_id")\n' + source.replace('new["guest_id"]', 'keys')),
    ('sorted', True, source + '\nnew["score"] = proba\nnew.sort_values("score", ascending=False, inplace=True)\nriskiest = new["guest_id"].iloc[0]'),
    ('fractional', False, source + '\nflag = [v + 0.3 for v in flag]'),
    ('stripped', False, 'new["guest_id"] = new["guest_id"].str.slice(2)\n' + source),
    ('int', False, source.replace('riskiest = new["guest_id"].iloc[proba.argmax()]',
                                  'riskiest = int(new["guest_id"].iloc[proba.argmax()])')),
]
assert len(set(code for _, _, code in cases)) == len(cases)
out = []
with tempfile.TemporaryDirectory() as work:
    shutil.copyfile(repo / 'site/data/guests_churn.csv', Path(work) / 'guests_churn.csv')
    cwd = os.getcwd()
    os.chdir(work)
    try:
        for name, expected, code in cases:
            result = harness.run(code, task['check'], task['setup'])
            passed = bool((result.get('check') or {}).get('passed'))
            message = (result.get('error') or {}).get('text') or (result.get('check') or {}).get('msg')
            out.append(dict(name=name, expected=expected, passed=passed, code=code, message=message))
    finally:
        os.chdir(cwd)
print(json.dumps(out, ensure_ascii=False, indent=2))
sys.exit(int(any(row['expected'] != row['passed'] for row in out)))
