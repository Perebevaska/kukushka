"""Independent audit of chapter 13, run from project root, no writes to the data folder."""
import collections
import platform
import random
import re
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, cohen_kappa_score, confusion_matrix, f1_score
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.pipeline import make_pipeline

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / 'site/data'
sys.path.insert(0, str(ROOT / 'tools'))
import gen_data
import gen_labels

print(platform.python_version(), np.__version__, pd.__version__, sklearn.__version__)
r = pd.read_csv(DATA / 'reviews_text.csv', index_col='review_id')
n = pd.read_csv(DATA / 'reviews_new.csv', parse_dates=['date'], index_col='review_id')
assert r.index.intersection(n.index).empty
for frame in (r, n):
    assert frame.index.is_unique and not frame.isna().any().any()
    print('rows, unique texts, shops', len(frame), frame.text.nunique(), frame.shop_id.nunique())
print('historical duplicates with conflicting target', r.assign(low=r.rating.le(3)).groupby('text')[['low','topic']].nunique().gt(1).sum())
print('rating', r.rating.value_counts().sort_index().to_dict(), 'topic', r.topic.value_counts().to_dict())
print('days', n.date.min(), n.date.max(), n.date.nunique(), 'seen rows', n.text.isin(r.text).sum(),
      'seen distinct', len(set(r.text) & set(n.text)))
tokens = collections.Counter(re.findall('[а-яё]+', ' '.join(r.text).lower()))
lem = pd.read_csv(DATA / 'review_lemmas.csv', index_col='word')
assert lem.index.is_unique and lem['count'].to_dict()==tokens
print('words, tokens, lemmas, missing', len(tokens), sum(tokens.values()), lem.lemma.nunique(), lem.isna().sum().to_dict())
print(lem[(lem.known==0) & (lem['count']>=30)])
lab = pd.read_csv(DATA / 'review_labels.csv')
ref = pd.read_csv(DATA / 'review_gold.csv', index_col='review_id')
wide = lab.pivot(index='review_id',columns='annotator',values='label')
assert not wide.isna().any().any() and ref.index.is_unique and ref.index.isin(wide.index).all()
assert ref.label.equals(r.loc[ref.index,'topic'])
print('votes, topics per id, correct on gold',wide.shape,wide.nunique(axis=1).value_counts().to_dict(),wide.loc[ref.index].eq(ref.label,axis=0).sum().to_dict())
for a,b in [('аня','борис'),('аня','вика'),('борис','вика')]:
    print('kappa', a,b,cohen_kappa_score(wide[a],wide[b]))

def model(weight=None):
    return make_pipeline(TfidfVectorizer(ngram_range=(1,2)),LogisticRegression(class_weight=weight,max_iter=1000))

gt, gv = next(GroupShuffleSplit(n_splits=1,test_size=.25,random_state=42).split(r,groups=r.text))
assert set(r.text.iloc[gt]).isdisjoint(r.text.iloc[gv])
low = (r.rating<=3).astype(int)
for name, target in [('sent',low),('topic',r.topic)]:
    train,test = train_test_split(r.index,random_state=42,test_size=.25,stratify=target)
    seen = r.loc[test,'text'].isin(r.loc[train,'text'])
    for group,i,j in [('all',train,test),('repeat',train,test[seen]),('new',train,test[~seen]),('group',r.index[gt],r.index[gv])]:
        p = model().fit(r.loc[i,'text'],target[i]).predict(r.loc[j,'text'])
        print(name,group,len(j),np.mean(p==target[j]),f1_score(target[j],p,average='macro',labels=sorted(target.unique()),zero_division=0))
        if group=='all' and name=='sent':
            tn,fp,fn,tp = confusion_matrix(target[j],p).ravel()
            old_tpr,old_fpr = tp/(tp+fn),fp/(tn+fp)
            print('old tn fp fn tp tpr fpr',tn,fp,fn,tp,old_tpr,old_fpr)
        if group=='all' and name=='topic':
            for weight in [None,'balanced']:
                pred = model(weight).fit(r.loc[i,'text'],target[i]).predict(r.loc[j,'text'])
                print(weight, classification_report(target[j],pred,digits=4))
                rare = target[j].value_counts().idxmin()
                print('rare',rare,(pred==rare).sum(),(target[j]==rare).sum())
    fitted = model().fit(r.text,target)
    query = n.text.sample(frac=1,random_state=7)
    values = fitted.predict_proba(query)[:,1] if name=='sent' else fitted.predict(query)
    n[name] = pd.Series(values, index=query.index)

