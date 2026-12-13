"""Reapply the exact step-A programs to step-B checks. Argument: final export."""
from expert import tasks, here, json, results, run, pairs, sys, hashlib
old = {(r['lesson'].split('/')[-1].split('-')[0],r['id']):r for r in json.loads(
    (here/'before-export.json').read_text()) if r['kind']=='task'}
assert set(old) == set(tasks)
new = tasks.copy()
def digest(items):
    return hashlib.sha256(json.dumps(list(items.values()),ensure_ascii=False,sort_keys=True).encode()).hexdigest()
print('SHA256 canonical task rows',digest(old),digest(new))
print('Entries with changed solution',[k for k in old if old[k]['solution']!=new[k]['solution']])
for key in tasks:
    tasks[key]=dict(new[key],solution=old[key]['solution'])
print('A: original 56 probes with original expectations')
pairs()
print('B: original two threshold probes with original expectations')
run('01/versions','use raw threshold',True,sub=('round(float(np.sort(p11)[::-1][n10 - 1]), 3)','float(np.sort(p11)[::-1][n10 - 1])'))
run('01/versions','rounded changes audience',False,append='thr11=round(float(np.sort(p11)[::-1][n10 - 1]), 3)')
print('C: 57 original author answers. Original expectation True. New expected failure for rounded threshold only.')
for key in tasks:
    run('/'.join(key))
print('D: changed author solutions. Expect pass.')
tasks.update(new)
for key in tasks:
    if new[key]['solution'] != old[key]['solution']:
        run('/'.join(key),'revised')
print('E: historical programs. Both historical approvals should now be rejections. Minimal corrections should pass.')
for row in map(json.loads,(here/'previous.jsonl').read_text().splitlines()):
    if row['id'] not in ['04-deploy/parse-log','01-artifact/versions']:continue
    k=(row['id'].split('-')[0],row['id'].split('/')[1])
    tasks[k]=dict(new[k],solution=row['code'])
    run('/'.join(k),'November on revised check',False)
    substitution={'parse-log':('lines=True','lines=True,dtype={"model_version":str}'),
                  'versions':('round(np.sort(p11)[-n10],3)','np.sort(p11)[-n10]')}[k[1]]
    run('/'.join(k),'November corrected',True,substitution)
tasks.update(new)
print('F: new regression pairs. Keyed versions and a reordered deterministic full fit should pass.')
run('04/parse-log','rows with keys',True,append='log=log.iloc[::-1].reset_index(drop=True)\npayload_df=pd.json_normalize(log.payload.tolist())')
run('04/parse-log','only versions changed',False,append='log["model_version"]=log.model_version.iloc[::-1].values')
run('05/timeline','version as float',False,append='log["model_version"]=log.model_version.astype(float)')
run('05/rollback','permuted complete matrix',True,append='campaign_share=campaign_share.iloc[::-1,::-1]')
run('05/rollback','only column names',False,append='campaign_share.columns=campaign_share.columns[::-1]')
run('06/profit','one rouble more',False,append='profit_model+=1')
run('06/package','reordered forest',True,sub=('model = make_pipeline(_pre(), LogisticRegression(max_iter=2000))','from sklearn.ensemble import RandomForestClassifier\nfull=full.iloc[::-1]\nfit_rows=full[["client_id","cutoff"]]\nmodel = make_pipeline(_pre(), RandomForestClassifier(n_estimators=7,random_state=42))'),append='passport["model"]="forest"\njson.dump(passport,open("passport.json","w"))')
run('06/package','invalid fit keys',False,append='fit_rows=full.iloc[:-1][["client_id","cutoff"]]')
print('Comparisons',len(results),'original expectations differing from actual',[x for x in results if x[2]!=x[3]])
