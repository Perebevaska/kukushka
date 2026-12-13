"""From repo root: python -B docs/course-structure/ch15/expert.py [before-export.json]"""
import hashlib, json, os, shutil, sys, tempfile
from pathlib import Path
here = Path(__file__).resolve().parent
root = here.parents[2]
sys.path.insert(0, str(root/'site/assets'))
import harness
import numpy as np, pandas as pd, sklearn, matplotlib.pyplot as plt
tasks = {(r['lesson'].split('/')[-1].split('-')[0],r['id']):r for r in json.loads(
    (here/(sys.argv[1] if len(sys.argv)>1 else 'before-export.json')).read_text())
    if r['kind']=='task' and r['lesson'].startswith('ch15/')}
print('Environment',sys.version,pd.__version__,sklearn.__version__,np.__version__)
files = {p for t in tasks.values() for p in t['files']}
for p in sorted(files):
    print(p,hashlib.sha256((root/'site/data'/p).read_bytes()).hexdigest())
temp = Path('/tmp/ds15')
temp.mkdir(exist_ok=True)
results=[]
def run(key, label='author', exp=True, sub=None, append='', prefix=''):
    r=tasks[tuple(key.split('/'))]
    code=r['solution']
    if sub:
        assert sub[0] in code,sub
        code=code.replace(*sub)
    with tempfile.TemporaryDirectory(prefix='expert-',dir=temp) as d:
        os.chdir(d)
        for p in r['files']:
            shutil.copy(root/'site/data'/p,p)
        plt.close('all')
        result=harness.run(prefix+'\n'+code+'\n'+append, r['check'],r['setup'])
        os.chdir(root)
    ok=result['check']['passed']
    results.append((key,label,exp,ok))
    print(key,label,'expected',exp,'got',ok, '!' if exp!=ok else '',result['check']['msg'],result['error'] or '',flush=True)
    if label=='author' or key in ('06/package','06/profit'):
        print(result['out'][-750:])

