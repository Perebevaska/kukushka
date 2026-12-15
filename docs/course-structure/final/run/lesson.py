"""Последовательная выдача видимого текста и приём ответов. Из корня проекта."""
import json
import random
import re
import subprocess
import sys
from pathlib import Path
import yaml

here = Path(__file__).resolve().parent
sys.path.insert(0, 'tools')
import build


# Повтор затронутых мест после приёмки. Остальные практики и тесты хранятся отдельно.
RETAKE = {
    '04-lists': ['median'],
    '06-if': ['p-count', 'count-range', 'two-conditions', 'combo'],
    '08-dicts': ['lookup'],
    '09-functions': ['count-by'],
    'exam-1': ['parse'],
    '09b-style': ['tidy', 'long-line'],
    '11-comprehensions': ['markup'],
    '13-files': ['total', 'by-city', 'weekdays', 'loader'],
    '14-project': ['load', 'dedupe', 'kpi', 'cities', 'drinks', 'weekday', 'report', 'file'],
    'test': [],
}


def materials(chapter, name, mode, retake=False):
    source = Path('content')/chapter/(name+'.md')
    if name == 'intro':
        return source.read_text(), {}, []
    lesson = build.parse_lesson(source)
    meta = lesson['meta']
    rng = random.Random(f'final-{mode}-{chapter}-{name}' + ('-fix' if retake else ''))
    keys = {}
    counts = dict(c=0, q=0)

    route = set(order(chapter, mode)) if name == "test" and mode == "core" else None

    def question(m):
        kind, body = m.groups()
        prefix = 'q' if kind == 'predict' else 'c'
        counts[prefix] += 1
        key = prefix+str(counts[prefix])
        if route is not None and chapter == 'ch02' and m[0].splitlines()[0].split()[-1] not in route:
            return ''
        if name != 'test' and key in meta.get('revisions', {}):
            key += '-' + meta['revisions'][key]
        prompt = re.split('^- ',body,1,flags=re.M)[0].strip()
        choices = re.findall(r'^- (.*)',body,re.M)
        assert sum(c.startswith('[x] ') for c in choices)==1, (name,key)
        rng.shuffle(choices)
        keys[key] = next(i for i,c in enumerate(choices,1) if c.startswith('[x] '))
        return '\n'+key+' '+prompt+'\n'+'\n'.join(str(i)+') '+re.sub(r'^\[[x ]\] ','',c)
                                                   for i,c in enumerate(choices,1))+'\n'

    theory = re.sub(r'^::: (predict|quiz)[^\n]*\n(.*?)^:::\s*$',question,lesson['theory_md'],flags=re.M|re.S)
    if name=='test':
        # Самосверку показывают только после самостоятельного ответа.
        theory = re.sub(r'<details>\s*<summary>Самосверка.*?</details>', '', theory, flags=re.S)
    html = (Path('site')/chapter/(name+'.html')).read_text()
    figures = {k:re.findall(r'<text[^>]*>(.*?)</text>',v,re.S)
               for k,v in re.findall(r'<figure [^>]+data-fig="([^"]+)">(.*?)</figure>',html,re.S)}
    theory = re.sub(r'^::: figure (\S+)\n',lambda m:m[0]+'Текст схемы — '+' · '.join(figures[m[1]])+'\n',theory,flags=re.M)
    theory = re.sub(r'<div class="practice-link" data-tasks="([^"]+)"></div>', r'Практика по теме — \1', theory)
    out = [meta['title'],meta.get('lead',''),theory,*meta.get('recap',[])]
    if meta.get('files'):
        out.append('Данные — '+', '.join('site/data/'+f for f in meta['files']))
    if retake:
        mapping = {t['id']:t for t in lesson['tasks']}
        lesson['tasks'] = [mapping[k] for k in RETAKE[name]]
    for t in lesson['tasks']:
        out.extend(['## '+t['id']+' · '+t['title']+' · '+t['level'],t['text']])
        if t['parsons']:
            lines = t['parsons'].splitlines()
            if chapter=='ch01' and name[:2] >= '05':
                original = [line.strip() for line in lines if line.strip()]
                lines = original.copy()
                for _ in range(50):
                    rng.shuffle(lines)
                    if lines != original and (len(lines)<3 or (lines[0]!=original[0] and lines[-1]!=original[-1])):
                        break
            else:
                rng.shuffle(lines)
            out.append('Переставьте строки, задайте нужные отступы\n'+'\n'.join(lines))
        elif t['starter']:
            out.append('В редакторе до начала работы\n```python\n'+t['starter']+'\n```')
    s = '\n\n'.join(out)
    assert not re.search(r'^(?:- |[0-9]+\) )\[x\] ',s,re.M) and '### solution' not in s and '### check' not in s
    return s,keys,lesson['tasks']


def order(chapter, mode):
    ch = next(c for c in yaml.safe_load(Path('content/course.yaml').read_text())['chapters'] if c['id']==chapter)
    result = ['intro']
    for row in ch['lessons']:
        if mode=='full' or row.get('core'):
            result.append(row['id'])
            result.extend(e['id'] for e in ch.get('exams',[]) if e['after']==row['id'])
    return result+['test']


if __name__ == '__main__':
    chapter,mode = sys.argv[1:3]
    assert chapter=='ch01' and mode in ('core','full')
    retake = '--retake' in sys.argv
    if retake:
        sys.argv.remove('--retake')
    folder = here/chapter/'fixes'/mode if retake else here/chapter/mode
    folder.mkdir(parents=True, exist_ok=True)
    path = folder/'attempts.jsonl'
    attempts = [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []
    for name in order(chapter,mode)[1:]:
        if retake and name not in RETAKE:
            continue
        s,keys,tasks = materials(chapter,name,mode,retake)
        cards = {t['id']:t for t in tasks}
        rows = [a for a in attempts if a['name']==name]
        done = {a['id'] for a in rows if a['passed'] or a['id'] in keys}
        left = (cards.keys()|keys.keys())-done
        if left:
            break
    else:
        print('Завершено. Сохраните карточку знаний.')
        sys.exit(0)
    if name=='test' and not (folder/'open.md').exists():
        print(s.split('c1 ')[0], 'Запишите ответ в open.md перед показом вариантов.')
        sys.exit()
    print(name, 'Остались', ' '.join(sorted(left)))
    if len(sys.argv)==3:
        print(s)
        sys.exit()
    assert sys.argv[3]==name
    answers = json.load(sys.stdin)
    assert isinstance(answers,dict) and answers and answers.keys()<=left, list(answers.keys()-left)
    code = {}
    for key,answer in answers.items():
        if key in cards:
            assert isinstance(answer,str)
            code[key]=answer
        else:
            assert isinstance(answer,int)
    if code:
        results = json.loads(subprocess.check_output(['node',here/'check.mjs',chapter,name],input=json.dumps(code),text=True))
    for k,v in answers.items():
        ok, msg = results[k] if k in cards else (v==keys[k],'')
        row = dict(name=name,id=k,answer=v,passed=ok,msg=msg,help=0)
        with path.open('a') as f:
            print(json.dumps(row,ensure_ascii=False),file=f)
        print(k,'✓' if ok else '✗', msg if not ok else '')
    if left<=answers.keys() and all(results[k][0] for k in code):
        print('Урок закрыт. Запишите итог и откройте следующий.')
