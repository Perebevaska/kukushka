"""Дать браузеру исходные плитки в порядке ученика. Проверить AST до и после."""
from pathlib import Path
import ast,json,re,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'final/run'))
from lesson import materials, order

def signature(line):
    return re.sub(r'\s+','',line.replace("'",'"')).replace('84_530','84530')

def transform(source, tiles):
    lines=[]
    options=tiles.splitlines()
    for line in source.splitlines():
        if not line.strip():continue
        tile,=[t for t in options if signature(t)==signature(line)]
        lines.append(' '*(len(line)-len(line.lstrip()))+tile.strip())
        options.remove(tile)
    result='\n'.join(lines)
    assert not options and ast.dump(ast.parse(source))==ast.dump(ast.parse(result))
    return result

mode=sys.argv[1]
tiles={(n,t['id']):t['parsons'] for n in order('ch01',mode)
       for t in materials('ch01',n,mode)[2] if t['parsons']}
for line in sys.stdin:
    row=json.loads(line)
    key=row['name'],row['id']
    if key in tiles:row['answer']=transform(row['answer'],tiles[key])
    print(json.dumps(row,ensure_ascii=False))