def pairs():
    run('06/package','zero',sub=('call_limit = 150','call_limit = 0'))
    run('06/package','three',sub=('call_limit = 150','call_limit = 3'))
    run('06/package','train on early dates only',False,('fit(full[CAT + NUM], full["churn"])','fit(train[CAT + NUM], train["churn"])'))
    run('06/target','empty unknown',False,("index=active['client_id'].values","index=[]"))
    run('06/features','wrong feature IDs in delivered table',False,append='feat.index=feat.index[::-1]')
    run('06/profit','zero',sub=('call_limit = 150','call_limit = 0'))
    run('06/profit','three',sub=('call_limit = 150','call_limit = 3'))
    run('06/profit','keyed',sub=('R = test["revenue_90"]','test = test.set_index("client_id",drop=False).rename_axis("office").iloc[::-1]\nR = test["revenue_90"]'))
    run('06/profit','early sum changed',False,append='historical_budget[cutoff]+=100')
    run('06/profit','post-outcome change',False,append='calls=calls[:-1]')
    run('06/profit','rounded ranking',False,sub=('ranked = test.assign(expected_profit=exp)','ranked = test.assign(expected_profit=exp.round(-3))'))
    run('06/package','other control rows',sub=('head(20)','tail(20).iloc[::-1]'))
    for label,change in [('bad city','out.iloc[0,1]="Омск"'),('duplicate ID','out.iloc[0,0]=out.iloc[1,0]'),('wrong order','out=out.iloc[::-1]')]:
        run('06/package',label,False,append=change+'\nout.to_csv("call_list.csv",index=False)')
    run('06/package','wrong expected',False,append='golden.loc[0,"expected"]+=.01\ngolden.to_csv("golden.csv",index=False)')
    run('06/package','wrong class',False,sub=('type(model.steps[-1][1]).__name__','"RandomForestClassifier"'))
    run('06/package','missing class',False,sub=('"estimator_class": type(model.steps[-1][1]).__name__,',''))
    run('06/audit','reverse',append='tables=dict(reversed(tables.items()))')
    run('06/audit','all duplicate rows',False,append='n_dup_tickets*=2')
    run('06/target','reverse',append='original=build_target\ndef build_target(cutoff,months=3): return original(cutoff,months).iloc[::-1]')
    run('06/target','rolling months',False,sub=('pd.offsets.MonthEnd(months)','pd.DateOffset(months=months)'))
    run('06/features','reverse',sub=('return f','return f.iloc[::-1]'))
    run('06/features','wrong index',False,sub=('return f','f.index=f.index[::-1]\n    return f'))
    run('06/leak','sort whole rows',prefix='test=test.iloc[::-1].reset_index(drop=True)')
    run('06/leak','wrong cutoff',False,sub=('2025-12-31','2026-03-31'))
    run('06/models','reverse',append='oof=pd.Series(oof,index=train.index).iloc[::-1]')
    run('06/models','wrong labels',False,append='oof=pd.Series(oof,index=train.index[::-1])')
    run('01/golden','round trip precision',sub=('pd.read_csv("golden.csv")','pd.read_csv("golden.csv", float_precision="round_trip")'))
    run('01/golden','bad expected',False,append='golden.iloc[0,-1]+=.01\ngolden.to_csv("golden.csv",index=False)')
    run('01/release','reverse rows',sub=('pd.read_csv(golden_path)','pd.read_csv(golden_path).iloc[::-1]'))
    run('01/release','fixed path',False,sub=('pd.read_csv(golden_path)','pd.read_csv("golden.csv")'))
    run('01/contract','short message',sub=('незнакомые значения {new}','незнакомые значения'))
    run('01/contract','false problem',False,sub=('return problems','return problems + (["avg_check: ожидаются числа"] if any("city: незнакомые" in s for s in problems) else [])'))
    run('02/is-int','exact type',sub=('isinstance(x, int) and not isinstance(x, bool)','type(x) is int'))
    run('02/is-int','accept bool',False,sub=(' and not isinstance(x, bool)',''))
    run('02b/batch','custom index',sub=('return pd.DataFrame([predict_one(p) for p in payloads])','return pd.DataFrame(map(predict_one,payloads),index=range(3,len(payloads)+3))'))
    run('02b/batch','bad order',False,append='res["proba"]=res.proba.iloc[::-1].values')
    run('02b/tests','reverse cases',prefix='cases=cases[::-1]')
    run('02b/tests','bool',False,sub=(' or isinstance(v, bool)',''))
    run('03/log-csv','explicit columns',sub=('pd.DataFrame([run]).reindex(columns=columns)','pd.DataFrame([run],columns=columns)'))
    run('03/log-csv','position',False,sub=('.reindex(columns=columns)',''))
    run('03/paired','subtract',sub=('rf - lr','np.subtract(rf,lr)'))
    run('03/paired','shifted',False,sub=('rf - lr','rf - lr[::-1]'))
    run('03/reproduce','records',sub=('pd.DataFrame(rows)','pd.DataFrame.from_records(rows)'))
    run('03/reproduce','shifted score',False,append='check_df.loc[2,"reproduced"]+=.01')
    run('04/batch-job','reverse rows',sub=('out.to_csv','out.iloc[::-1].to_csv'))
    run('04/batch-job','reassigned proba',False,sub=('p.round(4)','p[::-1].round(4)'))
    run('04/idempotent','other count',sub=('int((allf["guest_id"].value_counts() > 1).sum())','allf.loc[allf.guest_id.duplicated(),"guest_id"].nunique()'))
    run('04/idempotent','wrong ID',False,append='allf.loc[0,"guest_id"]="ZZ"\nallf.to_csv("out/all_scores.csv",index=False)')
    run('05/slow','reverse rows',sub=('ax.scatter(part','part=part.iloc[::-1]\n    ax.scatter(part'))
    run('05/slow','one bad latency',False,sub=('for v, part in ok.groupby','ok=ok.copy()\nok.iloc[0,ok.columns.get_loc("latency_ms")]+=5\nfor v, part in ok.groupby'))
    run('05/guard','reverse reasons',sub=('return problems','return problems[::-1]'))
    run('05/guard','negative visits',False,sub=('row["visits_90d"] < 0','False'))
    run('05/kopecks','reverse',append='check_by_client=check_by_client.iloc[::-1]')
    run('05/kopecks','currency',False,append='ratio_32=ratio_32/100')
if __name__=='__main__':
    pairs()
    for key in tasks:
        run('/'.join(key))
    print('Total',len(results),'authors',len(tasks),'unexpected',[r for r in results if r[2]!=r[3]])
