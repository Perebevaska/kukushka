"""Recalculate a panel by independent SQLite joins. Compare each value with course setup."""
import sqlite3
from expert import root, tasks, os, pd, np, json, run
from sklearn.model_selection import GroupKFold, cross_validate, cross_val_predict
from sklearn.dummy import DummyClassifier
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.base import clone
run('01/versions','use raw threshold',True,sub=('round(float(np.sort(p11)[::-1][n10 - 1]), 3)','float(np.sort(p11)[::-1][n10 - 1])'))
run('01/versions','rounded changes audience',False,append='thr11=round(float(np.sort(p11)[::-1][n10 - 1]), 3)')
os.chdir(root/'site/data')
v={}
exec(tasks['01','versions']['setup']+'\n'+tasks['01','versions']['solution'],v)
p,k=v['p11'],v['n10']
raw=np.sort(p)[::-1][k-1]
print('threshold, n:',[(float(t),int((p>=t).sum())) for t in (raw,round(raw,3),1/3)])
g=pd.read_csv('guests_churn.csv')
print('guests',len(g),g.guest_id.nunique(),g.churned.sum(),g.isna().sum()[lambda x:x>0].to_dict())
log=pd.DataFrame(json.loads(s) for s in open('service_log.jsonl'))
log['ts']=pd.to_datetime(log.ts)
log['day']=log.ts.dt.date
print('service',len(log),log.request_id.nunique(),log.status.value_counts().to_dict(),log.ts.min(),log.ts.max())
print(pd.crosstab(log.day,log.status))
ok=log[log.status==200]
a=ok[ok.client=='app 3.2']
print('app 3.2 successes, guests, check >3000',len(a),a.payload.str['guest_id'].nunique(),(a.payload.str['avg_check']>3000).sum())
for f in [log.model_version=='1.1', (log.client=='app 3.2')&(log.status==200)&(log.payload.str['avg_check']>3000),log.status==500]:
    print(log[f].iloc[0].to_dict())
con=sqlite3.connect('file:office.db?mode=ro', uri=True)
def query(q,**params): return pd.read_sql_query(q,con,params=params)
for name,key,date in [('clients','client_id','created_at'),('contracts','client_id','start_date'),('orders','order_id','order_date'),('tickets','ticket_id','created_at'),('invoices','invoice_id','due_date')]:
    df=query('select * from '+name)
    print(name,len(df),df[key].nunique(),len(df.drop_duplicates()),df[date].min(),df[date].max(),df.isna().sum()[lambda x:x>0].to_dict())
print(query('select is_test,status,count(*) as n,min(amount),max(amount) from orders join clients using(client_id) group by is_test,status'))
tk=query('''select distinct ticket_id,client_id,t.created_at as event,c.created_at as registration,k.start_date as start from tickets t
join clients c using(client_id) join contracts k using(client_id)''')
for name,cond in [('A',tk.event<tk.registration),('B',(tk.event>=tk.registration)&(tk.event<tk.start))]:
    t=tk[cond]
    print(name,len(t),t.client_id.nunique(),t.head(1).to_dict('records'))
sql="""
with
active as (
 select client_id, employees, has_manager, own_machine,plan,city,coalesce(industry,'нет данных') industry,
 julianday(:d)-julianday(start_date) as tenure_days,
 case when date(:d,'start of month','+4 month','-1 day') <= '2026-09-30'
 then coalesce(end_date<=date(:d,'start of month','+4 month','-1 day'),0) end churn
 from clients join contracts using(client_id)
 where is_test=0 and start_date<=:d and (end_date is null or end_date>:d)
),
ord as (
 select client_id, count(*) filter(where order_date>date(:d,'-90 day')) orders_90,
 sum(case when order_date>date(:d,'-90 day') then amount else 0 end) as recent,
 sum(case when order_date<=date(:d,'-90 day') and order_date>date(:d,'-180 day') then amount else 0 end) as prior,
 julianday(:d)-julianday(max(order_date)) days,
 avg(late_min>0) filter(where order_date>date(:d,'-90 day') and status='доставлен') late
 from orders where order_date<=:d and status!='отменён' group by client_id
),
calls as (
 select client_id,count(distinct ticket_id) t,count(distinct ticket_id) filter(where category='счёт') b
 from tickets where created_at>date(:d,'-90 day') and created_at<=:d group by client_id
),
bill as (
 select client_id,avg(delay) filter(where nr<=3) as delay3,sum(unpaid) as overdue
 from (select client_id,row_number() over(partition by client_id order by due_date desc) nr,
 max(0,julianday(min(:d,coalesce(paid_date,:d)))-julianday(due_date)) delay,
 (due_date<:d and (paid_date is null or paid_date>:d)) unpaid
 from invoices where due_date<=:d) group by client_id
)
select active.*,coalesce(orders_90,0) orders_90,coalesce(recent,0) revenue_90,coalesce((recent-prior)/(recent+prior+1),0) revenue_trend,
 coalesce(days,tenure_days) days_since_order,coalesce(late,0) late_share_90,coalesce(t,0) tickets_90,coalesce(b,0) tickets_bill_90,
 coalesce(delay3,0) pay_late_last3,coalesce(overdue,0) overdue_now
 from active left join ord using(client_id) left join calls using(client_id) left join bill using(client_id)
 order by client_id
"""
ns={}
exec(tasks['06','profit']['setup'],ns)
F=ns['CAT']+ns['NUM']
snap=[]
for d in ['2025-09-30','2025-12-31','2026-03-31','2026-06-30','2026-09-30']:
    frame=query(sql,d=d)
    frame["churn"]=frame.churn.astype("Int64")
    expected=ns['snapshot'](d).sort_values('client_id').reset_index(drop=True)
    pd.testing.assert_frame_equal(frame,expected[frame.columns],check_dtype=False,check_exact=False,atol=1e-8,rtol=1e-10)
    print(d,len(frame),frame.churn.count(),frame.churn.sum(),frame.revenue_90.min(),(frame.revenue_90<0).sum(),(frame.revenue_90==0).sum(),frame.orders_90.mean(),frame.revenue_90.mean(),frame.late_share_90.mean())
    cut=pd.Timestamp(d)
    source=ns['tickets']
    for label,cond in [('A',tk.event<tk.registration),('AB',tk.event<tk.start)]:
        bad=tk.loc[cond,'ticket_id']
        ns['tickets']=source[~source.ticket_id.isin(bad)]
        delta=expected.set_index('client_id')[['tickets_90','tickets_bill_90']]-ns['build_features'](d)[['tickets_90','tickets_bill_90']]
        print('without',label,'offices',(delta.tickets_90!=0).sum(),'events',delta.tickets_90.sum(),'bill',delta.tickets_bill_90.sum())
    ns['tickets']=source
    snap.append(expected)
