"""Из корня проекта с нативными pandas, scipy. Проверка чисел и порядка на диске."""
from pathlib import Path
from statistics import mean, variance
from math import sqrt, erfc
import re
import sys
import pandas as pd
from scipy import stats

root = Path(__file__).resolve().parents[3]
doc = Path(__file__).resolve().parent
data = pd.read_csv(root / 'site/data/ab_promise.csv')
assert data.session_id.is_unique
assert (data.late.isna() == data.ordered.eq(0)).all()
assert data.loc[data.ordered.eq(0),'amount'].eq(0).all()
def promised(row):
    if row.distance_km < 2:
        return 30 if row.group == 'A' else 40
    return 45 if row.distance_km < 5 else 60
assert all(r.promise_min == promised(r) for r in data.itertuples())
print('Сессии на границах',data.distance_km.value_counts().loc[[2.,5.]].to_dict())
print('SRM, p',stats.chisquare(data.group.value_counts()).pvalue)
for label,frame in [('Сеть',data),('До 2 км',data.query('distance_km<2')),('От 2 км',data.query('distance_km>=2'))]:
    print(label)
    amounts,shares=[],[]
    for name,g in frame.groupby('group'):
        amt=g.amount.tolist()
        late=g.late.dropna().tolist()
        amounts.append(amt)
        shares.append(late)
        print(name,len(amt),'сессий,',sum(late),'/',len(late),'опозданий,',sum(amt),'₽,',mean(amt),'₽ на сессию')
    a,b=amounts
    d=mean(b)-mean(a)
    err=1.96*sqrt(variance(a)/len(a)+variance(b)/len(b))
    print('Выручка, разница и границы',d,d-err,d+err)
    a,b=shares
    p=mean(a+b)
    z=(mean(b)-mean(a))/sqrt(p*(1-p)*(1/len(a)+1/len(b)))
    print('Опоздания, п.п. и двустороннее p',100*(mean(b)-mean(a)),erfc(abs(z)/sqrt(2)))
print('Пороговые наборы для review.mjs')
for n,x,y in [(70,23,13),(54,31,21)]:
    a,b=x/n,y/n
    print('diff-ci', n,x,y,'нижняя граница в п.п.',100*(a-b-1.96*sqrt((a*(1-a)+b*(1-b))/n)))
for n,x,y in [(91,44,33),(75,37,27)]:
    print('alt-rain',n,x,y,'p',stats.ttest_ind([31]*x+[30]*(n-x),[31]*y+[30]*(n-y),equal_var=False,alternative='greater').pvalue)
for n,x,y in [(65,23,13),(53,28,18)]:
    print('segments',n,x,y,'p',stats.chi2_contingency([[x,n-x],[y,n-y]],correction=False).pvalue)
for zone in ('lo','hi'):
    for endpoint in [-10.04,-10.,-9.96]:
        lo,hi=(endpoint,2) if zone=='lo' else (-20,endpoint)
        print(zone,endpoint,'→','внедрять' if lo>-10 else ('не внедрять' if hi< -10 else 'неопределённо'))

chapter=root/'content/ch05'
page=(root/'site/ch05/09-project.html').read_text()
project=(chapter/'09-project.md').read_text()
preamble,transfer=project.split('## После проекта')
first,second,answers=transfer.split('## Практика')[0].split('<details>')
assert first.strip()==(doc/'transfer.md').read_text().split('\n',1)[1].strip()
assert (doc/'transfer-next.md').read_text().split('\n',1)[1].strip() in second
assert 'При лимите 10 ₽' in answers
assert '−12 до +2' not in preamble and '15 ₽' not in first
marker=['id="план-до-анализа"', 'id="примените-своё-правило"', 'id="project-review"', 'id="practice"']
marker += ['id="task-'+x+'"' for x in ('design','late','conversion','ratings','money','cities','chart','decision')]
marker += ['id="после-проекта"','<details>\n<summary>Второй сценарий','<details>\n<summary>Сверить после обеих попыток','class="next" href="test.html"']
assert sorted(marker,key=page.index)==marker
print('Порядок HTML',*marker)
assert 'data-next-section="после-проекта"' in page
if len(sys.argv)>1:
    pack=Path(sys.argv[1])
    plan=(pack/'design.md').read_text()
    lesson=(pack/'09-project.md').read_text()
    assert '−23' not in plan and 'c1-' not in plan and 'c1-' in lesson
    assert '−12 до +2' not in lesson and 'Второй сценарий' not in lesson
    assert 'c1 ' not in (pack/'open.txt').read_text()
    assert len(re.findall(r'^c\d+ ',(pack/'main.txt').read_text(),re.M))==13
    print('Выдача по частям. План отдельно, в практике нет переноса, вопрос перед тестом отдельно')
for test in (False,True):
    total=0
    longest=[]
    for p in sorted(chapter.glob('*.md')):
        if (p.stem=='test')!=test:
            continue
        for i,m in enumerate(re.findall(r'^::: quiz[^\n]*\n(.*?)^:::',p.read_text(),re.M|re.S),1):
            rows=re.findall(r'^- \[([x ])\] (.*)',m,re.M)
            assert len(rows)==4
            total+=1
            if max(len(v) for x,v in rows if x=='x')>max(len(v) for x,v in rows if x==' '):
                longest.append(f'{p.stem}/c{i}')
    print('Тест' if test else 'Уроки','однозначный выбор по длине',len(longest),'из',total,longest)
