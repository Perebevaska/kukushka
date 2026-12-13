"""Архив выдачи. Передайте путь к новому каталогу вне репозитория.

Передавать ученику можно только очередной файл, каталог целиком
содержит также ещё не пройденные этапы.
"""
import json
import random
import re
import sys
from pathlib import Path
sys.path.insert(0,'tools')
import build
here = Path(__file__).parent
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=False)
answers={}
rng=random.Random(12314)
for p in sorted(Path('content/ch14').glob('*.md')):
    name=p.stem
    if name=='intro':
        (out/p.name).write_text(p.read_text())
        continue
    lesson=build.parse_lesson(p)
    meta=lesson['meta']
    q={}
    refs={}
    def hide(m):
        kind,body=m.groups()
        k=('q' if kind=='predict' else 'c')+str(1+sum(x.startswith('q' if kind=='predict' else 'c') for x in q))
        if name!='test' and k in meta.get('revisions',{}): k+='-'+meta['revisions'][k]
        if name=='test':
            refs[k]=m[0].splitlines()[0].split()[-1]
        stem=re.split('^- ',body,1,flags=re.M)[0].strip()
        choices=re.findall(r'^- (.*)',body,re.M)
        assert len([x for x in choices if x.startswith('[x] ')])==1,(name,k,choices)
        rng.shuffle(choices)
        q[k]=next(i for i,x in enumerate(choices,1) if x.startswith('[x] '))
        return f'\n{k} {stem}\n'+'\n'.join(str(i)+') '+re.sub(r'^\[[x ]\] ','',x) for i,x in enumerate(choices,1))+'\n'
    theory=re.sub(r'^::: (predict|quiz)[^\n]*\n(.*?)^:::\s*$',hide,lesson['theory_md'],flags=re.M|re.S)

    theory = re.sub(r'<details.*?</details>', '', theory, flags=re.S)
    assert not re.search(r'^- \[x\] ', theory, re.M) and '### solution' not in theory and '### check' not in theory
    if name == 'test':
        (out/'open.txt').write_text(theory.split('c1 ')[0])
        (out/'test.txt').write_text(theory[theory.index('c1 '):])
        theory = (out/'test.txt').read_text()
    answers[name]=q
    html=Path('site/ch14/'+name+'.html').read_text()
    figures={k:re.findall(r'<text[^>]*>(.*?)</text>',v,re.S) for k,v in re.findall(r'<figure [^>]+data-fig="([^"]+)">(.*?)</figure>',html,re.S)}
    theory=re.sub(r'^::: figure (\S+)\n',lambda m:m[0]+'Текст схемы: '+' · '.join(figures[m[1]])+'\n',theory,flags=re.M)
    theory = re.sub(r'<div class="practice-link" data-tasks="([^"]+)"></div>', r'Практика по теме — \1', theory)
    s=meta.get('title','')+'\n'+meta.get('lead','')+'\n'+str(meta.get('files',[]))+'\n'+theory+'\n'+'\n'.join(meta.get('recap',[]))
    for t in lesson['tasks']:
        text=t['text']
        code=t['starter']
        if t['parsons']:
            lines=t['parsons'].splitlines();rng.shuffle(lines);code='Переставьте строки:\n'+'\n'.join(lines)
        elif code:
            code = '\nЗаготовка в редакторе\n```python\n' + code.rstrip() + '\n```'
        else:
            code = 'Пустой редактор'
        s+='\n## '+t['id']+' | '+t['title']+' | '+t['level']+'\n'+text+'\n'+code+'\n'
    (out/p.name).write_text(s)
for name in ['rule','release','check','transfer']:
    (out/(name+'.md')).write_text((here/(name+'.md')).read_text())
for p in out.glob('*.md'):
    assert not re.search(r'^### (setup|check|solution|explain|hint)|^- \[x\] |<details',p.read_text(),re.M),p
for item in json.loads((here / 'before.json').read_text()):
    text = (out / (item['lesson'] + '.md')).read_text()
    if item['lesson']=='04c-detection':
        item['tasks']=['iou-hand','iou','box-format','mask-iou','match','nms']
    assert re.findall(r'^## ([\w-]+) \|', text, re.M) == item['tasks']
    assert re.findall(r'^([cq]\d+[\w-]*) (?![=])', text, re.M) == item['questions']
assert not re.search(r'^c\d+ ', (out / 'open.txt').read_text(), re.M)
assert len(re.findall(r'^c\d+ ',(out/'test.txt').read_text(),re.M))==15
assert not re.search(r'^[cq]\d+ ',(out/'rule.md').read_text(),re.M)
# Решения по первой смене записываются до выдачи второй.
project=out/'05-project.md'
start, heading, rest = project.read_text().partition('## После проекта')
later, first, tasks = rest.partition('## day |')
early, last, optional = tasks.partition('## restock |')
assert heading and first and last
project.write_text(start+first+early)
p=out/'transfer.md'
p.write_text(heading+later+last+optional+'\n'+p.read_text())
assert '## alerts |' in project.read_text() and '## restock |' in p.read_text()
# Номера вариантов определены перестановкой для этой выдачи.
if '--keys' in sys.argv:
    (out.parent / (out.name+'-key.json')).write_text(json.dumps(answers))
    sys.exit(0)
count = 0
for line in (here / 'student/attempts.jsonl').read_text().splitlines():
    item = json.loads(line)
    if item['id'] in answers[item['name']]:
        right = answers[item['name']][item['id']] == item['answer']
        assert item['passed'] == right, (item['name'], item['id'])
        count += 1
print('Проверено ответов с вариантами', count)
