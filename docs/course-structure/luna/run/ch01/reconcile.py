"""Сверка попыток, явных ошибок выдачи и старых регрессионных пар из корня."""
import collections
import json
from pathlib import Path
import re
import sys
here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[2]/'final/run'))
from lesson import materials, order

export = json.loads(Path('build/tasks.json').read_text())
cards = {(c['lesson'].split('/')[1], c['id']): c for c in export
         if c['lesson'].startswith('ch01/') and c['kind']=='task'}
print('Карточек программ',len(cards))
for mode in ('core','full'):
    path=here/mode
    keys={}
    for name in order('ch01',mode):
        _, answers, tasks=materials('ch01',name,mode)
        keys.update({(name,key):value for key,value in answers.items()})
        assert set(t['id'] for t in tasks)=={k[1] for k in cards if k[0]==name}
    seen=collections.defaultdict(list)
    for line in (path/'attempts.jsonl').read_text().splitlines():
        row=json.loads(line)
        key=(row['name'],row['id'])
        if key in keys:
            assert (keys[key]==row['answer'])==row['passed'],key
        else:
            assert key in cards,key
        seen[key].append(row)
    print(mode,'ID',len(seen),'из',len(keys)+len(cards),'единственный первый выбор',sum(len(seen.get(k,[]))==1 for k in keys),'из',len(keys))
    for label,group in [('Практика',cards),('Вопросы и прогнозы',[k for k in keys if k[0]!='test']),('Тест',[k for k in keys if k[0]=='test'])]:
        covered=[k for k in group if k in seen]
        print(label,len(covered),'из',len(group),'верно сразу',sum(seen[k][0]['passed'] for k in covered),'верно хотя бы раз',sum(any(r['passed'] for r in seen[k]) for k in covered))
    missing=[]
    other=[]
    for k,attempts in seen.items():
        first=attempts[0]
        if first['passed']:continue
        name=re.search(r"NameError: name '([^']+)'",first['msg'])
        if name and k in cards and re.search(r'(?m)^'+re.escape(name[1])+r'\s*=',cards[k].get('starter') or ''):
            missing.append('/'.join(k))
        else:
            other.append('/'.join(k))
    print('Первые отказы NameError для переменной из заготовки',len(missing),*missing)
    print('Другие первые отказы',len(other),*other)
    print('Нет ни одного ответа',*(sorted('/'.join(k) for k in (keys.keys()|cards.keys())-seen.keys()) or ['нет']))
