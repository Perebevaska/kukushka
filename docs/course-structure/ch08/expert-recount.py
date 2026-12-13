"""Recompute both projects without the task export, plus source and cohort checks."""
import os
import sqlite3
import sys
from pathlib import Path
os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import roc_auc_score, r2_score, root_mean_squared_error
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_predict, cross_val_score
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

print(sys.version.split()[0], np.__version__, pd.__version__, sklearn.__version__)
data = Path('site/data')

def profile(name, df, keys):
    print(name, len(df), 'duplicates', df.duplicated(keys).sum(),
          'NA', {c: int(n) for c,n in df.isna().sum().items() if n})
    assert not df.duplicated(keys).any()

def csv(name, keys):
    df = pd.read_csv(data / (name+'.csv'))
    profile(name, df, keys)
    return df

g = csv('guests_churn','guest_id').merge(csv('guests_age','guest_id'),validate='1:1')
assert len(g)==2400
b = csv('bonus_pilot','guest_id')
print(b.groupby('group').agg({'p_model':['size','min','mean'],'churned':['sum','mean']}))
c = b.groupby('group').churned.mean()
effect = c['контроль']-c['бонус']
print('net',effect*2400-200,'plan',8000*(effect*2400-200))
shop = csv('shop_funnel',['month','shop_id'])
print(shop.groupby('month')[['visitors','checks','revenue']].sum())
x = pd.get_dummies(g.drop(columns=['guest_id','age_group','card_blocked','churned']), dtype=int).fillna(0)
rf = RandomForestClassifier(min_samples_leaf=5,random_state=0)
train, test = train_test_split(g.index,test_size=.25,stratify=g.churned,random_state=42)
rf.fit(x.loc[train],g.churned[train])
r = pd.Series(rf.predict_proba(x.loc[test])[:,1],index=test)
for k in (0, min((r>1/3).sum(),250),250):
    print('k, net',k,600*g.churned[r.nlargest(k).index].sum()-200*k)
ids = r[(x.app.loc[test]==0)&(r>.3)].index
p0,p1 = r[ids].mean(),rf.predict_proba(x.loc[ids].assign(app=1))[:,1].mean()
print('app', len(ids),p0,p1,(p0-p1)*100)
g['p'] = cross_val_predict(rf,x,g.churned,cv=StratifiedKFold(5,shuffle=True,random_state=0),method='predict_proba')[:,1]
for t in (1/3,.25):
    print('recall',t,g[g.churned==1].assign(hit=g.p>t).groupby('age_group').hit.agg(['size','sum','mean']))

d = csv('catering_leads','lead_id')
dt = pd.to_datetime(d.created)
ready = dt + pd.Timedelta('30D')
print('created',dt.min(),dt.max(),'mature',ready.max())
for date in ['2026-05-01','2026-08-01','2026-10-26']:
    print(date, (dt<date).sum(),(ready<=date).sum())
num = ['guests','budget_pp','days_to_event','response_hours','repeat_client','tasting']
cat = ['channel','event_type','city','company_size','manager']
prep = ColumnTransformer([('n',make_pipeline(SimpleImputer(strategy='median',add_indicator=True),StandardScaler()),num),
                          ('c',make_pipeline(SimpleImputer(strategy='constant',fill_value='не указан'), OneHotEncoder(handle_unknown='ignore')),cat)])
m = make_pipeline(prep,LogisticRegression(max_iter=1000))
is_train = ready<='2026-05-01'
m.fit(d[is_train],d.converted[is_train])
live=d[dt.dt.month>=5].copy()
live['p']=m.predict_proba(live)[:,1]
for group,group_df in live.groupby(dt.dt.month):
    print(group,len(group_df),group_df.converted.mean(),group_df.p.mean(),roc_auc_score(group_df.converted,group_df.p))
