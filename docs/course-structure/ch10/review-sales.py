"""Из корня проекта с OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1."""
import json
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor as HGB

sales = pd.read_csv("site/data/daily_sales.csv",parse_dates=['date']).sort_values(['shop_id','date'])
keys = ['shop_id','date']
assert not sales.duplicated(keys).any()
entry = sales[(sales.shop_id=='PRM-1') & (sales.date<'2025-07-01') &
              (sales.date.dt.dayofweek==1)].tail(3)
print(json.dumps(dict(sklearn=sklearn.__version__, pandas=pd.__version__, numpy=np.__version__,
                      dates=entry.date.dt.strftime('%F').tolist(), amounts=entry.revenue_k.tolist(),
                      mean=float(entry.revenue_k.mean()))))


def issue(data, start, end):
    h = data[data.date < start].copy()
    f = data.loc[(data.date >= start) & (data.date < end), keys+['format','holiday','promo']].copy()
    months = h.groupby(h.date.dt.month)[['temp','rain']].mean()
    for c in months.columns:
        f[c] = f.date.dt.month.map(months[c])
    for a in [h,f]:
        a['weekday'] = a.date.dt.dayofweek
        a['month'] = a.date.dt.month
        a['weekend'] = (a.weekday>=5).astype(int)
        a['day_n'] = (a.date - pd.Timestamp('2024-01-01')).dt.days
    lookup = h.drop_duplicates(['shop_id','weekday'], keep='last')
    result = f.merge(lookup[['shop_id','weekday','revenue_k']],on=['shop_id','weekday'],
                     how='left', validate='many_to_one').rename(columns={'revenue_k':'baseline'})
    fields = ['temp','rain','holiday','promo','weekday','month','weekend','day_n','shop_id','format']
    train = pd.get_dummies(h[fields],dtype=int)
    test = pd.get_dummies(f[fields],dtype=int).reindex(columns=train.columns,fill_value=0)
    result['hgb'] = HGB(random_state=0).fit(train,h.revenue_k).predict(test)
    return result.set_index(keys)[['baseline','hgb']].sort_index()


for start, end in [('2025-04-01','2025-07-01'),('2025-07-01','2026-01-01'),('2025-09-01','2025-10-01')]:
    p = issue(sales,start,end)
    tampered = sales.copy()
    tampered.loc[tampered.date>=start,['revenue_k','rain','temp']] = [999,1,77]
    q = issue(tampered,start,end)
    assert p.equals(q)
    actual = sales[(sales.date>=start)&(sales.date<end)].set_index(keys).revenue_k.sort_index()
    assert p.index.is_unique and actual.index.is_unique and p.index.equals(actual.index) and not p.isna().any().any()
    err = p.sub(actual,axis=0)
    print(json.dumps(dict(start=start, end_exclusive=end, n=len(actual), unchanged=p.equals(q),
                          mae=err.abs().mean().to_dict(), rmse=(err.pow(2).mean()**.5).to_dict())))
