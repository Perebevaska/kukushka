"""Run checker probes on an export; print one JSON record per trial."""
from pathlib import Path
import json
import os
import sys
import tempfile

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT / 'site/assets'))
import harness

tasks = {item['id']:item for item in json.loads(Path(sys.argv[1]).read_text())
         if item['lesson'].startswith('ch13/') and item['kind']=='task'}
if len(sys.argv)>2:
    # Freeze all source programs. Only the setup and checks come from the final export.
    baseline = {item['id']:item for item in json.loads(Path(sys.argv[2]).read_text())
                if item['lesson'].startswith('ch13/') and item['kind']=='task'}
    assert set(baseline)==set(tasks)
    for k in tasks:
        tasks[k]['solution'] = baseline[k]['solution']
os.chdir(ROOT / 'site/data')
results = []

def run(key, case, expected=True, old=None, new='', suffix='', prefix=''):
    task = tasks[key]
    code = task['solution']
    if old is not None:
        assert old in code,(key,case,old)
        code = code.replace(old,new,1)
    code = prefix+'\n'+code+'\n'+suffix
    got = harness.run(code, task['check'], task['setup'])
    passed = got['check']['passed']
    result = dict(lesson=task['lesson'],id=key,case=case,expected=expected,passed=passed,
                  output=got['out'][:700] if case=='author' else '',msg=got['check']['msg'],error=got['error'])
    print(json.dumps(result,ensure_ascii=False),flush=True)
    results.append(result)

for key in tasks:
    run(key,'author')
run('bigrams','unique keys',True,'set(zip(tokens, tokens[1:]))','list(dict.fromkeys(zip(tokens, tokens[1:])))')
run('bigrams','count occurrences',False,'set(zip(tokens, tokens[1:]))','list(zip(tokens, tokens[1:]))')
run('lemma-fix','weighted',True,'c = Counter(fixes.get(to_lemma[w], to_lemma[w]) for t in r["text"] for w in tokenize(t))',
    "c = Counter(lem.groupby(lem.lemma.replace(fixes))['count'].sum().to_dict())")
run('lemma-fix','uncorrected',False,'fixes.get(to_lemma[w], to_lemma[w])','to_lemma[w]')
run('keywords','reverse ties',True,'np.argsort(-row, kind="stable")','np.argsort(row, kind="stable")[::-1]')
run('keywords','allow zero',False,' if row[j] > 0','')
run('train-only','separate fit',True,'tf.fit_transform(text_train)','tf.fit(text_train).transform(text_train)')
run('train-only','leak',False,'tf.fit_transform(text_train)','tf.fit(r.text).transform(text_train)')
run('recall95','grid',True,'np.arange(0.05, 0.96, 0.01)','[i/100 for i in range(5,96)]')
run('recall95','validation count',False,suffix='test_flagged = n_flagged')
run('recall95','validation scores',False,'model.predict_proba(X_test)[:,1]','p')
run('vote','keys',True,suffix='vote=vote.iloc[::-1]')
run('vote','shift',False,suffix='vote.index=vote.index[::-1]')
run('nearest','normalized',True,'a @ b / (np.linalg.norm(a) * np.linalg.norm(b))','(a / np.linalg.norm(a)) @ (b / np.linalg.norm(b))')
run('nearest','self',False,' if w != "кофе"','')
run('char-search','lexsort',True,'np.argsort(-sim, kind="stable")','np.lexsort((np.arange(len(sim)),-sim))')
run('char-search','swap',False,suffix='top_words,top_chars=top_chars,top_words')
run('truncate','copy',True,'return ids if len(ids) <= max_len else ids[:max_len - 1] + [SEP]',
    'return list(ids[:max_len - 1]) + [ids[-1]] if len(ids)>max_len else ids.copy()')
run('truncate','lost SEP',False,'ids[:max_len - 1] + [SEP]','ids[:max_len]')
run('masked-pool','select',True,'(H * mask[:, :, None]).sum(axis=1) / mask.sum(axis=1, keepdims=True)',
    'np.array([x[m.astype(bool)].mean(0) for x,m in zip(H,mask)])')
run('masked-pool','no mask',False,'(H * mask[:, :, None]).sum(axis=1) / mask.sum(axis=1, keepdims=True)','H.mean(axis=1)')
run('parse-llm','one-based',True,suffix='parsed.index+=1')
run('parse-llm','lost food',False,'not in TOPICS','not in set(TOPICS)-{"еда"}')
run('llm-cost','total chars',True,'sum((len(PROMPT) + len(t)) / 3 for t in new["text"])',
    '(len(PROMPT)*len(new)+new.text.str.len().sum())/3')