n['signal'] = n.sent.ge(.5)
n['week'] = n.date - pd.to_timedelta(n.date.dt.weekday,unit='D')
print('monthly', n.groupby(['shop_id',n.date.dt.month]).signal.agg(['sum','size','mean']))
print('October onward', n.date.ge('2026-10-01').sum())
def choose(frame):
    week = frame.groupby(['shop_id','week']).signal.agg(['sum','size','mean'])
    week['diff'] = week.groupby(level=0)['mean'].diff()
    ok = week['size'].ge(30) & week.groupby(level=0)['size'].shift().ge(30)
    key = week.loc[ok,'diff'].idxmax()
    print('jump',key,week.loc[key[0]],'min group',week['size'].min())
    return key

shop, date = choose(n)
n['after'] = n.date.ge(date)
here = n[n.shop_id==shop]
for unit,sub in [('all',here),('not seen',here[~here.text.isin(r.text)]),('others',n[n.shop_id!=shop])]:
    print(unit,sub.groupby('after').signal.agg(['sum','size','mean']))
    print(pd.crosstab(sub.loc[sub.signal,'topic'],sub.loc[sub.signal,'after']))
    print('unique within period',sub.drop_duplicates(['text','after']).groupby('after').signal.agg(['sum','size','mean']))
topic = pd.crosstab(here.topic[here.signal],here.after[here.signal],normalize='columns')
winner = (topic[True]-topic[False]).idxmax()
print('topic growth',winner,topic)
print(here[here.signal & here.after & here.topic.eq(winner)].nlargest(6,'sent').to_string())
print('before and after cross match',here.loc[here.after,'text'].isin(here.loc[~here.after,'text']).sum())
print('old adjustment',(here.groupby('after').signal.mean()-old_fpr)/(old_tpr-old_fpr))
# Swap the first two full weeks of October for this shop before looking at labels.
changed = n.copy()
a = (n.shop_id==shop) & (n.week==date)
b = (n.shop_id==shop) & (n.week==date+pd.Timedelta(days=7))
changed.loc[a,['week','date']] += pd.Timedelta(days=7)
changed.loc[b,['week','date']] -= pd.Timedelta(days=7)
choose(changed)
# Shrink the spike week to two positive rows.
keep = n[a & n.signal].head(2).index
choose(n[~a | n.index.isin(keep)])
gold = pd.read_csv(DATA / 'reviews_new_gold.csv',index_col='review_id')
assert gold.index.is_unique and set(gold.index)==set(n.index) and not gold.isna().any().any()
print('label source',gold.label_source.value_counts().to_dict())
for sample in [gold.sample(frac=1,random_state=29),gold.sample(frac=.25,random_state=29)]:
    joined = here.join(sample,how='inner',rsuffix='_ref',validate='one_to_one')
    print('available labels',len(sample))
    for after,part in joined.groupby('after'):
        tn,fp,fn,tp = confusion_matrix(part.complaint,part.signal).ravel()
        tpr,fpr = tp/(tp+fn),fp/(tn+fp)
        adjusted = (part.signal.mean()-fpr)/(tpr-fpr)
        print(after,'n tn fp fn tp',len(part),tn,fp,fn,tp,'rates',tpr,fpr,part.signal.mean(),part.complaint.mean(),adjusted,
              'wrong denominator',part.complaint.sum()/len(here[here.after==after]))
        assert np.isclose(adjusted,part.complaint.mean())
with tempfile.TemporaryDirectory(prefix='exp-') as temp:
    gen_data.OUT = gen_labels.DATA = Path(temp)
    gen_data.gen_chapter13(random.Random(13013))
    gen_labels.main()
    for path in sorted(Path(temp).glob('*.csv')):
        print('regenerated',path.name,path.read_bytes()==(DATA/path.name).read_bytes())
        pd.testing.assert_frame_equal(pd.read_csv(path),pd.read_csv(DATA/path.name))

# Cross-check the claims outside the project.
from sklearn.naive_bayes import MultinomialNB
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics import recall_score, precision_score
words = r.text.str.lower().str.findall('[а-яё]+').map(set)
rule = words.map(lambda t: bool({'не','но'} & t))
print('ne share by rating <=2, >=4', *[words[mask].map(lambda t:'не' in t).mean() for mask in [r.rating.le(2),r.rating.ge(4)]])
print('all rule acc/F1', (rule==low).mean(),f1_score(low,rule))
bigrams = r.text.str.lower().str.findall('[а-яё]+').map(lambda t: set(zip(t,t[1:])))
for pair in [('не','приду'),('больше','не'),('не','советую'),('вкуса','нет')]:
    has_pair = bigrams.map(lambda pairs:pair in pairs)
    print(pair,has_pair[low==1].sum(),has_pair[low==0].sum(),has_pair[low==1].mean()-has_pair[low==0].mean())