for part in [live,live[live.channel=='соцсети']]:
    print('report',len(part),part.converted.sum(),part.p.mean(),roc_auc_score(part.converted,part.p))

s = csv('sites','site_id')
for algo in [LinearRegression(),RandomForestRegressor(min_samples_leaf=5,random_state=0)]:
    outcomes={}
    for city,part in s.groupby('city'):
        X = pd.get_dummies(part.drop(columns=['site_id','profit_k','city']), dtype=int)
        X.traffic = np.log(X.traffic)
        tr,te = train_test_split(X.index,test_size=.25,random_state=42)
        y = part.profit_k.loc[te].to_numpy()
        pred = algo.fit(X.loc[tr],part.profit_k.loc[tr]).predict(X.loc[te])
        top=pred.argsort()[-40:]
        rng=np.random.default_rng(0)
        surveys=np.stack([rng.choice(len(te),300,replace=False) for _ in range(1000)])
        assert np.all(np.diff(np.sort(surveys))>0)
        best=np.take_along_axis(surveys,(-pred[surveys]).argsort()[:,:40],axis=1)
        net=y[best].sum(axis=1)-5600
        print(type(algo).__name__, city,len(part), 'mean',part.profit_k.mean(),'pays',part.profit_k.gt(140).mean(),
              'r2,rmse',r2_score(y,pred),root_mean_squared_error(y,pred),'random,forecast,top',
              40*y.mean()-5600,pred[top].sum()-5600,y[top].sum()-5600,
              'business centers',part.loc[te[top]].place.eq('бизнес-центр').sum(),
              'risk',net.mean(),np.quantile(net,[.025,.975]),(net<0).mean())
        if (net<0).mean() <= .025:
            outcomes[city]=net.mean()
    print('choice',max(outcomes,key=outcomes.get,default=None))

with sqlite3.connect('file:site/data/final1.db?mode=ro', uri=True) as db:
    def table(name, keys):
        df=pd.read_sql_query('select * from '+name,db)
        profile(name,df,keys)
        return df
    shops=table('shops','shop_id')
    menu=table('menu','item_id')
    guests=table('guests','guest_id')
    orders=table('orders','order_id')
    lines=table('order_items',['order_id','item_id','price'])
    sessions=table('app_sessions',['guest_id','month'])
    complaints=table('complaints','complaint_id')
    pilot=table('pilot','guest_id').sort_values('guest_id')
assert (lines.eval('qty * price').groupby(lines.order_id).sum()==orders.set_index('order_id').amount).all()
cut=pd.Timestamp('2026-07-01')
print('birth 1900', guests.birth_year.eq(1900).sum(),'periods',orders.ordered_at.min(),orders.ordered_at.max(),pilot.bought_at.dropna().min(),pilot.bought_at.dropna().max())
o=orders[orders.ordered_at<'2026-07-01'].copy()
o['ts']=pd.to_datetime(o.ordered_at)
o['delivery']=o.channel.eq('доставка')
o['am']=o.ts.dt.hour.lt(10)&o.ts.dt.weekday.lt(5)
assert not o.payment.eq('абонемент').any()
print('orders pre/post',len(o),len(orders)-len(o),'before 10 July 1',orders.ordered_at.between('2026-07-01','2026-07-01 09:59:59').sum())
print(orders.loc[orders.guest_id.eq('F00430'),['ordered_at','payment','amount']])
agg=o.groupby('guest_id').agg(n=('order_id','size'),last=('ts','max'),avg=('amount','mean'),
                              deliv=('delivery','mean'),am=('am','mean'),shops=('shop_id','nunique'))