con.close()
print('All 5 dates, ID, target and 16 features match independent SQL')
c=pd.Timestamp('2026-06-30')
orig=ns['build_features'](c)
for table,date,field,value in [('orders','order_date','amount',999999),('tickets','created_at','category','счёт'),('invoices','paid_date','paid_date',pd.Timestamp('2027-01-01'))]:
    source=ns[table]
    changed=source.copy()
    mask=changed[date]>c
    changed.loc[mask,field]=value
    ns[table]=changed
    pd.testing.assert_frame_equal(orig,ns['build_features'](c))
    ns[table]=source
    print(table,mask.sum(),'future rows ignored')
train=pd.concat(snap[:3],ignore_index=True)
assert not train.duplicated(['client_id','cutoff']).any()
print('training',len(train),train.client_id.nunique(),train.churn.sum())
cv=list(GroupKFold(5).split(train,groups=train.client_id))
print('office overlap',[len(set(train.iloc[i].client_id)&set(train.iloc[j].client_id)) for i,j in cv])
models={'dummy':DummyClassifier(strategy='prior'),**ns['_candidates']}
scores={}
for name,m in models.items():
    stats=cross_validate(m,train[F],train.churn,cv=cv,scoring=['roc_auc','average_precision'])
    scores[name]=stats['test_roc_auc'].mean()
    print(name,{k:[float(v.mean()),float(v.std())] for k,v in stats.items() if k.startswith('test_')})
m=models[max(scores,key=scores.get)]
train['p']=cross_val_predict(m,train[F],train.churn,cv=cv,method='predict_proba')[:,1]
def rank(x,k=150,s=.5):
    x=x.copy()
    x['gain']=x.p*s*.35*12*x.revenue_90/3-1500-.2*x.revenue_90/3
    return x[x.gain>0].sort_values(['gain','client_id'],ascending=[False,True]).head(k)
def money(x,s=.5):
    R=x.revenue_90/3
    costs=len(x)*1500
    offer=.2*R.sum()
    kept=(x.churn*R).sum()*12*.35*s if x.churn.notna().all() else np.nan
    print('contacts, cost, discount, retained, scenario, expected',len(x),costs,offer,kept,kept-costs-offer,(x.p*R).sum()*12*.35*s-costs-offer)
for d,t in train.groupby('cutoff'):
    q=rank(t)
    print(d, q.p.mean(),q.churn.mean())
    money(q)
june=snap[3].drop(columns='churn').copy()
june['p']=clone(m).fit(train[F],train.churn).predict_proba(june[F])[:,1]
chosen=rank(june).client_id.tolist()
june=june.merge(snap[3][['client_id','churn']],on='client_id',validate='one_to_one')
for name,t in [('all',june),*list(june.groupby(june.client_id.isin(train.client_id)))]:
    print('June previously seen',name,len(t),t.churn.sum(),roc_auc_score(t.churn,t.p),average_precision_score(t.churn,t.p))
q=june.set_index('client_id',drop=False).loc[chosen]
rule=june.sort_values(['revenue_trend','client_id'])
for name,t in [('model',q),('rule',rule.head(150)),('same-size rule',rule.head(len(q))),('none',june.head(0)),('all',june)]:
    print(name,'churned',t.churn.sum())
    money(t)
for s in [.3,.5,.7]:
    print('fixed then reselected',s)
    money(q,s)
    money(rank(june,s=s),s)
full=pd.concat(snap[:4],ignore_index=True)
model=clone(m).fit(full[F],full.churn)
def release(x):
    x=x.assign(p=model.predict_proba(x[F])[:,1])
    for k in [150,3,0]:
        q=rank(x,k)
        print('September',k,q.head(3)[['client_id','city','p','gain']].to_dict('records'),'rounded line sum',q.gain.round().sum())
        money(q)
release(snap[4])
source=ns['orders'].copy()
ns['orders']=source[~source.client_id.eq('C0115')]
print('Counterfactual input without orders for C0115')
release(ns['snapshot']('2026-09-30'))
tied=pd.DataFrame(dict(client_id=['C','B','A'],p=[.2,.2,.2],revenue_90=[90001,90000,90000]))
print('Tie and near-tie',rank(tied,2)[['client_id','gain']].to_dict('records'))
print('Transfer',sorted([(k,p*.5*loss-300) for k,p,loss in [('A1',.8,1250),('B2',.2,10000),('C3',.5,2000),('D4',.5,2000),('E5',.9,200)]],key=lambda t:(-t[1],t[0])))