train,test = train_test_split(r.index,test_size=.25,random_state=42)
vec = TfidfVectorizer().fit(r.loc[train,'text'])
test_words = set(TfidfVectorizer().fit(r.loc[test,'text']).vocabulary_)
print('train, unseen, empty',len(vec.vocabulary_),len(test_words-set(vec.vocabulary_)),(vec.transform(r.loc[test,'text']).getnnz(axis=1)==0).sum())
assert vec.transform(['вымышленноеслово']).nnz==0
print('test novelty',vec.transform(['вымышленноеслово']).shape)
for tf in [TfidfVectorizer(),TfidfVectorizer(analyzer='char_wb',ngram_range=(3,4))]:
    matrix = tf.fit_transform(r.text)
    if tf.analyzer=='word':
        j = tf.vocabulary_['доставка']
        print('word matrix, df, idf',matrix.shape,matrix[:,j].nnz,tf.idf_[j])
    for q in ['курьер опоздал','курьер опоздл','кофе остыл пока везли','щщщщщщ']:
        query = tf.transform([q])
        scores = (matrix@query.T).toarray().ravel()
        i = scores.argmax()
        print(tf.analyzer,q,query.nnz,scores.max(),r.index[i] if scores[i]>0 else None,r.text.iloc[i] if scores[i]>0 else None)
dev,test = train_test_split(r.index,test_size=.25,random_state=42,stratify=low)
print('rule on test', (rule[test]==low[test]).mean())
for estimator in [make_pipeline(TfidfVectorizer(),LogisticRegression(max_iter=1000)),make_pipeline(CountVectorizer(),MultinomialNB()),make_pipeline(TfidfVectorizer(),MultinomialNB())]:
    estimator.fit(r.text[dev],low[dev])
    p = estimator.predict_proba(r.text[test])[:,1]
    print(type(estimator[0]).__name__,type(estimator[-1]).__name__,np.mean((p>=.5)==low[test]),np.sum(((p>=.5)!=low[test]) & (np.maximum(p,1-p)>.8)))
    if isinstance(estimator[-1],LogisticRegression):
        print('query rating probability',estimator.predict_proba(['курьер опоздал','Курьер вежливый, но выпечка вчерашняя.','Курьер опоздал, кофе остыл','Очень уютно, вернусь']))
for seed in [42,43]:
    fit, validation = train_test_split(dev,test_size=1/3,random_state=seed,stratify=low[dev])
    clf = make_pipeline(TfidfVectorizer(),LogisticRegression(max_iter=1000)).fit(r.text[fit],low[fit])
    p = clf.predict_proba(r.text[validation])[:,1]
    thr = max(t/100 for t in range(5,96) if recall_score(low[validation],p>=t/100)>=.95)
    print('threshold',seed,thr)
    for ids in (validation,test):
        q = clf.predict_proba(r.text[ids])[:,1]>=thr
        print('flagged, recall, precision',q.sum(),recall_score(low[ids],q),precision_score(low[ids],q))
a,b = train_test_split(r.index,test_size=.25,random_state=42,stratify=r.topic)
pred = make_pipeline(TfidfVectorizer(),LogisticRegression(max_iter=1000)).fit(r.text[a],r.topic[a]).predict(r.text[b])
print('unigram topics',pd.crosstab(r.topic[b],pred))
check = r.sample(200,random_state=5)
rest = r.drop(check.index)
print('llm overlap with 2200',check.text.isin(rest.text).sum(),'overlap of rest with 450',r.drop(wide.index).text.isin(r.loc[wide.index,'text']).sum())
tfpred = make_pipeline(TfidfVectorizer(),LogisticRegression(max_iter=1000)).fit(rest.text,rest.topic).predict(check.text)
topics = ['кофе','еда','обслуживание','доставка','цена','атмосфера']
rng = random.Random(15)
answers = []
for t in check.topic:
    u = rng.random()
    if u<.06:
        answers.append(None if u<.04 else 'сервис')
    elif u<(.30 if t=='атмосфера' else .16):
        answers.append(rng.choice([x for x in topics if x!=t]))
    else:
        answers.append(t)
correct = check.topic.eq(answers)
valid = pd.Series(answers,index=check.index).isin(topics)
paired = correct.astype(int)-check.topic.eq(tfpred).astype(int)
print('valid, correct, accuracy, excluding invalid, paired counts, interval',valid.sum(),correct.sum(),correct.mean(),correct[valid].mean(),paired.value_counts().to_dict(),paired.mean()+np.array([-1,1])*1.96*paired.sem())
# Additional simulated month with no October rows, constructed to vary the jump week.
# Reuse existing templates, disjoint IDs; entirely artificial and no gold.
neg = n.loc[n.signal & n.topic.eq('доставка'),'text'].iloc[:40]
pos = n.loc[~n.signal,'text'].iloc[:40]
future = pd.concat([pd.DataFrame({'shop_id':'KZN-2','week':day,
    'text':list(neg[:amount])+list(pos[:40-amount])})
    for day,amount in zip(pd.date_range('2026-11-02',periods=4,freq='W-MON'),[12,14,30,28])],ignore_index=True)
future.index = [f'X-{i}' for i in range(len(future))]
future['signal'] = model().fit(r.text,low).predict(future.text)
choose(future)
