"""Архив выдачи. Передайте путь к новому каталогу вне репозитория.

Передавать ученику можно только очередной файл, каталог целиком
содержит также ещё не пройденные этапы.
"""
import json
import random
import re
import sys
import yaml
from pathlib import Path
sys.path.insert(0,'tools')
import build
here = Path(__file__).parent
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=False)
answers={}
rng=random.Random(12307)
for p in sorted(Path('content/ch07').glob('*.md')):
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
    if name=='09-project':
        assert '## После проекта' in theory
        theory=theory.split('## После проекта')[0]
        design = theory.split('## Разберём вместе')[0]
        design = re.sub(r'^::: quiz.*?^:::\s*$', '', design, flags=re.M|re.S)
        design = design.split('\nc1 ')[0]
        design += '\n'+theory.split('## Самостоятельный отчёт')[1].split('## План')[0]
        (out/'design.md').write_text(design)
    theory=re.sub(r'<details.*?</details>', '', theory, flags=re.S)
    assert '[x] ' not in theory and '### solution' not in theory and '### check' not in theory
    if name=='test':
        (out/'open.txt').write_text(theory.split('c1 ')[0])
        lessons=yaml.safe_load(Path('content/course.yaml').read_text())['chapters'][6]['lessons']
        core={x['id'] for x in lessons if x.get('core')}
        for route,flag in [('main',True),('extra',False)]:
            (out/f'{route}.txt').write_text('\n'.join(piece for piece in re.split(r'(?=^c\d+ )',theory,flags=re.M)[1:] if (refs[piece.split()[0]] in core)==flag))
    answers[name]=q
    html=Path('site/ch07/'+name+'.html').read_text()
    if '::: widget threshold' in theory:
        w=json.loads(re.search(r'id="widget-threshold".*?class="widget-data">(.*?)</script>',html,re.S)[1])
        display = ['Порог | TP | FN | FP | TN | точность | полнота']
        for pos in range(5,100,5):
            tp, fn, fp, tn = [sum((p>=pos/100)==hit and y==actual for p,y in zip(w['p'],w['y']))
                              for hit, actual in ((True,1),(False,1),(True,0),(False,0))]
            prec = f'{tp/(tp+fp):.1%}' if tp+fp else 'список пуст'
            display.append(f'{pos/100:.2f} | {tp} | {fn} | {fp} | {tn} | {prec} | {tp/(tp+fn):.1%}')
        theory=theory.replace('::: widget threshold','Положения ползунка «Порог»\n'+'\n'.join(display))
    figures={k:re.findall(r'<text[^>]*>(.*?)</text>',v,re.S) for k,v in re.findall(r'<figure [^>]+data-fig="([^"]+)">(.*?)</figure>',html,re.S)}
    theory=re.sub(r'^::: figure (\S+)\n',lambda m:m[0]+'Текст схемы: '+' · '.join(figures[m[1]])+'\n',theory,flags=re.M)
    s=meta.get('title','')+'\n'+meta.get('lead','')+'\n'+str(meta.get('files',[]))+'\n'+theory+'\n'+'\n'.join(meta.get('recap',[]))
    for t in lesson['tasks']:
        code=t['starter']
        if t['parsons']:
            lines=t['parsons'].splitlines();rng.shuffle(lines);code='Переставьте строки:\n'+'\n'.join(lines)
        s+='\n## '+t['id']+' | '+t['title']+' | '+t['level']+'\n'+t['text']+'\n'+code+'\n'
    if name == '07-pipeline' and '--original' in sys.argv:
        start = s.index('## new-guests |')
        end = s.index('## cv-models |', start)
        s = s[:start] + (here / 'guest-issued.md').read_text() + '\n' + s[end:]
    (out/p.name).write_text(s)
for p in out.glob('*.md'):
    assert not re.search(r'^### (setup|check|solution|explain|hint)|\[x\] |<details',p.read_text(),re.M),p
for item in json.loads((here / 'before.json').read_text()):
    text = (out / (item['lesson'] + '.md')).read_text()
    assert re.findall(r'^## ([\w-]+) \|', text, re.M) == item['tasks']
    assert re.findall(r'^([cq]\d+[\w-]*) ', text, re.M) == item['questions']
assert not re.search(r'^c\d+ ', (out / 'open.txt').read_text(), re.M)
assert (out / 'extra.txt').read_text() == ''
assert not re.search(r'^c\d+ ', (out / 'design.md').read_text(), re.M)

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
