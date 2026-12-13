"""Из корня проекта. Независимая сверка срезов из SQLite и сумм без округления строк."""
from pathlib import Path
import sys
import sqlite3
import pandas as pd
import numpy as np
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import GroupKFold, cross_val_predict, cross_val_score
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.metrics import roc_auc_score

def source(path='site/data/office.db'):
    return sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro', uri=True)

def features(db, date):
    return pd.read_sql("""
    WITH contracts_now AS (
        SELECT client_id, plan, city, coalesce(industry,'нет данных') industry,
               employees, has_manager, own_machine, julianday(:d)-julianday(start_date) tenure_days
        FROM clients c JOIN contracts k USING(client_id)
        WHERE is_test=0 AND start_date<=:d AND (end_date IS NULL OR end_date>:d)),
    o AS (
        SELECT client_id, count(*) FILTER(WHERE order_date>date(:d,'-90 days')) orders_90,
               sum(CASE WHEN order_date>date(:d,'-90 days') THEN amount ELSE 0 END) revenue_90,
               sum(CASE WHEN order_date<=date(:d,'-90 days') AND order_date>date(:d,'-180 days') THEN amount ELSE 0 END) prev,
               julianday(:d)-julianday(max(order_date)) days_since_order,
               avg(late_min>0) FILTER(WHERE order_date>date(:d,'-90 days') AND status='доставлен') late
        FROM orders WHERE order_date<=:d AND status!='отменён' GROUP BY client_id),
    t AS (
        SELECT client_id, count(distinct ticket_id) n, count(distinct ticket_id) FILTER(WHERE category='счёт') b
        FROM tickets WHERE created_at>date(:d,'-90 days') AND created_at<=:d GROUP BY client_id),
    i AS (
        SELECT client_id, due_date, min(:d,coalesce(paid_date,:d)) paid, paid_date,
               row_number() over(partition by client_id order by due_date DESC) seq
        FROM invoices WHERE due_date<=:d),
    v AS (
        SELECT client_id, avg(max(julianday(paid)-julianday(due_date),0)) FILTER(WHERE seq<=3) pay,
               count(*) FILTER(WHERE due_date<:d AND (paid_date IS NULL OR paid_date>:d)) overdue
        FROM i GROUP BY client_id)
    SELECT c.*, coalesce(o.orders_90,0) orders_90, coalesce(o.revenue_90,0) revenue_90,
           coalesce((o.revenue_90-prev)/(o.revenue_90+prev+1),0) revenue_trend,
           coalesce(days_since_order,tenure_days) days_since_order, coalesce(late,0) late_share_90,
           coalesce(n,0) tickets_90, coalesce(b,0) tickets_bill_90, coalesce(pay,0) pay_late_last3,
           coalesce(overdue,0) overdue_now
    FROM contracts_now c LEFT JOIN o USING(client_id) LEFT JOIN t USING(client_id) LEFT JOIN v USING(client_id)
    ORDER BY client_id
    """, db, params={'d':date},index_col='client_id')

def labels(db, date):
    end = pd.Timestamp(date) + pd.offsets.MonthEnd(3)
    assert end<=pd.Timestamp('2026-09-30')
    return pd.read_sql("""SELECT client_id, coalesce(end_date<=:end,0) y
        FROM clients JOIN contracts USING(client_id) WHERE is_test=0 AND start_date<=:d
        AND (end_date IS NULL OR end_date>:d) ORDER BY client_id""",db,
        params={'d':date,'end':str(end.date())},index_col='client_id').y

def ranked(frame, p, limit, saved=.5):
    e=frame.assign(p=p,expected=(p*saved*4.2-.2)*frame.revenue_90/3-1500)
    return e[e.expected>0].sort_values(['expected','client_id'],ascending=[False,True]).head(limit)

def money(f, p, saved=.5):
    rev=f.revenue_90/3
    gross=4.2*saved*(p*rev).sum()
    print('n', len(f), 'звонки', len(f)*1500,'скидки',rev.sum()*.2,'маржа',gross,'чистая',gross-len(f)*1500-rev.sum()*.2)

