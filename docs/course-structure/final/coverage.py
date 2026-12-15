"""Из корня проекта после сборки и экспорта. Проверяем архив, без новых сдач."""
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys

here = Path(__file__).resolve().parent
root = here.parents[2]
catalog = (root/'site/assets/course.js').read_text().split(' = ', 1)[1]
chapters = json.JSONDecoder().raw_decode(catalog)[0]
assert [c['n'] for c in chapters] == list(range(1, 16))
export = root/'build/tasks.json'


def verify(cid, core):
    if cid == 'ch01':
        args = [here.parent/'ch01/verify_coverage.py', export]
    else:
        args = [here.parent/'verify.py', cid, export]
        if core:
            args.append('--core')
    subprocess.run([sys.executable, *args], cwd=root, stdout=subprocess.DEVNULL, check=True)


def check(ch, core):
    cid = ch['id']
    profile = ('core' if core else 'full') if cid == 'ch15' else 'student'
    attempts = here.parent/cid/profile/'attempts.jsonl'
    archive = [json.loads(s) for s in attempts.read_text().splitlines()]
    wanted = {}
    counts = Counter()
    for row in ch['lessons']+ch['exams']+[dict(ch['test'], id='test', core=True, tasks=[])]:
        if core and not row.get('core', True):
            continue
        name = row['id']
        html = (root/'site'/row['url']).read_text()
        ids = re.findall(r'data-q="([^"]+)"',html)
        if name == 'test' and core and 'coreQuestions' in row:
            ids = [qid for qid in ids if qid in row['coreQuestions']]
        for qid in ids:
            wanted[name,qid] = 'test' if name == 'test' else ('predict' if qid.startswith('q') else 'quiz')
        for t in row['tasks']:
            assert (name,t['id']) not in wanted
            wanted[name,t['id']] = 'task'
            counts['required'] += name.startswith('exam-') or t['level'] != 'star'
    accepted = {(a['name'],a['id']) for a in archive if a['passed']}
    if core and cid != 'ch15':
        accepted &= wanted.keys()
    assert accepted == wanted.keys(), (cid, profile, accepted ^ wanted.keys())
    counts.update(wanted.values())
    counts['all'] = len(wanted)
    return counts


full, core = Counter(), Counter()
print('# Сверка архива с сайтом\n')
print('Числа показывают уникальные ID с зачётом хотя бы в одной попытке. В колонке «Все ID» учтены практика, прогнозы, вопросы уроков и итоговый тест. Вводная самодиагностика вне зачёта. Практика включает задания со звёздочкой. В зачёт идут все 12 заданий контрольной, включая parse, и практика обычных уроков без звёздочки.\n')
print('| Глава | Практика | В зачёт | Прогнозы | Вопросы | Тест | Все ID | Из них на основном пути |')
print('|---|---:|---:|---:|---:|---:|---:|---:|')


def show(label, row, subset):
    values = [row[k] for k in ('task','required','predict','quiz','test','all')]
    print('|',label,'|', *[str(v)+' |' for v in values],subset,'|')


for ch in chapters:
    cid = ch['id']
    verify(cid, False)
    row = check(ch, False)
    full.update(row)
    subset = '—'
    if ch['n'] <= 8 or ch['n'] == 15:
        if cid == 'ch15':
            verify(cid, True)
        part = check(ch, True)
        core.update(part)
        subset = part['all']
    show(f"[{ch['n']}](../{cid}/report.md)", row, subset)
show('Полный путь',full,core['all'])
show('Основной путь',core,'—')
print('\nДля глав 1–8 основной путь выделен по урокам и вопросам из общего архива. Для 15-й отдельно сверены два журнала. Строки маршрутов пересекаются. Складывать их или считать новыми независимыми прохождениями нельзя.\n')
print('[Скрипт](coverage.py) вызывает [проверку главы 1](../ch01/verify_coverage.py) и [проверку глав 2–15](../verify.py), затем сверяет зачёты с ID в текущем каталоге и HTML. Правильность кода каждой старой отправки заново не оценивалась.')
