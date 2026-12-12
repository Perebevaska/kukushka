"""Run from the repository root with pandas and NumPy."""
import math
import sqlite3

import numpy as np
import pandas as pd

print('pandas',pd.__version__,'NumPy',np.__version__)
raw = pd.read_csv("site/data/deliveries.csv", parse_dates=["created"])
orders = pd.read_csv("site/data/orders_3m.csv", parse_dates=["datetime"])
for frame,key,date in [(raw,"delivery_id","created"),(orders,"order_id","datetime")]:
    print(key,len(frame),frame[key].nunique(),frame[date].min(),frame[date].max(),frame[date].dt.normalize().nunique(),frame.isna().sum().to_dict())
    assert frame[key].is_unique
ok = raw[raw.actual_min.between(1,299)].copy()
ok['delay'] = ok.actual_min - ok.promised_min
ok['late'] = ok.delay.gt(0)
ok['hour'] = ok.created.dt.hour
ok['snow'] = ok.weather.eq('снег')
ok['weekday'] = ok.created.dt.dayofweek
ok['month'] = ok.created.dt.month
print('исключения',raw[~raw.delivery_id.isin(ok.delivery_id)].actual_min.value_counts(dropna=False).to_dict())
print('доля и границы',len(ok),ok.late.sum(),ok.late.mean(),ok.late.sum()/len(raw),(ok.late.sum()+len(raw)-len(ok))/len(raw))
print('опоздание среди опоздавших',ok.loc[ok.late,'delay'].quantile([.5,.9]).to_dict())
assert (len(raw),len(ok),ok.late.sum()) == (1877,1841,441)

def view(df, by):
    print(df.groupby(by).late.agg(['size','sum','mean']).round(5).to_string())

t = ok.actual_min
print('минуты',t.quantile([0,.25,.5,.75,.9,1]).to_dict())
freq,edges=np.histogram(t,bins=24,range=(0,120))
print('корзины 5 минут',freq.tolist())
assert np.histogram([29,30,120],bins=24,range=(0,120))[0][[5,6,23]].tolist()==[1,1,1]
n,e = np.histogram(t,bins=40)
print('медиана, <, =, <=, доля площади слева',t.median(),(t<33).sum(),(t==33).sum(),(t<=33).sum(), np.average(np.clip((33-e[:-1])/np.diff(e),0,1),weights=n))
n,e = np.histogram(ok.delay,bins=16,range=(-40,40))
print('задержка, нули, вне слева, вне справа, справа на рисунке, всего на рисунке', (ok.delay==0).sum(),(ok.delay < -40).sum(),(ok.delay > 40).sum(), n[8:].sum(), n.sum())
print('расстояние',raw.distance_km.mean(),raw.distance_km.median(),'позиции',raw['items'].value_counts().to_dict())
print('вне 0–90',ok.loc[t>90,'courier'].value_counts().to_dict())

calendar = pd.date_range('2026-09-01','2026-11-30')
for shop in ('KZN-1','UFA-1'):
    counts = raw.loc[raw.shop_id.eq(shop),'created'].dt.normalize().value_counts().reindex(calendar,fill_value=0)
    lam=counts.mean()
    print(shop,lam,counts.value_counts().sort_index().to_dict(),91*math.exp(-lam),1-sum(math.exp(-lam)*lam**k/math.factorial(k) for k in range(8)))
c = raw.created.dt.dayofweek.value_counts().sort_index()
print('дни недели',c.tolist(),((c-c.mean())/math.sqrt(c.mean())).round(1).tolist())
print('шесть дней',4/6,math.exp(-4/6))
print('минута',raw.created.dt.minute.eq(0).sum())
for col, group in ok.groupby('courier'):
    s = group.actual_min
    q1,q3 = s.quantile([.25,.75])
    print(col,q1,s.median(),q3,s.std(),s.std(ddof=0),'медленные',(s>q3+1.5*(q3-q1)).sum())