agg['recency']=(cut-agg.pop('last')).dt.total_seconds()/86400
items=lines.merge(menu[['item_id','category']],validate='m:1').merge(o[['order_id','guest_id']],validate='m:1')
agg['coffee']=items.category.eq('кофе').groupby(items.guest_id).mean()
agg['sessions']=sessions[sessions.month<'2026-07'].groupby('guest_id').sessions.sum()
agg['issues']=complaints[complaints.created_at<'2026-07-01'].guest_id.value_counts()
d=guests.join(shops.set_index('shop_id').city,on='home_shop_id',validate='m:1').join(agg,on='guest_id',validate='1:1').fillna({'n':0,'sessions':0,'issues':0})
d['tenure']=(cut-pd.to_datetime(d.reg_date)).dt.days
d['weekly']=d.n*7/d.tenure.clip(upper=122)
eligible=d[d.reg_date.lt('2026-06-01')&d.n.gt(0)]
cohort=pilot.merge(eligible,on='guest_id',validate='1:1')
assert len(cohort)==2400
off=cohort.loc[cohort.group_name=='предложение'].reset_index(drop=True)
ctrl=cohort.loc[cohort.group_name=='контроль']
rest=eligible[~eligible.guest_id.isin(pilot.guest_id)]
print('with orders, eligible, candidates',len(agg),len(eligible),len(rest))
print(cohort.groupby('group_name').bought.agg(['size','sum','mean']))
print('AUC leak, clean',roc_auc_score(off.bought,off.guest_id.map(orders.payment.eq('абонемент').groupby(orders.guest_id).mean())),roc_auc_score(off.bought,off.weekly))
num=['n','weekly','recency','avg','deliv','am','shops','tenure','coffee','sessions','issues']
cat=['source','city']
tr,te=train_test_split(off,test_size=.25,random_state=42,stratify=off.bought)
print('split',len(tr),tr.bought.sum(),len(te),te.bought.sum())
print(tr.groupby(pd.cut(tr.am,[-1,.2,.5,1])).bought.agg(['size','sum','mean']))
cv=StratifiedKFold(5,shuffle=True,random_state=42)
for est in [RandomForestClassifier(max_depth=8,min_samples_leaf=10,random_state=42),HistGradientBoostingClassifier(max_depth=3,learning_rate=.05,max_iter=200,random_state=42), LogisticRegression(max_iter=1000)]:
    prep=ColumnTransformer([('n',StandardScaler() if isinstance(est,LogisticRegression) else 'passthrough',num),
                            ('c',OneHotEncoder(handle_unknown='ignore'),cat)])
    model=make_pipeline(prep,est)
    score=cross_val_score(model,tr,tr.bought,cv=cv,scoring='roc_auc')
    print(type(est).__name__,score.mean(),score.std())
oof=cross_val_predict(model,tr,tr.bought,cv=cv,method='predict_proba')[:,1]
pc=model.fit(tr,tr.bought).predict_proba(ctrl)[:,1]
for price in (150,300,800):
    options={}
    for i in range(2,41,2):
        t=i/100
        hold=ctrl.loc[pc>t,'bought']
        n=(oof>t).sum()
        margin=1600*(tr.bought[oof>t].sum()-n*hold.mean())-price*n
        if len(hold) and margin>=0:
            options[t]=margin
    pick=max(options,key=options.get,default=None)
    print('price,chosen,OOF net',price,pick,options.get(pick,0))
    if price==150:
        t0=pick
on_test=model.predict_proba(te)[:,1]>t0
print('test',on_test.sum(),te.bought[on_test].sum(),1600*te.bought[on_test].sum()-150*on_test.sum(),'all',1600*te.bought.sum()-150*len(te))
model.fit(off,off.bought)
pc=model.predict_proba(ctrl)[:,1]
pr=model.predict_proba(rest)[:,1]
for t in (t0,0):
    org=ctrl.bought[pc>t]
    n=(pr>t).sum()
    buyers=pr[pr>t].sum()
    gross=buyers*1600-150*n
    print('threshold,contacts,cost,expected buyers,control n,buyers,organic expected,gross,net',t,n,n*150,buyers,len(org),org.sum(),n*org.mean(),gross,gross-1600*n*org.mean())
