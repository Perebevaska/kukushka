"""Из корня. desk.py core|full [урок [submit]]. Программу сдавать целиком."""
import json, sys, subprocess, re
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'final/run'))
from lesson import materials, order
mode,*args=sys.argv[1:]
assert mode in ('core','full')
root=here/'ch01'/mode
log=root/'attempts.jsonl'
history=[json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
names=order('ch01',mode)
if not args:
    print(' '.join(names))
    sys.exit()
name=args[0]
assert name in names
text,keys,tasks=materials('ch01',name,mode)
cards={t['id']:t for t in tasks}
done={r['id'] for r in history if r['name']==name and (r['passed'] or r['id'] in keys)}
pending=(keys.keys()|cards.keys())-done
if name=='test' and not (root/'open.md').exists():
    print(text.split('c1 ')[0],'Сохрани ответы в open.md своего профиля.')
    sys.exit()
if len(args)==1:
    print(text)
    print('К сдаче',sorted(pending))
    sys.exit()
answers=json.load(sys.stdin)
assert answers and answers.keys()<=pending,answers.keys()-pending
code={i:v for i,v in answers.items() if i in cards}
for k,v in answers.items():
    if k in keys:
        choices=re.findall(r'^(\d+)\) ',text.split('\n'+k+' ',1)[1].split('\n\n',1)[0],re.M)
        assert type(v)==int and 1<=v<=max(map(int,choices or ['4'])),(k,'нужен номер варианта')
    else: assert isinstance(v,str)
res={}
if code:
    res=json.loads(subprocess.check_output(['node',here.parent/'luna/run/submit.mjs','ch01',name],input=json.dumps(code),text=True))
for i,v in answers.items():
    ok,msg=res[i] if i in cards else (v==keys[i],'')
    with log.open('a') as f:
        print(json.dumps(dict(name=name,id=i,answer=v,passed=ok,msg=msg,help=0),ensure_ascii=False),file=f)
    if ok or i in keys:pending.remove(i)
    print(i,'✓' if ok else '✗',msg if not ok else '')
print('Остались',sorted(pending))
