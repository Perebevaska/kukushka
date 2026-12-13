"""Из корня курса. Проверка сдач в одноразовых папках без изменения исходников."""
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import runpy
import shutil
import sqlite3
import subprocess
import sys
import tempfile

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.model_selection import GroupKFold, cross_val_predict

HERE=Path(__file__).resolve().parent
DATA=HERE.parents[2]/'site/data'
DATES=['2025-09-30','2025-12-31','2026-03-31','2026-06-30','2026-09-30']
SQL=runpy.run_path(str(HERE/'review-data.py'))
def sha(path, alg='sha256'):
    return hashlib.new(alg,path.read_bytes()).hexdigest()

def issue(route,folder):
    origin=HERE/route
    chronology=[json.loads(line) for line in (origin/'chronology.jsonl').read_text().splitlines()]
    for row in chronology:
        assert sha(origin/row['file'])==row['sha256'],row['file']
    print(route,'Контрольные суммы этапов',len(chronology))
    for file in sorted((origin/'project').rglob('*')):
        if file.is_file() and '__pycache__' not in file.parts:
            if file.suffix in {'.joblib','.ipynb','.py'}:
                print(file.relative_to(origin),sha(file))
    shutil.copytree(origin/'project',folder)
    (folder/'data').mkdir(exist_ok=True)
    shutil.copy2(DATA/'office.db',folder/'data/office.db')
    for line in (folder/'requirements.txt').read_text().splitlines():
        name,version=line.strip().split('==')
        assert importlib.metadata.version(name)==version
    os.chdir(folder)
    sys.path.insert(0,str(folder))

def cli(*args,fail=False):
    result=subprocess.run([sys.executable,'-B','score.py',*args],capture_output=True,text=True)
    print('score.py',*args,'=>',result.returncode,result.stdout.strip() or result.stderr.strip().splitlines()[-1])
    assert bool(result.returncode)==fail,result.stderr
    return result.stdout

def frame(actual,expected):
    pd.testing.assert_frame_equal(actual.sort_index(axis=1).sort_index(),expected.sort_index(axis=1).sort_index(),
                                  check_exact=False,atol=1e-8,rtol=0,check_dtype=False)

