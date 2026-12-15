"""Из корня. desk.py core|full [урок [submit]]. Программу сдавать целиком."""
import json, sys, subprocess, re
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from lesson import materials, order
mode,*args=sys.argv[1:]
assert mode in ('core','full')
root=here/mode
log=root/'attempts.jsonl'
history=[json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
names=order('ch02',mode)
if not args:
    print(' '.join(names))
    sys.exit()
name=args[0]
assert name in names
text,keys,tasks=materials('ch02',name,mode)
cards={t['id']:t for t in tasks}
done={r['id'] for r in history if r['name']==name and (r['passed'] or r['id'] in keys)}
pending=(keys.keys()|cards.keys())-done
if name=='test':
    # Не раскрывать варианты из-за заранее созданного файла с общими заметками.
    if len(args)==1:
        print(text.split('\nc1 ')[0],'Запиши ответ в open.md. Затем вызови test choices.')
        sys.exit()
    assert args[1] in ('choices','submit') and (root/'open.md').read_text().strip()
    if args[1]=='choices':
        args=[name]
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
    for key,source in code.items():
        tiles=cards[key]['parsons']
        if tiles:
            assert sorted(tiles.splitlines())==sorted(source.splitlines()), (key,'Меняйте только порядок строк')
    res=json.loads(subprocess.check_output(['node',here.parents[2]/'luna/run/submit.mjs','ch02',name],input=json.dumps(code),text=True))
for i,v in answers.items():
    ok,msg=res[i] if i in cards else (v==keys[i],'')
    with log.open('a') as f:
        print(json.dumps(dict(name=name,id=i,answer=v,passed=ok,msg=msg,help=0),ensure_ascii=False),file=f)
    if ok or i in keys:pending.remove(i)
    print(i,'✓' if ok else '✗',msg if not ok else '')
print('Остались',sorted(pending))
