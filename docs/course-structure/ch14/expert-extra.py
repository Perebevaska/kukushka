"""Audit supporting numerical claims using the frozen original chapter export."""
from pathlib import Path
import json,os,contextlib,io
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from scipy import ndimage
HERE=Path(__file__).resolve().parent
os.chdir(HERE.parents[2]/'site/data')
tasks={x['id']:x for x in json.loads((HERE/'before-export.json').read_text()) if x['kind']=='task'}
def variables(key,solution=False):
    q=tasks[key]
    ns={}
    exec(q['setup'],ns)
    if solution: exec(q['solution'],ns)
    return ns
power=variables('edge-rule',True)
truth=power['y']!=0
d,s=power['dark'],power['strong']
a,b=d>=.005,s>=.01
print('edge and dark errors, both, OR errors, AND errors',sum(a!=truth),sum(b!=truth),sum((a!=truth)&(b!=truth)),sum((a|b)!=truth),sum((a&b)!=truth))
tr,te=train_test_split(np.arange(len(truth)),test_size=.25,stratify=power['y'],random_state=42)
for A in (d[:,None],s[:,None],np.c_[d,s]):
    cls=make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000)).fit(A[tr],truth[tr])
    print('test score',A.shape,cls.score(A[te],truth[te]))
print('test, fixed dark',np.mean(a[te]==truth[te]))
q=variables('features',True)
X=q['X']; y=q['y']
for k in (4,2):
    f=q['conv_features']
    m=make_pipeline(StandardScaler(),LogisticRegression(max_iter=3000)).fit(f(X[tr],k),y[tr])
    wrapped=np.roll(X[te],4,axis=2)
    cropped=wrapped.copy()
    cropped[:,:,:4]=.8
    print('pool, unchanged, wrapped, shifted to right with camera background',k,*[m.score(f(x,k),y[te]) for x in (X[te],wrapped,cropped)])
r=variables('hours')
ref=r['pred']
D=r['D']
live=RandomForestClassifier(100,random_state=0).fit(r['normalize'](X),y).predict(r['normalize'](D['X']/255))
print('hourly table vs fresh forest',sum(ref!=live))
for group in [D['time']<'18:00',D['time']>='18:00']:
    for kind,p in (('hours',ref),('model',live)):
        print(kind,'true empty, predicted empty, TP',sum((D['y']==0)&group),sum((p==0)&group),sum((p==0)&(D['y']==0)&group))
print('different empty forecasts',[(str(t),int(s),int(a),int(b)) for t,s,a,b in zip(D['time'],D['slot'],ref,live) if (a==0)!=(b==0)])
def first100(x): return x[:100]
with contextlib.redirect_stdout(io.StringIO()):
    q=variables('quality',True)
for level in q['table'].index:
    sample=first100(q['X'])
    print('unrounded quality share',level,sum(q['roundtrip'](img,'JPEG',quality=level)[0] for img in sample)/sample.nbytes)
print('threshold boundary',51160/102400,round(51160/102400,3))
# Same frame IDs as in the optional transfer script. Extract only the fixed random branch.
source=(HERE.parents[2]/'site/notebooks/compare_showcase_features.py').read_text()
exec(source[source.index('def random_features'):source.index('def resnet_features')])
nextday=np.load('showcase_day_next.npz')
ev=nextday['time']>='18:00'
features=random_features(np.concatenate((q['X'],nextday['X'][ev])))
for n in (10,25,50,100,200):
    ids=np.concatenate([tr[y[tr]==c][:n] for c in np.unique(y)])
    assert not set(ids)&set(te)
    model=make_pipeline(StandardScaler(),LogisticRegression(max_iter=3000)).fit(features[ids],y[ids])
    print(n,model.score(features[te],y[te]),model.score(features[len(y):],nextday['y'][ev]))
filters=variables('rand-light',True)
for size in [4,8]:
    def extract(inp):
        return filters['random_conv_features'](filters['norm_frames'](inp),filters['W'],size)
    model=make_pipeline(StandardScaler(),LogisticRegression(max_iter=3000)).fit(extract(X),y)
    print('normalized random features; pool, day, evening',size,*[model.score(extract(D['X'][mask]/255),D['y'][mask]) for mask in (D['time']<'18:00',D['time']>='18:00')])