def verify(route):
    from src.features import build_features,build_target,load_tables
    root=Path('models/office_churn/1.0')
    source=Path('data/office.db')
    db=SQL['source'](source)
    tables=load_tables(source)
    model=joblib.load(root/'model.joblib')
    card=json.loads((root/'passport.json').read_text())
    for alg in ('sha256','md5'):
        assert card['data_'+alg]==sha(source,alg)
    assert card['python']==platform.python_version()
    assert card['sklearn']==importlib.metadata.version('scikit-learn')
    assert card['train_cutoffs']==DATES[:4] and card['cutoff']==DATES[4] and card['version']=='1.0'
    assert card['estimator_class']==type(model[-1]).__name__
    assert card['features']==list(model.feature_names_in_) and set(card['feature_types'])==set(card['features'])
    assert card['call_limit']==150 and card['n_calls']==65 and card['expected_profit']==443403
    columns=card['features']
    panel=[]
    for date in DATES:
        f=SQL['features'](db,date)
        frame(build_features(tables,date),f)
        y=build_target(tables,date)
        assert sorted(y.index)==sorted(f.index)
        if date==DATES[-1]:
            assert y.isna().all()
        else:
            labels=SQL['labels'](db,date)
            np.testing.assert_array_equal(y.loc[labels.index],labels)
            panel.append(f.assign(cutoff=date,churn=labels))
        print(date,len(f),'признаки SQL',len(f.columns),'метки',y.count())
    early=pd.concat(panel[:3]).reset_index()
    read=lambda name:pd.read_csv('reports/'+name+'.csv')
    frame(early.set_index(['cutoff','client_id']),read('early_sample').set_index(['cutoff','client_id']))
    june=panel[3].drop(columns=['cutoff','churn'])
    saved=read('june_features').set_index('client_id')
    if 'cutoff' in saved:
        assert saved.pop('cutoff').eq(DATES[3]).all()
    frame(june,saved)
    foldmap=read('early_folds').set_index('client_id').fold
    assert foldmap.index.is_unique and set(foldmap.index)==set(early.client_id)
    folds=list(GroupKFold(5).split(early,groups=early.client_id))
    for i,(tr,va) in enumerate(folds,1):
        assert set(early.client_id.iloc[tr]).isdisjoint(early.client_id.iloc[va])
        assert (foldmap.loc[early.client_id.iloc[va]]==i).all()
    key=['cutoff','client_id']
    pred=cross_val_predict(clone(model),early[columns],early.churn,cv=folds,method='predict_proba')[:,1]
    frame(early[key+['churn']].assign(p=pred).set_index(key), read('early_oof').set_index(key))
    frozen=joblib.load('model/model.joblib')
    jp=clone(model).fit(early[columns],early.churn).predict_proba(june[columns])[:,1]
    np.testing.assert_allclose(jp,frozen.predict_proba(june[columns])[:,1],rtol=0,atol=1e-9)
    frame(pd.DataFrame({'p':jp},index=june.index),read('june_predictions').set_index('client_id'))
    q=SQL['ranked'](june,jp,150)
    assert list(q.index)==read('june_queue').client_id.tolist()
    print('OOF',len(pred),'офисов',len(foldmap),'июнь',len(jp),'уходы',panel[3].loc[q.index,'churn'].sum())
    SQL['money'](q,panel[3].loc[q.index,'churn'])
    allrows=pd.concat(panel)
    assert len(allrows)==card['train_rows']==3244
    reference=clone(model).fit(allrows[columns],allrows.churn)
    np.testing.assert_allclose(model.predict_proba(f[columns]),reference.predict_proba(f[columns]),rtol=0,atol=1e-9)
    gold=root/'golden.csv'
    orig=gold.read_bytes()
    g=pd.read_csv(gold).set_index('client_id')
    frame(g[columns],f.loc[g.index,columns])
    error=abs(reference.predict_proba(g[columns])[:,1]-g.expected)
    assert len(g)==20 and g.index.is_unique and error.max()<=1e-9
    print('Прогнозы после переобучения',len(f),'контрольные',len(g),'макс. отклонение',error.max())
    args=['--verify-golden'] if route=='full' else ['--cutoff',DATES[-1],'--output','reproduced/check.csv']
    g=g.iloc[::-1].copy()
    g.to_csv(gold)
    cli(*args)
    g.iloc[0,g.columns.get_loc('expected')]+=.01
    g.to_csv(gold)
    cli(*args,fail=True)
    gold.write_bytes(orig)
    def score(name,limit=150,base=source):
        d=SQL['source'](base)
        inputs=SQL['features'](d,DATES[-1])
        q=SQL['ranked'](inputs,reference.predict_proba(inputs[columns])[:,1],limit)
        outfile=Path('reproduced/'+name+'.csv')
        params=['--cutoff',DATES[-1],'--output',str(outfile)]
        if limit!=150:params+=['--call-limit',str(limit)]
        if base!=source:
            params+=['--db',str(base)]
            if route=='full':params.append('--allow-different-db')
        text=cli(*params)
        assert list(map(int,re.findall(r'\d+',text)))==[len(q),round(q.expected.sum())]
        expected=q[['city']].assign(p_churn=q.p.round(3),exp_profit=q.expected.round()).reset_index()
        got=pd.read_csv(outfile)
        assert list(got.columns)==list(expected.columns)
        frame(got,expected)
        if name in ('main','k3'):
            report=Path('reports/call_list_2026-09-30'+('_k3' if name=='k3' else '')+'.csv')
            assert outfile.read_bytes()==report.read_bytes()
        print(name,list(q.index[:4]))
        SQL['money'](q,q.p)
        return q
    score('main')
    score('k3',3)
    score('k0',0)
    # Изменённый срез после июня (не затрагивает сохранённые признаки).
    changed=Path('data/changed.db')
    shutil.copy2(source,changed)
    with sqlite3.connect(changed) as conn:
        ct=conn.execute("DELETE FROM orders WHERE client_id='C1263' AND order_date>'2026-06-30'").rowcount
    print('Удалено поздних заказов C1263 в копии',ct)
    frame(build_features(load_tables(changed),DATES[3]),june)
    assert 'C1263' not in score('changed',3,changed).index
    equal=Path('data/equal.db')
    shutil.copy2(source,equal)
    with sqlite3.connect(equal) as conn:
        for new_id in ('Z003','Z002','Z001'):
            for table in ('clients','contracts','orders','tickets','invoices'):
                cols=[x[1] for x in conn.execute('PRAGMA table_info('+table+')')]
                expr=[':cid' if c=='client_id' else ':cid||'+c if c.endswith('_id') else c for c in cols]
                conn.execute(f"INSERT INTO {table} SELECT {','.join(expr)} FROM {table} WHERE client_id='C0115'",{'cid':new_id})
    assert score('equal',3,equal).index.to_list()==['C0115','Z001','Z002']
    assert json.loads((root/'passport.json').read_text())==card
    toy=pd.DataFrame({'client_id':list('BAC'),'revenue_90':[90000,90000,90001],'p':[.2]*3})
    if route=='core':
        from src.policy import score_calls,choose_queue
        ids=choose_queue(score_calls(toy),2).client_id
    else:
        from src.modeling import call_queue
        ids=call_queue(toy,2).client_id
    assert ids.to_list()==['C','A']
    print('Суммы до округления и равенство на двух местах',ids.to_list())

