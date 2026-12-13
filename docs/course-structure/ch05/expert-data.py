"""Данные, проверка воспроизводимости, расчёт без проверочного кода курса и вывод всех карточек."""
import contextlib
import hashlib
import json
from pathlib import Path
import random
import sys
import tempfile

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy
from scipy import stats
import statsmodels

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import gen_data
import gen_ch05_arrivals


def proportions(data, column):
    a, b = [v[column].to_numpy(float) for _, v in data.groupby('group', sort=True)]
    p, q = a.mean(), b.mean()
    overall = (a.sum() + b.sum()) / (len(a) + len(b))
    z = (q-p) / np.sqrt(overall*(1-overall)*(1/len(a)+1/len(b)))
    se = np.sqrt(p*(1-p)/len(a) + q*(1-q)/len(b))
    print(column, int(a.sum()), '/', len(a), int(b.sum()), '/', len(b),
          'A B', p, q, 'B−A п.п.', 100*(q-p), 'ДИ', 100*(q-p + 1.96*se*np.array([-1,1])),
          'z', z, 'p', 2*stats.norm.sf(abs(z)))


def revenue(df, column, k=1.):
    a, b = [v[column].to_numpy(float) for _, v in df.groupby('group', sort=True)]
    if k != 1.:
        b = np.rint(b*k)
    se = np.hypot(stats.sem(a), stats.sem(b))
    d = b.mean()-a.mean()
    print(column, 'множитель B', k, 'A B', a.mean(), b.mean(), 'B−A ₽', d, 'ДИ',
          d+1.96*se*np.array([-1,1]), 'Уэлч p', stats.ttest_ind(a,b,equal_var=False).pvalue)
    if column == 'revenue':
        for mode in ('A и B', 'только B', 'только A'):
            rng = np.random.default_rng(1)
            boot = [(rng.choice(b,len(b)).mean() if mode != 'только A' else b.mean())
                    - (rng.choice(a,len(a)).mean() if mode != 'только B' else a.mean())
                    for _ in range(3000)]
            lo,hi = np.quantile(boot,[.025,.975])
            print(mode, lo,hi, 'ширина / (3.92 SE)', (hi-lo)/(3.92*se))


def check_files(tmp):
    gen_data.OUT = gen_ch05_arrivals.OUT = tmp
    gen_data.gen_chapter4(random.Random(4004))
    gen_data.gen_chapter5(random.Random(5010))
    gen_data.gen_chapter6(random.Random(6006))  # источник guests_churn.csv для 03-sampling
    gen_ch05_arrivals.main()
    tables = {}
    for stem, keys, time in [
            ('deliveries',['delivery_id'],'created'), ('arrivals',['shop_id','date','slot'],'date'),
            ('guests_churn',['guest_id'],None), ('ab_push',['user_id'],None), ('ab_promise',['session_id'],'ts')]:
        file = stem+'.csv'
        data = (ROOT / 'site/data' / file).read_bytes()
        assert (tmp/file).read_bytes() == data, file
        frame = tables[stem] = pd.read_csv(tmp/file)
        missing = frame.isna().sum()
        print(stem, hashlib.sha256(data).hexdigest(), len(frame), keys, 'повторы', frame.duplicated(keys).sum(),
              'пропуски', missing[missing>0].to_dict(), (frame[time].min(), frame[time].max()) if time else '')
    d, arrivals, guests, push, ab = tables.values()
    valid = d[d.actual_min.between(1,299)].copy()
    valid['late'] = valid.actual_min > valid.promised_min
    print('исключены ≤0 и ≥300', d.actual_min.le(0).sum(), d.actual_min.ge(300).sum(), 'осталось', len(valid))
    for group in ['weather','courier']:
        print(valid.groupby(group).late.agg(['size','sum','mean']))
    print('зона < 2 и пеший')
    print(pd.crosstab(valid.distance_km < 2, valid.courier=='пеший'))
    print('срок по пешим',valid[valid.courier.eq('пеший')].promised_min.value_counts().to_dict())
    print('бином, 7 и 8',stats.binom.sf(7,20,.24), stats.binom.sf(8,20,.24), stats.binom.pmf(8,20,.24))
    print(arrivals.groupby('shop_id').guests.agg(['mean','var','size']))
    t = valid.actual_min
    for limit in [45,60]:
        print('время >',limit, (t>limit).mean(), stats.norm.sf(limit,t.mean(),t.std()))
    v = guests.visits_90d
    print('визиты',v.mean(), np.average(v,weights=v),np.average(v,weights=v)-v.mean(),(v==0).sum())
    for seed in [5,6]:
        print('опрос',seed,v.sample(500,weights=v,replace=True,random_state=seed).mean())
    rain = valid[valid.shop_id.eq('KZN-2')]
    a,b = [rain.loc[rain.weather.eq(x),'actual_min'] for x in ('дождь','ясно')]
    print('дождь/ясно KZN-2',len(a),len(b),a.mean(),b.mean(),stats.ttest_ind(a,b,equal_var=False,alternative='greater'))
    for table in [push, ab]:
        print('SRM',stats.chisquare(table.group.value_counts()).pvalue)
        proportions(table,'ordered')
    revenue(push,'revenue')
    print('нулевые сессии, ненулевые суммы',ab.ordered.eq(0).sum(),ab[ab.ordered.eq(0)].amount.ne(0).sum())
    print('распределение обещаний',pd.crosstab([ab['group'], pd.cut(ab.distance_km,[0,2,5,np.inf],right=False)],ab.promise_min))
    o = ab[ab.ordered==1]
    print('расхождения late',o.late.ne(o.actual_min.gt(o.promise_min)).sum())
    print('оценки',o.groupby('group').rating.agg(['size','count','mean']))
    print('заказы <2 км',pd.crosstab(o.distance_km.lt(2),o.courier))
    proportions(o,'late')
    proportions(ab[ab.distance_km.lt(2)],'ordered')
    proportions(ab[ab.distance_km.ge(2)],'ordered')
    for city,sub in o.groupby('city'):
        print(city,end=' ')
        proportions(sub,'late')
    print('только сессии ближе 2 км')
    revenue(ab[ab.distance_km.lt(2)],'amount')
    print('вся сеть')
    revenue(ab,'amount')
    revenue(ab,'amount',1.15)
    print('уточнение по городам для пуша')
    for city,sub in push.groupby('city'):
        print(city,end=' ')
        proportions(sub,'ordered')
    print('итоговый вопрос 8',stats.chi2_contingency([[72,28],[85,25]],correction=False).pvalue)


def examples(path):
    for t in json.loads(path.read_text()):
        if not t['lesson'].startswith('ch05/'):
            continue
        print(t['lesson'][5:],t['id'])
        env = {}
        exec(t.get('setup') or '',env)
        exec(t.get('solution') or t['code'], env)
        info = {k:v.item() if isinstance(v,np.generic) else v for k,v in env.items()
                if not k.startswith('_') and isinstance(v,(int,float,str,np.generic)) and len(k)>1}
        if info and t['kind']=='task':
            print(info)
        plt.close('all')


print('CPython',sys.version.split()[0], 'NumPy', np.__version__, 'SciPy',scipy.__version__,
      'pandas',pd.__version__, 'statsmodels',statsmodels.__version__, 'matplotlib',matplotlib.__version__)
path = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else HERE/'before-export.json'
with tempfile.TemporaryDirectory(prefix='exp') as tmp:
    with contextlib.chdir(tmp):
        check_files(Path(tmp))
        examples(path)