run('llm-cost','once',False,'sum((len(PROMPT) + len(t)) / 3 for t in new["text"])',
    '(len(PROMPT)+new.text.str.len().sum())/3')
run('llm-check','reverse topics',True,suffix='recall_by_topic=recall_by_topic.iloc[::-1]')
run('llm-check','discard invalid',False,suffix='acc_llm=round(float(ok[valid].mean()),3)')
run('llm-check','lost rows',False,prefix='''answers=pd.Series(llm_topic)
keep=answers.isin(TOPICS)
check=check[keep].reset_index(drop=True)
llm_topic=answers[keep].tolist()''')
run('llm-same','paired se',True,'paired.sem()','paired.std(ddof=1)/len(paired)**.5')
run('llm-same','independent',False,'paired.sem()','(ok_llm.sem()**2+ok_model.sem()**2)**.5')
run('models','keys',True,suffix='text_quality=text_quality.iloc[::-1,::-1]\ngroup_test_ids=group_test_ids[::-1]')
run('models','wrong group',False,suffix='text_quality.index=text_quality.index[::-1]')
run('rare','keys',True,suffix='f1_by_topic=dict(reversed(list(f1_by_topic.items())))')
run('rare','weighted',False,'average="macro"','average="weighted"')
run('score','keys',True,suffix='n=n.iloc[::-1]')
run('score','misaligned',False,suffix='n["review_id"]=n.review_id.to_numpy()[::-1]')
run('score','fraction',False,suffix='n["neg"]=n.neg+n.p_neg/2')
run('shops','pivot',True,'n.groupby(["shop_id", "period"])["neg"].mean().unstack()',
    'n.pivot_table(index="shop_id",columns="period",values="neg",aggfunc="mean")')
run('shops','dedup',False,prefix='n=n.drop_duplicates("text").copy()')
run('weekly','bars only',True,'''ax = weekly.plot(figsize=(9, 4), color="lightgray", legend=False)
weekly[focus_shop].plot(ax=ax, color="crimson", lw=3, label=focus_shop)''',
    '''weekly=weekly.iloc[::-1]
fig,ax=plt.subplots()
ax.bar(weekly.index.to_pydatetime(),weekly[focus_shop].to_numpy(),width=4,label=focus_shop)''')
run('weekly','wrong date',False,suffix='weekly.index=weekly.index+pd.Timedelta(days=7)')
run('weekly','one point',False,suffix='y=ax.lines[-1].get_ydata().copy()\ny[0]+=.01\nax.lines[-1].set_ydata(y)')
run('weekly','dedup',False,prefix='n=n.drop_duplicates("text").copy()')
run('why','keys',True,suffix='kzn=kzn.iloc[::-1,::-1]\nothers=others.iloc[::-1,::-1]')
run('why','other shop',True,'change_date,focus_shop=_weeks.diff().stack().idxmax()',"""focus_shop='TMN-1'
change_date=_weeks[focus_shop].diff().idxmax()""")
run('why','mislabel',False,suffix='kzn.index=kzn.index[::-1]')
run('why','wrong quote ID',False,suffix='quote_ids[0]=n.iloc[0].review_id')
run('why','discard shop',False,prefix='n=n[n.shop_id!="UFA-1"].copy()')
run('adjust','keys',True,suffix='audit=audit.iloc[::-1,::-1]')
run('adjust','position',False,"n.merge(gold[['review_id','complaint']],on='review_id',validate='one_to_one')","n.assign(complaint=gold.complaint)")
run('adjust','read with index',True,'''gold = pd.read_csv('reviews_new_gold.csv')
labeled = n.merge(gold[['review_id','complaint']],on='review_id',validate='one_to_one')''','''gold = pd.read_csv('reviews_new_gold.csv',index_col='review_id')
labeled = n.join(gold[['complaint']],on='review_id',how='inner',validate='one_to_one')''')
with tempfile.TemporaryDirectory(prefix='exp-gold-') as tmp:
    orig = Path.cwd()
    for filename in ['reviews_text.csv','reviews_new.csv']:
        (Path(tmp)/filename).symlink_to(orig/filename)
    pd.read_csv('reviews_new_gold.csv').sample(frac=.25,random_state=29).to_csv(Path(tmp)/'reviews_new_gold.csv',index=False)
    os.chdir(tmp)
    try:
        run('adjust','subset')
        run('adjust','wrong denominator',False,suffix="""audit['manual']=audit.complaints/n.loc[n.shop_id=='KZN-2'].groupby('period').size()""")
    finally:
        os.chdir(orig)
print(len(results), [(t['id'],t['case'],t['msg']) for t in results if t['expected']!=t['passed'] or t['error']],file=sys.stderr)
