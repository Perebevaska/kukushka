"""Контрольный расчёт по ключам. Запускается в Pyodide из review.mjs."""
import sys
import pandas as pd
import numpy as np
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
from math import ceil
print("Python",sys.version.split()[0], "pandas",pd.__version__,"numpy",np.__version__,"sklearn",sklearn.__version__)
s=pd.read_csv("app_orders.csv", index_col="datetime",parse_dates=True)["orders"]
h=pd.Timedelta("1h")
assert s.notna().all() and s.index.equals(pd.date_range("2026-03-01",periods=4416,freq="h"))
day=pd.date_range("2026-07-01",periods=24,freq="h")
def history(t, delay=0):
    return s[s.index + (delay+1)*h <= t]
old=history(day[0]-4*h)
early=history(day[0]-6*h).drop(pd.Timestamp("2026-06-24 10:00"))
for data in [old,early]:
    week=data.reindex(day-168*h)
    print("Вход:",data.index[-1],len(week),week.count(),week.tolist())
assert old.loc["2026-06-29 21"]==14 and old.loc["2026-06-30 10"]==8 and early.loc["2026-06-17 10"]==15
assert early.asfreq("h").loc["2026-06-24 10"] != 0 and early.loc["2026-06-24 00"] == 0
for hour,delay in [(20,0),(19,0),(18,0),(20,2)]:
    past=history(day[0]-(24-hour)*h,delay)
    print("Выпуск, задержка, лаг первого и последнего часа:",hour,delay,(day[0]-past.index[-1])/h,(day[-1]-past.index[-1])/h)
# Поимённый доступ к меткам истории вместо сдвига по строкам.
def features(past, grid):
    def lag(k):
        return past.reindex(grid-k*h).to_numpy()
    cols=dict(hour=grid.hour,dow=grid.dayofweek,weekend=(grid.dayofweek>=5).astype(int))
    promos=["04-17","05-22","06-19","07-24","08-21"]
    cols["promo"]=(grid.strftime("%m-%d").isin(promos)&(grid.hour>=10)&(grid.hour<=20)).astype(int)
    cols.update(lag_48=lag(48),lag_168=lag(168),roll=np.mean([lag(i) for i in range(28,52)],axis=0))
    cols["mean4w"]=pd.DataFrame({i:lag(168*i) for i in range(1,5)}).mean(axis=1).to_numpy()
    return pd.DataFrame(cols,index=grid)
asof=pd.Timestamp("2026-07-31 20:00")
past=history(asof)
X=features(past,past.index).dropna()
assert len(X)==3500 and X.index[-1]==asof-h
models={k:HGB(random_state=0,learning_rate=.05,max_depth=3,**params).fit(X,past.loc[X.index])
        for k,params in [("mean",{}),("q80",{"loss":"quantile","quantile":.8})]}
def base(past,grid,n):
    return np.mean([past.reindex(grid-k*168*h).values for k in range(1,n+1)],axis=0)
for size in (740,744):
    idx=pd.date_range("2026-07-01",periods=size,freq="h")
    print("Июль, часов",size,"RMSE 4/8 недель",*[np.mean((base(s,idx,n)-s.loc[idx])**2)**.5 for n in (4,8)])
batches=[]
for issue in pd.date_range(asof,periods=31):
    idx=pd.date_range(issue+4*h,periods=24,freq="h")
    past=history(issue)
    xx=features(past,idx)
    assert xx.notna().all().all()
    # make из замороженной карточки split проверяем по частичной истории и испорченному хвосту.
    unknown=past.reindex(pd.date_range(s.index[0],idx[-1],freq="h"))
    ref=make(unknown).loc[idx]
    assert ref.y.isna().all()
    np.testing.assert_allclose(xx,ref[xx.columns])
    spoiled=s.copy()
    spoiled.loc[issue:]=10000+np.arange(len(spoiled.loc[issue:]))
    np.testing.assert_allclose(xx,make(spoiled).loc[idx,xx.columns])
    df=pd.DataFrame({k:model.predict(xx).clip(0) for k,model in models.items()},index=idx)
    df["4w"]=base(past,idx,4)
    df["8w"]=base(past,idx,8)
    assert len(df)==24 and df.notna().all().all()
    batches.append(df)
pred=pd.concat(batches)
assert pred.index.equals(pd.date_range("2026-08-01",periods=744,freq="h"))
work=(pred.index.hour>=7)&(pred.index.hour<=22)
assert work.sum()==496
fact=s.loc[pred.index]
staff=lambda x: max(1,ceil(x/6))
assert staff(6)==1 and staff(7)==2
print("Выпусков по 24 часа",len(batches),"всего",len(fact),"рабочих",work.sum())
for k in pred:
    plan=pred[k].map(staff).where(work,0)
    assert plan[~work].sum()==0
    diff=(plan-fact.map(staff))[work]
    loss=-diff.clip(upper=0).sum()
    surplus=diff.clip(lower=0).sum()
    print(k,"RMSE",round(np.mean((pred[k]-fact)**2)**.5,3),
          "покрыто заказов по часам",int((fact<=pred[k])[work].sum()),
          "часов без дефицита",int((diff>=0).sum()),
          "дефицит, избыток",int(loss),int(surplus),
          "цена 3/1 и 1/1",int(3*loss+surplus),int(loss+surplus))
# Ноябрьский пример с другой мощностью, ценами и последней целью.
last=pd.Timestamp("2026-12-03 18:00")
print("Библиотека. Лаг",*[(last-pd.Timestamp("2026-12-02 16:00"))/h+1+delay for delay in (0,2)])
actual=np.array([0,9,14])
people=lambda x:np.maximum(1,np.ceil(x/7))
for p in (np.array([2,7,14]),np.array([0,13,16])):
    d=people(p)-people(actual)
    print("Библиотека",p,"WAPE %",round(100*np.abs(actual-p).sum()/actual.sum(),2),
          "цена 500/100, 100/500",*[int(np.maximum(-a*d,b*d).sum()) for a,b in [(500,100),(100,500)]])
for issue in (asof,asof-h):
    idx=pd.date_range(asof+4*h,periods=24,freq="h")
    unknown=history(issue).reindex(pd.date_range(s.index[0],idx[-1],freq="h"))
    lag=int((idx[-1]-history(issue).index[-1])/h)
    for name,xx in [("04",hourly_make(unknown,(48,168),lag)),("05",make(unknown)),("05 со сдвигом 29",earlier_make(unknown))]:
        print("При выдаче",issue,name,"получили",len(idx.intersection(xx.index)),"из 24 строк")
