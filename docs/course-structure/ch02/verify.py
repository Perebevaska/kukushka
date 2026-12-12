"""Из корня курса: .venv/bin/python docs/course-structure/ch02/verify.py /tmp/tasks.json"""
from collections import Counter
import json
from pathlib import Path
import random
import re
import sys
import yaml

folder = Path(__file__).resolve().parent
root = folder.parents[2]
sys.path.insert(0, str(root / 'tools'))
import build

chapter = yaml.safe_load((root/'content/course.yaml').read_text())['chapters'][1]
assert chapter['id'] == 'ch02'
order = [row['id'] for row in chapter['lessons']] + ['test']
core = {row['id'] for row in chapter['lessons'] if row.get('core')}
baseline = json.loads((folder/'before.json').read_text())
assert order == [row['lesson'] for row in baseline]
src = root/'content/ch02'
assert {p.stem for p in src.glob('*.md')} == {'intro',*order}
notebooks = root/'site/notebooks'
nb = json.loads((notebooks/'tasks/ch02.json').read_text())['tasks']
practice = json.loads((notebooks/'ch02-practice.ipynb').read_text())['cells']
shown = [c['source'][0].split()[1] for c in practice if c['cell_type']=='code'
         and c['source'] and c['source'][0].startswith('%%task ')]
assert shown == [k for k, v in nb.items() if not v['parsons']]
export = [r for r in json.loads(Path(sys.argv[1]).read_text()) if r['lesson'].startswith('ch02/')]
cards = {r['lesson']+'/'+r['id']:r for r in export if r['kind']=='task'}
assert set(cards)==set(nb) and len(cards)==sum(r['kind']=='task' for r in export)
rng = random.Random(12302)
keys = {}
for name in sorted(order):
    lesson = build.parse_lesson(src/(name+'.md'))
    numbers = Counter()
    for kind, body in re.findall(r'^::: (predict|quiz)[^\n]*\n(.*?)^:::\s*$',lesson['theory_md'],re.M|re.S):
        prefix = 'q' if kind=='predict' else 'c'
        numbers[prefix] += 1
        choices = re.findall(r'^- (.*)',body,re.M)
        rng.shuffle(choices)
        correct, = [i for i,x in enumerate(choices,1) if x.startswith('[x] ')]
        qid = prefix+str(numbers[prefix])
        revisions = lesson['meta'].get('revisions',{})
        if name != 'test' and qid in revisions:
            qid += '-' + revisions[qid]
        keys[name,qid] = correct
    for task in lesson['tasks']:
        if task['parsons']:
            rng.shuffle(task['parsons'].splitlines())

assert Counter((r['lesson'][5:],r['id']) for r in export if r['kind']=='predict')==Counter(k for k in keys if k[1].startswith('q'))
for row in baseline:
    name = row['lesson']
    html = (root/f'site/ch02/{name}.html').read_text()
    page = json.loads(re.search('id="lesson-data">(.*?)</script>',html,re.S)[1])
    ids = [t['id'] for t in page['tasks']]
    assert ids == row['tasks'], (name,ids)
    assert Counter(re.findall('data-q="([^"]+)"',html)) == Counter(row['questions']) == Counter(x for n,x in keys if n==name),name
    if name=='test':
        assert Counter(re.findall(r'class="quiz-c"[^>]*data-lesson="([^"]+)"',html))==Counter(order[:-1])
    for task in page['tasks']:
        code = f'ch02/{name}/{task["id"]}'
        for field in ('starter','solution','setup','check'):
            assert (task[field] or '') == (cards[code][field] or '') == (nb[code][field] or ''),(code,field)
        assert page['files']==nb[code]['files']==cards[code]['files'],code

assert sum(map(lambda r:len(r['tasks']),baseline))==len(nb)
print('HTML, экспорт, блокнот и ID совпали.',len(cards),'карточек,',len(shown),'ячеек,',len(keys),'вопросов.')
if '--site' in sys.argv:
    sys.exit(0)
attempts = [json.loads(line) for line in (folder/'student/attempts.jsonl').read_text().splitlines()]
expected = {(r['lesson'],tid) for r in baseline for tid in r['questions']+r['tasks']}
received = {(a['name'],a['id']) for a in attempts}
assert expected==received,(expected-received,received-expected)
for a in attempts:
    k = a['name'],a['id']
    if k in keys:
        assert (a['answer']==keys[k])==a['passed'], k
print('Отправки',len(attempts),'ID',len(received),'ошибочные отправки',sum(not a['passed'] for a in attempts))
print('| Урок | Карточки | Прогнозы | Вопросы | Отправки | Зачтено ID | Следующий |')
print('|---|---:|---:|---:|---:|---:|---|')
for i,row in enumerate(baseline):
    name=row['lesson']
    rows=[a for a in attempts if a['name']==name]
    passed={a['id'] for a in rows if a['passed']}
    n=sum(q.startswith('q') for q in row['questions'])
    print(f"| {name} | {len(row['tasks'])} | {n} | {len(row['questions'])-n} | {len(rows)} | {len(passed)} | {(order+['Приёмка'])[i+1]} |")
