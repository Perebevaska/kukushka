"""Независимая сверка проекта. Запуск из корня с каталогом выдачи и второй историей."""
from pathlib import Path
import json
import re
import sys
import hashlib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import train_test_split, KFold

here = Path(__file__).parent
files = Path('site/data')


def verify_issued(folder):
    totals = [0, 0, 0]
    for lesson in json.loads((here / 'before.json').read_text()):
        name = lesson['lesson']
        md = (folder / (name + '.md')).read_text()
        tasks = re.findall(r'^## ([\w-]+) \|', md, flags=re.M)
        questions = re.findall(r'^([cq]\d+[\w-]*) ', md, flags=re.M)
        assert tasks == lesson['tasks'], (name,tasks)
        assert questions == lesson['questions'], (name,questions)
        totals[0] += len(tasks)
        totals[1] += len([q for q in questions if q[0]=='q'])
        totals[2] += len([q for q in questions if q[0]=='c'])
    for p in folder.iterdir():
        assert not p.is_symlink() and p.suffix in {'.txt','.md'}
        assert not re.search(r'^### (setup|check|hint|solution|explain)|\[x\]|<details|assert need\(',p.read_text(),re.M),p
    assert not re.search('^c[0-9]',(folder/'open.txt').read_text(),re.M)
    assert len(re.findall(r'^c\d+ ',(folder/'main.txt').read_text(),re.M)) == 15
    assert not (folder/'extra.txt').read_text().strip()
    return dict(tasks=totals[0],predict=totals[1],quiz=totals[2]-15,test=15)


def transfer():
    result = {}
    for period in ('history','current'):
        data = pd.read_csv(files / f'churn_queue_{period}.csv').set_index('guest_id')
        assert len(data) == 100 and data.index.is_unique
        assert ('churned' in data) == (period=='history')
        out = {'over45':int(data.days_since_last.gt(45).sum())}
        for score in ('risk','days_since_last'):
            keys = sorted(data.index,key=lambda i:(-data.loc[i,score],i))
            check = data.iloc[::-1].sort_values([score,'guest_id'],ascending=[False,True])
            assert keys == check.index.to_list()
            out[score] = dict(ids=keys[:10],next=keys[10],edge=data.loc[keys[9:11],score].tolist())
            if period=='history':
                out[score]['hits'] = int(data.loc[keys[:10],'churned'].sum())
        result[period] = out
    return result


def compare(folder, submission=None):
    g = pd.read_csv(folder/'guests_churn.csv').set_index('guest_id')
    dates = pd.read_csv(folder/'guests_churn_dates.csv').set_index('guest_id')
    fresh = pd.read_csv(folder/'guests_current.csv').set_index('guest_id')
    assert set(dates.index)==set(g.index) and not set(g.index).intersection(fresh.index)
    assert all(f.index.is_unique for f in (g,dates,fresh))
    x = g.drop(columns=['churned','card_blocked']).fillna({'avg_check':0})
    y = g.churned
    new = fresh[x.columns].fillna({'avg_check':0})
    dev, test = train_test_split(x,test_size=.25,random_state=42,stratify=y)
    models = {str(d):DecisionTreeClassifier(max_depth=d,random_state=0) for d in range(1,11)}
    models.update(forest=RandomForestClassifier(n_estimators=100,min_samples_leaf=3,random_state=0),
                  logistic=LogisticRegression(max_iter=2000))

    def top(d,scores):
        ordered = d.assign(score=scores).sort_values(['score','guest_id'],ascending=[False,True])
        return ordered.index[:len(d)//10]

    def encode(d,ref=None):
        frame = pd.get_dummies(d,dtype=int)
        return frame if ref is None else frame.reindex(columns=ref.columns,fill_value=0)

    counts = {name:[] for name in [*models,'rule']}
    acc = {name:0 for name in models}
    limits = []
    for a,b in KFold(5,shuffle=True,random_state=42).split(dev):
        train = encode(dev.iloc[a])
        hold = encode(dev.iloc[b], train)
        limits.append(int(hold.days_since_last.gt(45).sum()))
        for name,est in models.items():
            est.fit(train,y[train.index])
            acc[name] += int((est.predict(hold)==y[hold.index]).sum())
            counts[name].append(int(y[top(hold,est.predict_proba(hold)[:,1])].sum()))
        counts['rule'].append(int(y[top(hold,hold.days_since_last)].sum()))
    # При равенстве — меньшая глубина, затем лес, затем логистическая регрессия.
    priority = list(models)
    if submission is not None:
        # В плане учащегося приоритет логистической регрессии выше леса.
        priority[-2:] = ['logistic','forest']
    choice = max(priority,key=lambda m:sum(counts[m]))
    train = encode(dev)
    model = models[choice].fit(train,y[train.index])
    preds = model.predict_proba(encode(test,train))[:,1]
    selected = top(test,preds)
    other = top(test,test.days_since_last)
    hits = [int(y[k].sum()) for k in (selected,other)]
    minimum = 1 if submission is None else 3
    pilot = choice if hits[0] - hits[1] >= minimum else 'rule'
    ids = top(new, new.days_since_last if pilot=='rule' else model.predict_proba(encode(new,train))[:,1])
    assert len(ids)==len(set(ids))==240 and set(ids)<=set(fresh.index)
    if submission is not None:
        names = pd.read_csv(here/'student'/submission)
        assert names.columns.tolist() == ['guest_id']
        assert names.guest_id.tolist() == list(ids)
        if submission == 'guests_for_campaign.csv':
            notebook = json.loads((here/'student/churn.ipynb').read_text())
            output = ''.join(''.join(o.get('text','')) for c in notebook['cells'] for o in c.get('outputs',[]))
            history = re.findall(r'^ *[0-9]+ +(G-[0-9]+) +(G-[0-9]+) *$', output, re.M)
            assert history == list(zip(selected, other))
        else:
            report = (here/'student/changed.md').read_text()
            for model_key, title in [('2','Дерево глубины 2'), ('3','Дерево глубины 3'),
                                     ('logistic','Логистическая регрессия'), ('forest','Лес'), ('rule','Давность')]:
                line = next(line for line in report.splitlines() if line.startswith('| '+title+' |'))
                assert list(map(int,line.split('|')[2:-1])) == counts[model_key]+[sum(counts[model_key])]
    return dict(over45=limits,cv={k:sum(v) for k,v in counts.items()},rule_by_fold=counts['rule'],
                by_accuracy=max(acc,key=acc.get),choice=choice,hits=hits,rule_last=other[-1],
                pilot=pilot,new_count=len(ids),sha256=hashlib.sha256('\n'.join(ids).encode()).hexdigest())


if __name__ == '__main__':
    result = dict(env=[sys.version.split()[0],sklearn.__version__,pd.__version__,np.__version__],
                  issued=verify_issued(Path(sys.argv[1])),transfer=transfer(),
                  original=compare(files),variant=compare(Path(sys.argv[2])))
    if (here/'student/changed.md').is_file():
        for key,folder,name in [('original',files,'guests_for_campaign.csv'),
                                ('variant',Path(sys.argv[2]),'changed-list.csv')]:
            assert compare(folder,name) == result[key]
        for phase in ('history','current'):
            filename = 'transfer.md' if phase == 'history' else 'transfer-next.md'
            answer = (here/'student'/filename).read_text()
            for metric in (['risk','days_since_last'] if phase == 'history' else ['risk']):
                assert ', '.join(result['transfer'][phase][metric]['ids']) in answer
        print("План +3, обе исторические очереди, два декабрьских CSV и перенос подтверждены.")
    (here/'review-project.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(result)
