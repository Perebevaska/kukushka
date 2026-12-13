"""Проверка расчётов входной пробы без второй смены и без кода ученика."""
from pathlib import Path
import numpy as np
import sklearn
print(np.__version__,sklearn.__version__)
from sklearn.linear_model import LogisticRegression

data = Path(__file__).resolve().parents[3] / 'site/data'
archive = np.load(data/'showcase.npz')
day = np.load(data/'showcase_day.npz')
def pixels(d,dtype):
    x = d['X']
    print(x.shape, x.dtype, x.min(), x.max(), x.mean() / 255, x.std() / 255)
    return x.astype(dtype).reshape(len(x), -1)/255

truth = day['y']
assert len(set(zip(day['time'],day['slot']))) == 732
order = np.lexsort((day['time'],day['slot']))
empty = (truth[order]==0).reshape(12,61)
def audit(labels):
    p = (labels[order]==0).reshape(12,61)
    confirmed = p[:,1:] & p[:,:-1]
    calls = np.pad(np.diff(confirmed.astype(int),axis=1,prepend=0)==1, ((0,0),(1,0)))
    delays = []
    missed, repeats = [],0
    for slot,col in enumerate(empty):
        edges = np.diff(col.astype(int),prepend=0,append=0)
        for start,end in zip(*[np.flatnonzero(edges==delta) for delta in [1,-1]]):
            offsets = np.flatnonzero(calls[slot,start:end])
            if len(offsets):
                delays.append(int(offsets[0])*15)
                repeats += len(offsets)-1
            else:
                missed.append((slot,start,end))
    print('calls',calls.sum(),'false',(calls & ~empty).sum(),'repeated',repeats,
          'missed (slot, start, end)',missed,'delays',sorted(delays),'average',np.mean(delays))

audit(truth)
for dtype in (np.float32,np.float64):
    print(dtype)
    model = LogisticRegression(max_iter=1000).fit(pixels(archive,dtype),archive['y'])
    pred = model.predict(pixels(day,dtype))
    print('correct', (pred == truth).sum(), 'binary correct', ((pred==0) == (truth==0)).sum(),
          'fp', ((pred==0) & (truth!=0)).sum(), 'fn', ((pred!=0) & (truth==0)).sum())
    audit(pred)
