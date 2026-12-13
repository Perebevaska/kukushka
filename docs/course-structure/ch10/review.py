"""Приёмка на настоящих проверках учебных карточек. См. review.mjs."""
import json
import sys
import numpy as np
import pandas as pd
import sklearn
import pyodide
from _dsc_harness import run


def emit(**row):
    print(json.dumps(row, ensure_ascii=False, allow_nan=False))


emit(pyodide=pyodide.__version__, python=sys.version.split()[0], numpy=np.__version__,
     pandas=pd.__version__, sklearn=sklearn.__version__)


def tasks(path):
    with open(path) as src:
        return {t['lesson'][5:] + '/' + t['id']: t for t in json.load(src)
                if t['lesson'].startswith('ch10/') and t['kind'] == 'task'}


before, current = tasks('frozen.json'), tasks('tasks.json')
errors = []
total = 0


def probe(label, code, expected):
    global total
    total += 1
    card = current[key]
    result = run(code, card['check'], card.get('setup'), card['display'])
    check = result.get('check') or {}
    passed = check.get('passed')
    emit(card=key, probe=label, expected=expected, passed=passed, msg=check.get('msg'),
         error=result.get('error'), out=result.get('out', '').strip())
    if not result.get('ok') or passed != expected:
        errors.append(label)


key = '01b-numeric/promise-time'
promise = '''import pandas as pd
import numpy as np
d = pd.read_csv("deliveries.csv")
promise, late_at_promise, q90 = {}, {}, {}
for c, a in d[d.actual_min.between(1,299)].groupby("courier").actual_min:
    # Допускается не больше floor(n/10) превышений.
    t = int(np.ceil(a.nlargest(len(a)//10 + 1).min()))
    promise[c] = t
    late_at_promise[c] = round(float((a > t).mean()),3)
    q90[c] = a.quantile(.9)
slowest = max(promise,key=promise.get)
print(promise,late_at_promise)'''
probe('rank', promise, True)
probe('percent instead of share', promise.replace('(a > t).mean()', '100*(a > t).mean()'), False)

key = '02-gd-many/grad-vec'
grad = before[key]['starter'] + '''
r = X1.dot(w) - y
g = X1.T.dot(2*r)/len(y)
direction = ['вниз' if d > 0 else 'вверх' for d in g]
print(g,direction)'''
probe('dot', grad, True)
probe('divide by features', grad.replace('len(y)', 'len(w)'), False)

key = '02b-optimizers/adam-step'
adam = before[key]['solution'].replace('b1 * m + (1 - b1) * g','m + (1 - b1) * (g - m)').replace(
    'b2 * s + (1 - b2) * g ** 2','s + (1 - b2) * (g**2 - s)') + '''
print(adam_step(np.array([3.]), np.array([-2.]), np.zeros(1), np.zeros(1), 1,
                lr=.2, b1=.5, b2=.5))'''
probe('incremental average', adam, True)
probe('fixed beta', adam.replace('    m = m +', '    b1, b2 = .9, .999\n    m = m +'), False)
probe('scalar first_step', adam + '\nfirst_step = first_step[0]', False)

key = '03-boosting/toy-boost'
boost = '''import numpy as np
f = np.repeat(y.mean(),len(y))
history = [list(f.round(2))]
for _ in range(3):
    for group in np.unique(walk):
        ix = walk == group
        f[ix] += .3*(y[ix]-f[ix]).mean()
    history.append(list(f.round(2)))
gap_left = round((y-f)[walk==1].mean(),2)
print(history,gap_left)'''
probe('disjoint updates', boost, True)
probe('mean gap over both groups', boost.replace('(y-f)[walk==1].mean()', '(y-f).mean()'), False)

key = '05-project/release-row'
release = '''import pandas as pd
def baseline_at(sales,as_of,target,shop_id):
    rows = sales[(sales.shop_id==shop_id) & (sales.date < as_of)]
    group = rows[rows.date.dt.dayofweek==pd.Timestamp(target).dayofweek]
    row = group.nlargest(1,"date").iloc[0]
    return row.date,row.revenue_k

print(baseline_at(sales[sales.date != "2025-07-25"],"2025-08-01","2025-08-08","PRM-1"))'''
probe('max date per key', release, True)
probe('previous 7 days only', release.replace('row = group.nlargest', 'row = group[group.date >= pd.Timestamp(as_of)-pd.Timedelta(days=7)].nlargest').split('print(')[0], False)
probe('fixed fortnight', release.replace('row = group.nlargest(1,"date").iloc[0]',
    '''fixed = pd.Timestamp(target)-pd.Timedelta(days=14)
    row = group[group.date==fixed].iloc[0]''').split('print(')[0], False)
probe('last CSV record', release.replace('group.nlargest(1,"date").iloc[0]', 'group.iloc[-1]'), False)

key = '05-project/trend'
trend = before[key]['solution'].replace('groupby(s.loc[~tr, "date"].dt.month).mean().round(2)',
    'groupby(s.loc[~tr, "date"].dt.month).mean().round(2).sort_index(ascending=False)')
probe('reverse months', trend, True)
probe('rotated month labels', trend + '\nbias_by_month.index = np.roll(bias_by_month.index,1)', False)
probe('swap residual sign', trend.replace('y[~tr] - p_before','p_before - y[~tr]'), False)

emit(total=total, discrepancies=errors)
int(bool(errors))