def run():
    print(sys.version.split()[0],sklearn.__version__,pd.__version__,np.__version__)
    db=source()
    dates=['2025-09-30','2025-12-31','2026-03-31','2026-06-30','2026-09-30']
    print('Расторжений в последний день месяца', db.execute("select count(*) from contracts where end_date=date(end_date,'start of month','+1 month','-1 day')").fetchone()[0])
    for dt in dates:
        z=features(db,dt)
        assert z.index.is_unique and z.notna().all().all()
        print(dt,len(z),'возвраты превысили продажи',sum(z.revenue_90<0))
    temp=sqlite3.connect(':memory:')
    db.backup(temp)
    temp.execute("UPDATE orders SET amount=amount+999999 WHERE order_date>'2026-06-30'")
    pd.testing.assert_frame_equal(features(db,dates[3]),features(temp,dates[3]))
    assert not features(db,dates[4]).equals(features(temp,dates[4]))
    print('Ранние признаки после изменения будущих продаж совпали')
    train=pd.concat([features(db,d).assign(y=labels(db,d),cut=d) for d in dates[:3]])
    print('Срезы обучения', len(train), train.index.nunique())
    assert not train.reset_index().duplicated(['client_id','cut']).any()
    X=train.drop(columns=['cut','y'])
    y=train.y
    folds=list(GroupKFold(5).split(X,y,X.index))
    assert all(set(X.index[a]).isdisjoint(X.index[b]) for a,b in folds)
    def prep(scale=True):
        return ColumnTransformer([('cats',OneHotEncoder(handle_unknown='ignore'),[0,1,2])],
                                 remainder=StandardScaler() if scale else 'passthrough')
    models={'lr':make_pipeline(prep(),LogisticRegression(max_iter=2000)),
            'knn':make_pipeline(prep(),KNeighborsClassifier(25)),
            'boost':make_pipeline(prep(False),HistGradientBoostingClassifier(max_depth=3,learning_rate=.05,max_iter=200,random_state=42))}
    quality={k:cross_val_score(m,X,y,cv=folds,scoring='roc_auc').mean() for k,m in models.items()}
    print('ROC-AUC', quality)
    model=models[max(quality,key=quality.get)]
    train['p']=cross_val_predict(model,X,y,cv=folds,method='predict_proba')[:,1]
    for date,block in train.groupby('cut'):
        q=ranked(block,block.p,150)
        print(date,'уходы',block.y.sum(),'ожидаемая', q.expected.sum(), 'факт ухода / сценарий')
        money(q,q.y)
    june=features(db,dates[3])
    p=model.fit(X,y).predict_proba(june)[:,1]
    frozen=ranked(june,p,150)
    rule=june.sort_values(['revenue_trend','client_id']).head(150)
    j=labels(db,dates[3])
    print('Июнь',roc_auc_score(j,p),'уходы',j.sum(), 'в очереди',j.loc[frozen.index].sum())
    for name,q in [('модель',frozen),('правило',rule),('все',june)]:
        print(name)
        money(q,j.loc[q.index])
    for saved in (.3,.5,.7):
        print('Фиксация и переотбор',saved)
        money(frozen,j.loc[frozen.index],saved)
        q=ranked(june,p,150,saved)
        money(q,j.loc[q.index],saved)
    score=features(db,dates[4])
    prob=model.fit(pd.concat([X,june]),pd.concat([y,j])).predict_proba(score)[:,1]
    for limit in (150,3,0):
        q=ranked(score,prob,limit)
        print('Сентябрь',limit,q.index[:3].to_list())
        money(q,q.p)
    assert abs(ranked(score,prob,3).expected.sum()-124874)<.5
    toy=pd.DataFrame({'revenue_90':[10000]*4},index=pd.Index(['D','A','C','B'],name='client_id'))
    assert ranked(toy,np.array([.5,.5,.5,.6]),3).index.to_list()==['B','A','C']
if __name__=='__main__':
    run()
