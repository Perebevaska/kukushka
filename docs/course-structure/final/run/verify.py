"""Сверка отправок, порядка, выбора ответов и текущей сборки."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
import subprocess
from lesson import materials, order, here

ch = 'ch01'
chapter = (here.parents[1]/'stage2' if '--stage2' in sys.argv else here)/ch
partial = '--partial' in sys.argv
export = json.loads(Path('build/tasks.json').read_text())
nb = json.loads(Path(f'site/notebooks/tasks/{ch}.json').read_text())['tasks']
print('Версия',subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip())
for name in ['content/course.yaml','content/'+ch,'site/assets/harness.py','site/'+ch,'site/notebooks/tasks/'+ch+'.json',
             'site/data/orders.csv','site/data/orders_conflicts.csv','site/data/menu.txt','tools/checks/ch01_order_report.py']:
    path = Path(name)
    h = hashlib.sha256()
    for f in sorted(path.rglob('*')) if path.is_dir() else [path]:
        if f.is_file():
            h.update(str(f).encode()+b'\0'+f.read_bytes())
    print(name,h.hexdigest())

for profile in ('core','full'):
    student = chapter/profile
    steps = order(ch,profile)
    assert steps[steps.index('09-functions')+1]=='exam-1'
    rows = [json.loads(s) for s in (student/'attempts.jsonl').read_text().splitlines()]
    assert [steps.index(a['name']) for a in rows]==sorted(steps.index(a['name']) for a in rows)
    first,accepted,registry = {},set(),{}
    print('\n',profile,'· урок, практика, прогнозы, вопросы, попытки, верно сразу, зачтено, далее')
    for index,name in enumerate(steps[1:],1):
        visible,keys,tasks = materials(ch,name,profile)
        html = Path(f'site/{ch}/{name}.html').read_text()
        assert Counter(re.findall('data-q="([^"]+)"',html)) == Counter(keys.keys())
        codes = [t['id'] for t in tasks]
        lesson = f'{ch}/{name}'
        data = json.loads(re.search('id="lesson-data">(.*?)</script>',html,re.S)[1])
        assert codes==[t['id'] for t in data['tasks']]
        actual = [r for r in export if r['lesson']==lesson and r['kind']=='task']
        assert codes==[t['id'] for t in actual]
        for task,page in zip(actual,data['tasks']):
            notebook = nb[lesson+'/'+task['id']]
            for field in ('starter','solution','setup','check'):
                assert (task[field] or '')==(page[field] or '')==(notebook[field] or '')
        for k in keys.keys()|set(codes):
            registry[name,k] = 'практика' if k in codes else 'тест' if name=='test' else 'прогноз' if k.startswith('q') else 'вопрос'
        records = [a for a in rows if a['name']==name]
        if partial and not records:
            print('Далее',name)
            break
        for a in records:
            k = name,a['id']
            assert k in registry and k not in accepted,k
            if a['id'] in keys:
                assert k not in first and (a['answer']==keys[a['id']])==a['passed'], k
            else:
                assert isinstance(a['answer'],str)
            first.setdefault(k,a)
            if a['passed']:
                accepted.add(k)
        wanted = {k for k in registry if k[0]==name}
        if not partial:
            assert wanted<=first.keys(),wanted-first.keys()
            assert all((name,k) in accepted for k in codes)
        print(name,len(codes),sum(k.startswith('q') for k in keys),sum(k.startswith('c') for k in keys),len(records),
              sum(first[k]['passed'] for k in wanted&first.keys()),len(wanted&accepted),steps[index+1] if index+1<len(steps) else 'перенос')
    if not partial:
        assert len(registry)==219 and len(nb)==161
        assert (student/'open.md').stat().st_size>0
    for cat in ['практика','прогноз','вопрос','тест']:
        ids = [k for k in first if registry[k]==cat]
        print(cat,'сразу',sum(first[k]['passed'] for k in ids),'из',len(ids),'зачтено',len(accepted.intersection(ids)))
    print('Отправок',len(rows),'с помощью',sum(bool(a['help']) for a in rows),'отказы',[(a['name'],a['id']) for a in rows if not a['passed']])
