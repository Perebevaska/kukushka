"""После просмотра программ выполнить из корня с путём к новой выгрузке."""
from pathlib import Path
import json
import os
import shutil
import sys
import tempfile

folder = Path(__file__).resolve().parent
root = folder.parents[2]
sys.path.insert(0, str(root / 'site/assets'))
from harness import run

initial = json.loads((folder / 'bias-before.json').read_text())
current, = [t for t in json.loads(Path(sys.argv[1]).read_text())
            if t['lesson'] == initial['lesson'] and t.get('id') == initial['id']]
attempts = [json.loads(line) for line in (folder / 'student/attempts.jsonl').read_text().splitlines()]
answers = [a for a in attempts if a['id'] == 'bias' and a['name'] == '04-forecast']
assert [a['passed'] for a in answers] == [False, False, True]
assert [a['rechecked'] for a in answers] == [True, True, False]
metrics = 'bias,share_under,ratio,bias_adj,rmse_m4,rmse_adj'
with tempfile.TemporaryDirectory() as name:
    shutil.copy(root / 'site/data/app_orders.csv', name)
    os.chdir(name)
    for task, field in [(initial, 'passed'), (current, 'rechecked')]:
        for a in answers:
            result = run(a['answer'] + f'\nprint({metrics})', task['check'], task['setup'])
            assert result['ok'] and result['check']['passed'] == a[field]
            print(field, result['out'].strip(), result['check']['passed'], result['check']['msg'] or 'OK')
    for patch in ('share_under = 1 - share_under', 'rmse_adj = rmse_m4',
                  'test = m4 = adj = test\nbias = share_under = bias_adj = rmse_m4 = rmse_adj = 0\nratio = 1'):
        result = run(answers[0]['answer'] + '\n' + patch, current['check'], current['setup'])
        assert result['ok'] and not result['check']['passed']
        print('Контрольный отказ', result['check']['msg'])
    os.chdir(root)
