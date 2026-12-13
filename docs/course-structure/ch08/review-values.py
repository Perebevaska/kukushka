"""Независимый расчёт на опубликованных данных, без решения и проверок из экспорта."""
import sqlite3
import sys
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.compose import make_column_transformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder

print(sys.version.split()[0], np.__version__, pd.__version__, sklearn.__version__)
s = pd.read_csv("site/data/sites.csv").set_index("site_id")
assert s.index.is_unique and s.notna().all().all()
rng = np.random.default_rng(0)
samples = np.stack([rng.choice(375, 300, replace=False) for _ in range(1000)])
assert (np.diff(np.sort(samples,axis=1),axis=1)>0).all()
for city, part in s.groupby("city"):
    train, test = train_test_split(part, test_size=375, random_state=42)
    assert len(train)==1125 and train.index.intersection(test.index).empty
    def features(t):
        return pd.get_dummies(t.drop(columns=["city","profit_k"]).assign(traffic=np.log(t.traffic)),dtype=int)
    for model in [LinearRegression(),RandomForestRegressor(n_estimators=100,min_samples_leaf=5,random_state=0)]:
        pred = model.fit(features(train),train.profit_k).predict(features(test))
        top = np.take_along_axis(samples, np.argsort(pred[samples],axis=1)[:,-40:],axis=1)
        assert np.all(np.diff(np.sort(top,axis=1),axis=1)>0)
        registry = test.profit_k.to_numpy()
        net = registry[top].sum(axis=1)-5600
        print(city, type(model).__name__, "mean, low, high, losses", round(net.mean()), *np.quantile(net,[.025,.975]).round().astype(int), (net<0).sum())
        if isinstance(model,LinearRegression):
            oracle = np.sort(registry[samples],axis=1)[:,-40:].sum(axis=1)-5600
            print("  oracle",round(oracle.mean()),"BC",sum(test.iloc[pred.argsort()[-40:]].place=="бизнес-центр"))
db = sqlite3.connect("file:site/data/final1.db?mode=ro",uri=True)
def query(q):
    return pd.read_sql_query(q,db,index_col="guest_id")
orders = query("SELECT guest_id,order_id,ordered_at,amount,channel,shop_id,payment FROM orders WHERE ordered_at < '2026-07-01'")
assert not orders.payment.eq("абонемент").any()
t = pd.to_datetime(orders.ordered_at)
customer = query("SELECT guest_id,reg_date,source,city FROM guests JOIN shops ON home_shop_id=shop_id")
pilot = query("SELECT guest_id,group_name,bought FROM pilot ORDER BY guest_id")
assert customer.index.is_unique and pilot.index.is_unique
order_features = orders.assign(age=(pd.Timestamp("2026-07-01")-t).dt.total_seconds()/86400,
                               delivery=orders.channel.eq("доставка"), morning=(t.dt.hour<10)&(t.dt.dayofweek<5))
frame = customer.join(order_features.groupby(level=0).agg(n=("order_id","size"), recency=("age","min"),
                      avg=("amount","mean"), delivery=("delivery","mean"), morning=("morning","mean"), shops=("shop_id","nunique")))
frame["coffee"] = query("""SELECT o.guest_id,avg(m.category='кофе') AS coffee FROM orders o
    JOIN order_items USING(order_id) JOIN menu m USING(item_id)
    WHERE ordered_at<'2026-07-01' GROUP BY o.guest_id""")
frame["app"] = query("SELECT guest_id,sum(sessions) FROM app_sessions WHERE month BETWEEN '2026-03' AND '2026-06' GROUP BY guest_id").fillna(0)
frame["complaints"] = query("SELECT guest_id,count(*) FROM complaints WHERE created_at<'2026-07-01' GROUP BY guest_id")
frame = frame.loc[(frame.n>0)&(frame.reg_date<'2026-06-01')].fillna({"app":0,"complaints":0})
frame["days"] = (pd.Timestamp("2026-07-01")-pd.to_datetime(frame.reg_date)).dt.days
frame["freq"] = frame.n*7/frame.days.clip(upper=122)
assert frame.notna().all().all() and pilot.index.difference(frame.index).empty
offer = pilot[pilot.group_name=="предложение"].bought
control = pilot[pilot.group_name=="контроль"].bought
rest = frame.loc[~frame.index.isin(pilot.index)]
print("offer, paid, controls, paid, candidates",len(offer),offer.sum(),len(control),control.sum(),len(rest))
tr,te = train_test_split(offer,test_size=.25,stratify=offer,random_state=42)
num = "n freq recency avg delivery morning shops days coffee app complaints".split()
prep = make_column_transformer((StandardScaler(),num),(OneHotEncoder(),["source","city"]))
clf = make_pipeline(prep, LogisticRegression(max_iter=1000))
probs = cross_val_predict(clf,frame.loc[tr.index],tr,cv=StratifiedKFold(5,shuffle=True,random_state=42),method="predict_proba")[:,1]
clf.fit(frame.loc[tr.index],tr)
def scores(data):
    return clf.predict_proba(data)[:,1]
ctrl = scores(frame.loc[control.index])
margins = {}
for cents in range(2,41,2):
    k = cents/100
    selected = tr[probs>k]
    margins[k] = (selected.sum()-len(selected)*control[ctrl>k].mean())*1600 - 150*len(selected)
choice = max(margins,key=margins.get)
print("OOF",choice,round(margins[choice]),"alt 0.10",round(margins[.1]))
sample = te[scores(frame.loc[te.index])>choice]
print("test",len(te),len(sample),sample.sum(),sample.sum()*1600-150*len(sample))
clf.fit(frame.loc[offer.index],offer)
for cut in [choice,.10,0]:
    comp = control[scores(frame.loc[control.index])>cut]
    p = scores(rest)
    p = p[p>cut]
    gross = 1600*p.sum()-150*len(p)
    print("cut, count, control, control paid, cost, paid, organic, gross, incremental", cut,len(p),len(comp),comp.sum(),150*len(p),round(p.sum(),4),round(comp.mean()*len(p),4), round(gross),round(gross-comp.mean()*1600*len(p)))
db.close()

history = pd.read_csv("site/data/audio_pilot.csv").set_index("listener_id")
queue = pd.read_csv("site/data/audio_queue.csv").set_index("listener_id")
assert history.index.is_unique and queue.index.is_unique
assert history.index.intersection(queue.index).empty
rates = history.groupby(["segment","arm"]).paid.mean().unstack()
print(history.groupby(["segment","arm"]).paid.agg(["sum","size"]))
ranked = queue.sort_values(["score","listener_id"],ascending=[False,True]).join(rates,on="segment")
assert ranked.notna().all().all()
for k in (12,5):
    rows = ranked.head(k)
    with_offer,without = rows.offer.sum(),rows.control.sum()
    delta = (with_offer-without)*900-100*k
    print(k,list(rows.index),"next",ranked.index[k],"purchases",round(with_offer,6),round(without,6),"cost",k*100,"delta",round(delta),"planned",k if delta>0 else 0)
    assert round(delta)=={12:450,5:-350}[k]
