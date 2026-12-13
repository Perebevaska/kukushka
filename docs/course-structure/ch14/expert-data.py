"""Reproduce the two shift experiment. Run first, then second."""
import json, sys, tempfile
from pathlib import Path
from importlib.metadata import version
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "site/data"
sys.path.insert(0,str(HERE.parents[2]/"tools"))
import gen_data
print(sys.version, {p:version(p) for p in ('numpy','pandas','scikit-learn','Pillow','scipy','matplotlib')})
first = {'first': True, 'second': False}[sys.argv[1]]
record = HERE/'expert-choice.json'
choice = dict(params=dict(n_estimators=100,random_state=0),miss=300,repeat=30,minute=1) if first else json.loads(record.read_text())
archive = np.load(DATA/'showcase.npz')
day = np.load(DATA/('showcase_day.npz' if first else 'showcase_day_next.npz'))
def fingerprints(a):
    x=a['X']
    unique=set(map(bytes,x))
    assert np.isfinite(x).all() and len(unique)==len(x)==len(a['y'])
    print(x.dtype,x.shape,x.min(),x.max(),len(unique),a['classes'],np.bincount(a['y']))
    return unique
assert not fingerprints(archive) & fingerprints(day)
base = pd.DataFrame(dict(time=day['time'],slot=day['slot'],true=day['y']))
ticks=pd.date_range('2000-01-01 07:00',periods=61,freq='15min').strftime('%H:%M')
assert set(zip(base.time,base.slot))=={(t,s) for t in ticks for s in range(12)} and len(base)==732
ev=base.time.ge('18:00').to_numpy()
light=day['X'].mean((1,2))
print('light',light[~ev].mean(),light[ev].mean(),light[ev].mean()/light[~ev].mean(),pd.Series(light,index=base.time).groupby(level=0).mean().diff().idxmin())
def transform(data,norm):
    x=data['X'].reshape(len(data['y']),-1)/255
    return (x-x.mean(1,keepdims=True))/x.std(1,keepdims=True) if norm else x
def evaluate(norm):
    model=RandomForestClassifier(**choice['params']).fit(transform(archive,norm),archive['y'])
    pred=model.predict(transform(day,norm))
    print('normalized',norm)
    truth=day['y']
    for group in (~ev,ev):
        print('correct, frames, TP, true empty, predicted empty', ((pred==truth)&group).sum(), group.sum(), ((pred==0)&(truth==0)&group).sum(), ((truth==0)&group).sum(), ((pred==0)&group).sum())
    return pred
if first:
    a,b=evaluate(False),evaluate(True)
    recall_numerator=lambda p: ((p==0)&(day['y']==0)&ev).sum()
    assert recall_numerator(b)>recall_numerator(a)
    choice['norm']=True
    base['pred']=b
else:
    base['pred']=evaluate(choice['norm'])

# The detector consumes only time, slot and predicted class, never truth.
def events(frame,k):
    result=[]
    for slot,g in frame.sort_values('time').groupby('slot'):
        previous=-100
        count=0
        for time,pred in g[['time','pred']].itertuples(index=False,name=None):
            h,m=map(int,time.split(':'))
            minute=h*60+m
            if minute-previous!=15: count=0
            count=count+1 if pred==0 else 0
            if count==k: result.append((slot,time))
            previous=minute
    return result

def score(frame,k,detail=False):
    alerts=events(frame[['slot','time','pred']],k)
    episodes={}
    for slot,g in frame.loc[frame.true.eq(0)].sort_values('time').groupby('slot'):
        last=-2
        for t in g.time:
            n=ticks.get_loc(t)
            if n!=last+1:
                key=slot,t
                episodes[key]=[]
            episodes[key].append(t)
            last=n
    repeated=0; missed=[]; waits=[]; false=set(alerts)
    for (s,start),times in episodes.items():
        hits=[t for t in times if (s,t) in alerts]
        false.difference_update((s,t) for t in hits)
        if hits:
            repeated+=len(hits)-1
            waits.append(15*times.index(hits[0]))
        else:
            missed.append((s,start))
        if detail: print('episode',s,start,times[-1],hits)
    if detail: print('false',sorted(false),'missed',missed)
    return dict(episodes=len(episodes),signals=len(alerts),false=len(false),missed=len(missed),repeated=repeated,delay=sum(waits),mean=sum(waits)/len(waits) if waits else None)

def cost(m,f):
    return m['false']*f+m['missed']*choice['miss']+m['repeated']*choice['repeat']+m['delay']*choice['minute']
if first:
    metrics={k:score(base,k,k==2) for k in (1,2,3)}
    choice['metrics']=metrics
    choice['decisions']={}
    for f in (120,20):
        costs={k:cost(m,f) for k,m in metrics.items()}
        choice['decisions'][f]=dict(costs=costs,k=min(costs,key=costs.get))
    print('frozen',choice)
    record.write_text(json.dumps(choice,indent=2)+'\n')
    tape=np.load(DATA/'showcase_inventory.npz')
    actual=base.pivot(index='time',columns='slot',values='true').eq(0)
    for s,batches in [('baseline',{24:0,40:1}),('move',{16:0,40:1}),('extra',{16:0,24:0,40:1})]:
        rows=[]
        for slot,start in enumerate(tape['initial']):
            stock=int(start)
            obs=[]
            for i,req in enumerate(tape['demand'][:,slot]):
                if i in batches and stock==0: stock=int(tape['refill'][batches[i],slot])
                stock=max(0,stock-int(req))
                obs.append(stock==0)
            rows.append(obs)
        matrix=np.array(rows).T
        if s=='baseline':
            assert np.array_equal(matrix,actual.to_numpy())
            print('empty before 13 by product',matrix[:24].reshape(24,3,4).sum((0,2))/4)
            print('half by product',ticks[(matrix.reshape(61,3,4).sum(2)>=2).argmax(0)])
        print(s,'11-13,13-17,07-22,last snapshot',matrix[16:24].sum()/4,matrix[24:40].sum()/4,matrix[:60].sum()/4,matrix[60].sum())
else:
    assert not set(map(bytes,np.load(DATA/'showcase_day.npz')['X'])) & set(map(bytes,day['X']))
    for price,decision in choice['decisions'].items():
        k=decision['k']
        shuffled=base.sample(frac=1,random_state=14)
        assert events(base,k)==events(shuffled,k)
        s,t=next((s,t) for s,t in events(base,2) if ticks.get_loc(t)<59 and all(base.loc[(base.slot==s)&(base.time.isin(ticks[ticks.get_loc(t)-1:ticks.get_loc(t)+3])),['true','pred']].eq(0).all()))
        reduced=shuffled[~((shuffled.slot==s)&(shuffled.time==t))]
        for label,frame in [('second',base),('removed '+str((s,t)),reduced)]:
            m=score(frame,k,label=='second')
            print(label,'false cost',price,'k',k,m,'cost',cost(m,int(price)),[x for x in events(frame,k) if x[0]==s])
    with tempfile.TemporaryDirectory() as temp:
        gen_data.OUT=Path(temp)
        gen_data.gen_chapter14(14014)
        for file in sorted(DATA.glob('showcase*.npz')):
            orig=np.load(file); replica=np.load(Path(temp)/file.name)
            assert set(orig.files)==set(replica.files) and all(np.array_equal(orig[c],replica[c]) for c in orig.files)
            print('regenerated',file.name,orig.files)
