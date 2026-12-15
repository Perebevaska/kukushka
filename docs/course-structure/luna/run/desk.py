"""Материалы очередного урока без эталонов. Запуск из корня."""
import json,sys,subprocess,re
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'final/run'))
from lesson import materials, order
ch,mode,*args=sys.argv[1:]
dest=here/ch/mode
path=dest/'attempts.jsonl'
def get(n):
    return materials(ch,n,mode)
def record(a):
    with path.open('a') as f:f.write(json.dumps(a,ensure_ascii=False)+'\n')
names=order(ch,mode)
if args==['prepare']:
    dest.mkdir(exist_ok=True,parents=True)
    data={}
    for n in names:
        text,keys,tasks=get(n)
        data[n]=[list(keys),[t['id'] for t in tasks]]
    (dest/'ids.json').write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n')
    print(ch,mode,len(data),sum(len(k)+len(t) for k,t in data.values()))
    sys.exit()
if not args:
    print(' '.join(names))
    sys.exit()
n=args[0]
assert n in names
text,keys,tasks=get(n)
cards={t['id']:t for t in tasks}
if len(args)==1:
    if n=='test' and not (dest/'open.md').exists():
        print(text.split('c1 ')[0], 'Сначала запиши свой ответ в open.md.')
    else: print(text)
    sys.exit()
answers=json.load(sys.stdin)
assert answers and answers.keys()<=keys.keys()|cards.keys(),set(answers)-set(keys)-set(cards)
code={i:v for i,v in answers.items() if i in cards}
res={}
if code:
    res=json.loads(subprocess.check_output(['node',here/'submit.mjs',ch,n],input=json.dumps(code),text=True))
for i,v in answers.items():
    ok,msg=res[i] if i in cards else (v==keys[i],'')
    record(dict(name=n,id=i,answer=v,passed=ok,msg=msg,help=0))
    print(i,'✓' if ok else '✗',msg if not ok else '')