print(ok.groupby('weather').actual_min.quantile([.25,.5,.75]).unstack())
print('две сигмы',t.mean(),t.std(),t.std(ddof=0),(t>t.mean()+2*t.std()).sum(),(t<t.mean()-2*t.std()).sum())
for data in ([16,28,10,22,24,-12],[16,28,10,22,24,-14]):
    a,b=np.std(data,ddof=1),np.std(data[:-1],ddof=1)
    print('перенос σ',a,b,round(round(a,1)/round(b,1),1),round(a/b,1))
print('σ',raw.groupby('shop_id').actual_min.std().round(1).to_dict(),ok.groupby('shop_id').actual_min.std().round(1).to_dict())
with sqlite3.connect(':memory:') as conn:
    raw.to_sql('deliveries',conn,index=False)
    for where in ('','WHERE actual_min BETWEEN 1 AND 299'):
        print('SQL',where,conn.execute('SELECT shop_id, COUNT(*), AVG(CASE WHEN actual_min > promised_min THEN 1.0 ELSE 0 END) FROM deliveries '+where+' GROUP BY shop_id').fetchall())
view(ok,'shop_id')
print(pd.crosstab(ok.courier,ok.weather))
print(pd.crosstab(ok.month,ok.weather,normalize='index').round(4))
view(ok,['courier','snow'])
print('выручка',orders.groupby(orders.datetime.dt.normalize()).amount.sum().groupby(lambda dt:dt.dayofweek).mean().round(1).to_dict())
weekly = ok.groupby(pd.Grouper(key='created',freq='W')).agg(days=('created',lambda d:d.dt.normalize().nunique()),late=('late','sum'),n=('late','size'))
print(weekly.assign(pct=(100*weekly.late/weekly.n).round(1)))
print('неравномерная неделя',3/9,1/7)
print('корреляция',ok.amount.corr(t),{i:round(g.amount.corr(g.actual_min),4) for i,g in ok.groupby('items')})
print('матрица',ok[['distance_km','items','amount','actual_min','delay','rating','late']].corr().round(4))
print('корзины км',t.groupby(pd.cut(ok.distance_km,range(9)),observed=False).agg(['median','size']))
print('вне 0–8',ok.distance_km.gt(8).sum())
print('парадокс, исходные и одинаковые веса',[(a*0.1+(1-a)*.4,b*.2+(1-b)*.5) for a,b in [(.3,.9),(.5,.5)]])
print('отзывы',ok.groupby('late').rating.agg(['size','count','mean']))
print(ok.groupby(pd.cut(ok.delay,[-60,-10,0,10,20,60]),observed=False).rating.agg(['size','count','mean']))
reviews=ok.loc[ok.delay>10,'rating']
print('низкие оценки',(reviews<=3).sum(),reviews.count(),len(reviews))
for key in ['courier','weather','shop_id','items','hour']:
    stat=ok.groupby(key).late.agg(['mean','size'])
    means=stat.loc[stat['size']>=50,'mean']
    print('размах',key,round(100*(means.max()-means.min()),1))
view(ok,['promised_min','courier'])
print('KZN-2 и остальные',ok.groupby([ok.shop_id.eq('KZN-2'),'courier']).agg(n=('late','size'),t=('actual_min','median'),km=('distance_km','median')))
for label, mask in [('суббота',ok.weekday.eq(5)),('5+ позиций',ok['items'].ge(5)),('менее 1,5 км',ok.distance_km.lt(1.5))]:
    view(ok.assign(group=mask),['courier','group'])
    print(label,ok.groupby(mask).late.agg(['size','mean']))
for df in [ok,ok[ok.month==11],ok[ok.created.dt.strftime('%m-%d')=='10-07']]:
    view(df,'courier')
    leader=df.groupby('courier').late.mean().idxmax()
    part=df.loc[df.courier.eq(leader)&df.promised_min.eq(30),'actual_min']
    p=math.ceil(part.quantile(.8)/5)*5 if len(part) else None
    print('период',df.created.min(),df.created.max(),leader,len(part),p,(part<=p).sum() if p else None)
print('доли всех доставок',pd.crosstab(raw.created.dt.month,raw.weather,normalize='index'))
print('даты с разной погодой',raw.groupby(raw.created.dt.normalize()).weather.nunique().gt(1).sum())
print('строго до 48, не позже 48',t.lt(48).sum(),t.le(48).sum())
