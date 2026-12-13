"""Из корня курса: .venv/bin/python docs/course-structure/verify.py ch03 /tmp/tasks.json"""
from collections import Counter
import json
from pathlib import Path
import random
import re
import sys
import yaml

chapter_id = sys.argv.pop(1)
folder = Path(__file__).resolve().parent/chapter_id
root = folder.parents[2]
sys.path.insert(0, str(root / 'tools'))
import build

chapter = yaml.safe_load((root/'content/course.yaml').read_text())['chapters'][int(chapter_id[2:])-1]
assert chapter['id'] == chapter_id
order = [row['id'] for row in chapter['lessons']] + ['test']
core = {row['id'] for row in chapter['lessons'] if row.get('core')}
baseline = json.loads((folder/'before.json').read_text())
assert order == [row['lesson'] for row in baseline]
src = root/'content'/chapter_id
assert {p.stem for p in src.glob('*.md')} == {'intro',*order}
notebooks = root/'site/notebooks'
nb = json.loads((notebooks/f'tasks/{chapter_id}.json').read_text())['tasks']
practice = json.loads((notebooks/f'{chapter_id}-practice.ipynb').read_text())['cells']
shown = [c['source'][0].split()[1] for c in practice if c['cell_type']=='code'
         and c['source'] and c['source'][0].startswith('%%task ')]
assert shown == [k for k, v in nb.items() if not v['parsons']]
export = [r for r in json.loads(Path(sys.argv[1]).read_text()) if r['lesson'].startswith(chapter_id+'/')]
cards = {r['lesson']+'/'+r['id']:r for r in export if r['kind']=='task'}
assert set(cards)==set(nb) and len(cards)==sum(r['kind']=='task' for r in export)
rng = random.Random(12300+int(chapter_id[2:]))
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
    html = (root/f'site/{chapter_id}/{name}.html').read_text()
    page = json.loads(re.search('id="lesson-data">(.*?)</script>',html,re.S)[1])
    nav = re.search('<nav class="pager">(.*?)</nav>', html, re.S)[1]
    # Исходные ссылки задают полный порядок. Соседей основного пути проверяем отдельно.
    links = re.findall('<a class="([^"]+)" href="([^"]+)"', nav)
    pager = [href for cls, href in links if '-core' not in cls]
    assert pager == row['pager'],(name,pager,row['pager'])
    if chapter_id in ('ch04', 'ch07', 'ch08', 'ch15') and name != 'test':
        pos = order.index(name)
        prev_core = next((x for x in reversed(order[:pos]) if x in core), 'index')
        next_core = next((x for x in order[pos+1:] if x in core), 'test')
        assert [href for cls, href in links if '-full' not in cls] == [
            prev_core + '.html', next_core + '.html'], name
    ids = [t['id'] for t in page['tasks']]
    expected_ids = row['tasks']
    if chapter_id == 'ch14' and name == '04c-detection':
        # Согласуем порядок карточек с порядком ссылок из теории. ID сохранены.
        expected_ids = ['iou-hand', 'iou', 'box-format', 'mask-iou', 'match', 'nms']
        assert Counter(expected_ids) == Counter(row['tasks'])
    assert ids == expected_ids, (name,ids)
    assert [t['id'] for t in export if t['lesson']==chapter_id+'/'+name and t['kind']=='task']==ids
    assert [key.split('/')[-1] for key in nb if key.startswith(chapter_id+'/'+name+'/')]==ids
    assert Counter(re.findall('data-q="([^"]+)"',html)) == Counter(row['questions']) == Counter(x for n,x in keys if n==name),name
    if name=='test':
        assert Counter(re.findall(r'class="quiz-c"[^>]*data-lesson="([^"]+)"',html))==Counter(re.findall(r'^::: quiz[ \t]+(\S+)',(src/'test.md').read_text(),re.M))
        if chapter_id in ('ch08', 'ch15'):
            questions = re.findall(r'class="quiz-c" data-q="([^"]+)" data-lesson="([^"]+)" id="\1" data-core="([01])"', html)
            assert [qid for qid, _, _ in questions] == row['questions']
            assert [ref for _, ref, _ in questions] == row['sources']
            assert [ref for _, ref, flag in questions if flag == '1'] == [ref for ref in row['sources'] if ref in core]
            assert (len(questions), sum(flag == '1' for _, _, flag in questions)) == ((17, 5) if chapter_id=='ch15' else (15, 9))
    for task in page['tasks']:
        code = f'{chapter_id}/{name}/{task["id"]}'
        for field in ('starter','solution','setup','check'):
            assert (task[field] or '') == (cards[code][field] or '') == (nb[code][field] or ''),(code,field)
        assert page['files']==nb[code]['files']==cards[code]['files'],code

assert sum(map(lambda r:len(r['tasks']),baseline))==len(nb)
print('HTML, экспорт, блокнот и ID совпали.',len(cards),'карточек,',len(shown),'ячеек,',len(keys),'вопросов.')
if '--site' in sys.argv:
    sys.exit(0)
profile = 'student'
if chapter_id == 'ch15':
    profile = 'core' if '--core' in sys.argv else 'full'
    if profile == 'core':
        baseline = [r for r in baseline if r['core'] or r['lesson']=='test']
        test = baseline[-1]
        test['questions'] = [q for q, src_id in zip(test['questions'], test['sources']) if src_id in core]
        order = [r['lesson'] for r in baseline]
attempts = [json.loads(line) for line in (folder/profile/'attempts.jsonl').read_text().splitlines()]
expected = {(r['lesson'],tid) for r in baseline for tid in r['questions']+r['tasks']}
received = {(a['name'],a['id']) for a in attempts}
assert expected==received,(expected-received,received-expected)
if chapter_id == 'ch15' and profile == 'core':
    keys = {k:v for k,v in keys.items() if k in expected}
for a in attempts:
    k = a['name'],a['id']
    if k in keys:
        assert (a['answer']==keys[k])==a['passed'], k
print('Отправки',len(attempts),'ID',len(received),'ошибочные отправки',sum(not a['passed'] for a in attempts))
# Прогнозы и тесты в браузере сохраняют первый выбор.
# Исправленные ответы текстового прохода учитываем как проверку понимания.
first = {}
for a in attempts:
    first.setdefault((a['name'],a['id']),a['passed'])
for label, group in [
    ('Практика', expected - keys.keys()),
    ('Прогнозы', {k for k in keys if k[1].startswith('q')}),
    ('Вопросы уроков', {k for k in keys if k[1].startswith('c') and k[0]!='test'}),
    ('Тест', {k for k in keys if k[0]=='test'}),
]:
    print(label, 'с первой попытки', sum(first[k] for k in group), 'из', len(group))
print('| Урок | Карточки | Прогнозы | Вопросы | Отправки | Зачтено ID | Следующий |')
print('|---|---:|---:|---:|---:|---:|---|')
for i,row in enumerate(baseline):
    name=row['lesson']
    rows=[a for a in attempts if a['name']==name]
    passed={a['id'] for a in rows if a['passed']}
    n=sum(q.startswith('q') for q in row['questions'])
    print(f"| {name} | {len(row['tasks'])} | {n} | {len(row['questions'])-n} | {len(rows)} | {len(passed)} | {(order+['Приёмка'])[i+1]} |")

assert expected=={(a['name'],a['id']) for a in attempts if a['passed']},'Не все задания зачтены'
