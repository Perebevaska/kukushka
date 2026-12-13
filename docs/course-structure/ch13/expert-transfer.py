"""Reproduce the two November exercises without using any learner solution."""
from pathlib import Path
import tempfile
import subprocess
import sys
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.pipeline import make_pipeline

chapter = Path(__file__).resolve().parent
root = chapter.parents[2]
data = root/'site/data'

def load(path):
    frame = pd.read_csv(path, index_col='review_id')
    assert frame.index.is_unique and not frame.index.hasnans and not frame.isna().any().any()
    if 'date' in frame:
        frame['date'] = pd.to_datetime(frame.date)
        frame['monday'] = frame.date - pd.to_timedelta(frame.date.dt.weekday,unit='D')
    return frame

def fit(frame, y, end):
    return make_pipeline(TfidfVectorizer(ngram_range=(1,end)),LogisticRegression(max_iter=1000)).fit(frame.text,y)

history = load(data/'reviews_text.csv')
low = history.rating.le(3).astype(int)
train,test = train_test_split(history.index,stratify=low,random_state=42,test_size=.25)
a,b = next(GroupShuffleSplit(n_splits=1,test_size=.25,random_state=42).split(history,groups=history.text))
for left,right in [(history.index[a],history.index[b]),(train,test)]:
    pipe = fit(history.loc[left],low.loc[left],1)
    errors = right[pipe.predict(history.text.loc[right])!=low.loc[right]]
    print('brief: train test errors repeats',len(left),len(right),len(errors),history.text.loc[right].isin(history.text.loc[left]).sum())
    suspect = history.loc[errors].iloc[0]
    print(suspect.name,suspect.text,suspect.rating,pipe.predict([suspect.text])[0])
assert set(history.text.iloc[a]).isdisjoint(history.text.iloc[b])

brief = load(chapter/'brief.csv')
november = load(chapter/'period.csv')
autumn = load(data/'reviews_new.csv')
assert sum(map(len,[history,brief,november,autumn]))==len(set(history.index)|set(brief.index)|set(november.index)|set(autumn.index))
for group in [brief,november]:
    print('rows, dates, distinct, in history, in autumn',len(group),group.date.min(),group.date.max(),
          group.text.nunique(),group.text.isin(history.text).sum(),group.text.isin(autumn.text).sum())
brief['signal'] = pipe.predict_proba(brief.text)[:,1]>=.5
for case in [brief,brief.drop_duplicates(['shop_id','monday','text'])]:
    rates=case.groupby(['shop_id','monday']).signal.agg(['sum','size','mean'])
    print('brief',rates,'growth',rates.groupby(level=0)['mean'].diff().dropna())
print(brief[brief.signal].sort_index().groupby(['shop_id','monday']).head(1).to_string())

sent = fit(history,low,2)
topic = fit(history,history.topic,2)

def release(frame):
    ordered = frame.sort_index()
    pred = pd.DataFrame({'p_neg':sent.predict_proba(ordered.text)[:,1],'topic':topic.predict(ordered.text)},index=ordered.index)
    pred['signal'] = pred.p_neg.ge(.5)
    frame = frame.join(pred,validate='one_to_one')
    counts = frame.groupby(['shop_id','monday']).signal.agg(['sum','size','mean'])
    print('week counts',counts)
    weekly = counts.reset_index()
    complete = (weekly.monday>=frame.date.min()) & (weekly.monday+pd.Timedelta(days=6)<=frame.date.max())
    current = weekly[complete]
    prior = current.assign(monday=current.monday+pd.Timedelta(days=7))
    changes = current.merge(prior,on=['shop_id','monday'],suffixes=('','_prior'),validate='one_to_one')
    changes['growth'] = changes['mean']-changes['mean_prior']
    for floor in [1,30]:
        ok = changes[['size','size_prior']].min(axis=1).ge(floor)
        best = changes.loc[ok].nlargest(1,'growth').iloc[0]
        print('min',floor,best.to_dict())
    focus = frame.loc[frame.shop_id==best.shop_id].copy()
    focus['after'] = focus.date.ge(best.monday)
    bad = focus.loc[focus.signal]
    print('focus',focus.groupby('after').signal.agg(['sum','size','mean']))
    topics = pd.crosstab(bad.topic,bad.after)
    print(topics)
    key = topics[True].idxmax()
    print('leading topic',key,bad[bad.after & bad.topic.eq(key)].nlargest(2,'p_neg').to_string())
    return focus

oct_focus = release(autumn)
nov_focus = release(november)
# Read reference labels only after both selections.
for records,focus,path in [(autumn,oct_focus,data/'reviews_new_gold.csv'),(november,nov_focus,chapter/'sample.csv')]:
    gold = load(path).sample(frac=1,random_state=23)
    assert gold.label_source.eq('synthetic_kind_neg_or_mixed').all()
    assert gold.index.isin(records.index).all()
    print('coverage',len(gold),len(records),len(gold)/len(records))
    covered = focus.join(gold,how='inner',rsuffix='_gold',validate='one_to_one')
    for after,part in covered.groupby('after'):
        print('after',after,'matched',len(part),'of',focus.after.eq(after).sum(),
              'signals',part.signal.sum(),'complaints',part.complaint.sum(),
              'topic errors',part.topic.ne(part.topic_gold).sum())
        print(pd.crosstab(part.complaint,part.signal))

with tempfile.TemporaryDirectory(prefix='exp-data-') as tmp:
    target=Path(tmp)/'rebuild'
    subprocess.run([sys.executable,'-B',str(chapter/'sample.py'),str(target)],cwd=root,check=True)
    for name in ['brief.csv','period.csv','sample.csv']:
        assert (target/name).read_bytes()==(chapter/name).read_bytes()
        print('regeneration verified',name)