def notebook(path):
    from contextlib import redirect_stdout
    import io
    ns={'__name__':'__main__'}
    n=0
    for cell in json.loads(path.read_text())['cells']:
        if cell['cell_type']=='code':
            n+=1
            with redirect_stdout(io.StringIO()):
                exec(compile(''.join(cell['source']),str(path)+'#'+str(n),'exec'),ns)
    print(path,n,'кодовых ячеек в новом процессе')
    return ns

def incident(folder):
    shutil.copytree(HERE/'full/incident',folder)
    os.chdir(folder)
    Path('data').mkdir()
    for name in ('guests_churn.csv','service_log.jsonl'):
        shutil.copy2(DATA/name,'data')
    ns=notebook(Path('service_project.ipynb'))
    log=pd.read_json('data/service_log.jsonl',lines=True,dtype={'model_version':str}).set_index('request_id')
    assert len(log)==1763 and log.index.is_unique
    assert 'delivery_share' not in log.loc['q-001444','payload']
    assert log.loc['q-000996','payload']['avg_check']==33800 and log.loc['q-000996','status']==200
    print('HTTP',log.status.value_counts().to_dict())
    print('Доля решений',ns['campaign_share'].loc['app 3.2'].to_dict())
    for x in ['rollback_harm','rejected_32','best_small']:
        print(x,ns[x])
    assert (ns['rollback_harm'],ns['rejected_32'],ns['best_small'])==(155,332,60)
    # Сопоставление с моделью карточки на всех размеченных анкетах.
    sample=ns['P'].query("client=='app 3.2'")[ns['X'].columns]
    fixed=sample.assign(avg_check=sample.avg_check/100)
    for indices in [ns['X_train'].index,ns['X'].index]:
        m=clone(ns['v10']).fit(ns['X'].loc[indices],ns['y'].loc[indices])
        a,b=[m.predict_proba(frame)[:,1]>=1/3 for frame in (sample,fixed)]
        print('Обучение',len(indices),'успешных',len(sample),'участие',sum(a),sum(b),'переход',sum(a&~b))
        assert sum(a&~b)==(155 if len(indices)==1800 else 286)

if __name__=='__main__':
    route=sys.argv[1]
    with tempfile.TemporaryDirectory() as work:
        folder=Path(work)/'copy'
        if route=='incident':
            incident(folder)
        else:
            issue(route,folder)
            verify(route)
            nb=subprocess.run([sys.executable,'-B','-c',
                f"import runpy; r=runpy.run_path({str(Path(__file__).resolve())!r}); r['notebook'](r['Path']('final_project.ipynb'))"],check=True)
        print(route,'OK')
