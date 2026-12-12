"""Из корня проекта передайте JSON-экспорт tools/build.py за текущую редакцию."""
from collections import Counter
import json
from pathlib import Path
import random
import re
import sys

import yaml

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / 'tools'))
import build

here = Path(__file__).resolve().parent
src = root / 'content/ch01'
chapter = yaml.safe_load((src.parent / 'course.yaml').read_text())['chapters'][0]
assert chapter['id'] == 'ch01' and (src / 'intro.md').exists()
order = [entry['id'] for entry in chapter['lessons']]
for exam in chapter['exams']:
    order.insert(order.index(exam['after']) + 1, exam['id'])
order.append('test')
assert {p.stem for p in src.glob('*.md')} == {'intro', *order}
records = json.loads(Path(sys.argv[1]).read_text())
export = [r for r in records if r['lesson'].startswith('ch01/')]
attempts = [json.loads(s) for s in (here / 'student/attempts.jsonl').read_text().splitlines()]
notebook = json.loads((root / 'site/notebooks/tasks/ch01.json').read_text())['tasks']

# Восстанавливаем порядок вариантов, в котором их получил ученик.
rng = random.Random(3012)
keys, tasks = {}, {}
for name in sorted(order):
    lesson = build.parse_lesson(src / (name + '.md'))
    numbers = Counter()
    for kind, body in re.findall(r'^::: (predict|quiz)[^\n]*\n(.*?)^:::\s*$', lesson['theory_md'], re.M | re.S):
        prefix = 'q' if kind == 'predict' else 'c'
        numbers[prefix] += 1
        choices = re.findall(r'^- (.*)', body, re.M)
        rng.shuffle(choices)
        correct, = [i for i, x in enumerate(choices, 1) if x.startswith('[x] ')]
        keys[name, prefix + str(numbers[prefix])] = correct
    tasks[name] = [t['id'] for t in lesson['tasks']]
    for task in lesson['tasks']:
        if task['parsons']:
            rng.shuffle(task['parsons'].splitlines())

expected = [(name, tid) for name in order for tid in tasks[name]]
submitted = [(a['name'], a['id']) for a in attempts if a['passed']]
assert Counter(submitted) == Counter(expected + list(keys))
assert set(notebook) == {f'ch01/{name}/{tid}' for name, tid in expected}
cells = json.loads((root / 'site/notebooks/ch01-practice.ipynb').read_text())['cells']
shown = [c['source'][0].split()[1] for c in cells if c['cell_type'] == 'code'
         and c['source'] and c['source'][0].startswith('%%task ')]
assert shown == [k for k, v in notebook.items() if not v['parsons']]
assert Counter((r['lesson'][5:], r['id']) for r in export if r['kind'] == 'task') == Counter(expected)
assert Counter((r['lesson'][5:], r['id']) for r in export if r['kind'] == 'predict') == Counter(k for k in keys if k[1][0] == 'q')
for row in attempts:
    key = row['name'], row['id']
    if key in keys:
        assert row['answer'] == keys[key] and row['passed'], key
assert Counter(a['id'] for a in attempts if not a['passed']) == Counter(['fix-quote','fix-name','fix-return'])
print('| Этап | Зачтено карточек | Прогнозы | Вопросы | Запуски сломанных заготовок | Следующий шаг |')
print('|---|---:|---:|---:|---:|---|')
print('| intro | — | — | 4 вне зачёта | — | 01-start |')
previous = 'index'
for name, following in zip(order, order[1:] + ['Перенос']):
    html = (root / f'site/ch01/{name}.html').read_text()
    pager = re.search(r'<nav class="pager">(.*?)</nav>', html, re.S)[1]
    target = '../ch02/index' if name == 'test' else following
    assert re.findall('href="([^"]+)"', pager) == [previous + '.html', target + '.html'], name
    previous = name
    page = json.loads(re.search(r'id="lesson-data">(.*?)</script>', html, re.S)[1])
    assert [t['id'] for t in page['tasks']] == tasks[name], name
    ids = [qid for n, qid in keys if n == name]
    assert Counter(re.findall('data-q="([^"]+)"', html)) == Counter(ids), name
    q = sum(i.startswith('q') for i in ids)
    failures = sum(a['name'] == name and not a['passed'] for a in attempts)
    print(f'| {name} | {len(tasks[name])} | {q} | {len(ids)-q} | {failures} | {following} |')
