"""Reproduce the calendar, project and transfer examples independently of card checkers."""
import hashlib
from pathlib import Path
import platform
import random
import sys
import tempfile

import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
from sklearn.linear_model import LinearRegression
from sklearn.metrics import root_mean_squared_error as rmse
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools'))
import gen_data

H = pd.Timedelta(hours=1)
T = pd.Timestamp
promos = pd.to_datetime(['2026-04-17','2026-05-22','2026-06-19','2026-07-24','2026-08-21'])


def source():
    print(platform.python_version(), pd.__version__, np.__version__, sklearn.__version__)
    path = ROOT/'site/data/app_orders.csv'
    with tempfile.TemporaryDirectory(prefix='exp12-') as tmp:
        gen_data.OUT = Path(tmp)
        gen_data.gen_chapter12(random.Random(12012))
        assert (Path(tmp)/path.name).read_text().splitlines() == path.read_text().splitlines()
    print('sha256', hashlib.sha256(path.read_bytes()).hexdigest())
    s = pd.read_csv(path, parse_dates=['datetime'], index_col='datetime').orders
    assert s.index.equals(pd.date_range('2026-03-01','2026-08-31 23:00',freq='h'))
    assert s.notna().all() and s.ge(0).all() and pd.api.types.is_integer_dtype(s)
    print('n, sum, zeros', len(s), s.sum(), s.eq(0).sum())
    print('daytime zeros', list(s[s.eq(0)].between_time('08:00','20:00').index))
    print('lag correlations', {k:round(s.autocorr(k),4) for k in (1,24,168)})
    daily = s.resample('D').sum(min_count=24)
    weekly = daily.resample('W').agg(['mean','count'])
    print('best full week', weekly.query('count==7')['mean'].nlargest(1).to_dict())
    return s


def calendar(s):
    target = pd.date_range('2026-07-01', periods=24, freq='h')
    for hour,delay in ((20,0),(20,2),(19,0),(18,0)):
        issue = T('2026-06-30') + hour*H
        last = issue - (1+delay)*H
        hist = s.loc[:last]
        if hour==18:
            hist = hist.drop(T('2026-06-24 10:00'))
        week = hist.reindex(target-168*H)
        day = hist.reindex(target-24*H)
        print('issue, delay, last, first/last lag, lag24 available', issue,delay,last,
              (target[0]-last)//H,(target[-1]-last)//H, day.count())
        if hour==20 and delay==0:
            print('lag 24 for 10h/21h', day.iloc[[10,21]].to_list(), 'week', week.to_list())
        if hour==18:
            assert week.isna().sum()==1 and pd.isna(week.iloc[10])
            assert hist.index[hist.index.get_loc(T('2026-06-24 11:00'))-1]==T('2026-06-24 09:00')
            print('missing week key',week[week.isna()].index[0], 'daily reserve', day.iloc[10])
            print('recorded zero', hist.loc['2026-06-03 12:00'])
    for delay in (0,2):
        last = T('2026-12-02 16:00')-(1+delay)*H
        print('library last hour, lag',last,(T('2026-12-03 18:00')-last)//H)


def features(history, stamps):
    # Explicit time keys. No dependence on row positions.
    def lag(k):
        return history.reindex(stamps-k*H).to_numpy()
    x = pd.DataFrame(index=stamps)
    x['hour'],x['dow'] = stamps.hour, stamps.dayofweek
    x['weekend'] = (x.dow>=5).astype(int)
    x['promo'] = (stamps.normalize().isin(promos)&x.hour.between(10,20)).astype(int)
    x['lag_48'],x['lag_168'] = lag(48), lag(168)
    x['roll'] = np.mean([lag(i) for i in range(28,52)], axis=0)
    x['mean4w'] = np.nanmean([lag(i*168) for i in range(1,5)], axis=0)
    assert x.notna().all().all()
    return x


def workers(q, capacity=6):
    return np.maximum(1,np.ceil(q/capacity)).astype(int)


def evaluate(df):
    actual = df.orders
    open_df = df.between_time('07:00','22:00')
    assert len(df)==744 and len(open_df)==496
    assert workers(np.array([6,7])).tolist()==[1,2]
    print('plan rmse rmse_work wape_work coverage_all coverage_work short_hours short_rate deficit extra cost3 cost1 shortages_at_18')
    for name in df.columns.drop('orders'):
        error = rmse(actual,df[name])
        covered = (df[name]>=actual)
        oh = covered.loc[open_df.index]
        diff = workers(open_df[name])-workers(open_df.orders)
        deficit,extra = -diff.clip(upper=0).sum(),diff.clip(lower=0).sum()
        work_error = rmse(open_df.orders, open_df[name])
        work_wape = (open_df.orders-open_df[name]).abs().sum()/open_df.orders.sum()
        print(name,round(error,6),round(work_error,6),round(work_wape,6),
              covered.sum(),oh.sum(),diff.lt(0).sum(),round(diff.lt(0).mean(),3),
              deficit,extra,3*deficit+extra,deficit+extra,diff.at_time('18:00').lt(0).sum())
    print('meets', rmse(actual,df.model)<=4.3 and rmse(actual,df.model)<rmse(actual,df.rule4))


def project(s):
    june = T('2026-06-30 20:00')
    july = T('2026-07-31 20:00')
    train = pd.date_range('2026-03-08',june-H,freq='h')
    val = pd.date_range('2026-07-01',july-H,freq='h')
    fit = pd.date_range(train[0],july-H,freq='h')
    assert (len(train),len(val),len(fit))==(2756,740,3500)
    early = s.loc[:july-H]
    x = features(early,fit)
    pd.testing.assert_frame_equal(x.loc[train],features(s.loc[:june-H],train))
    for day in pd.date_range('2026-07-01','2026-07-31'):
        issued = val[val.normalize()==day]
        pd.testing.assert_frame_equal(x.loc[issued],features(s.loc[:day-5*H],issued))
    for n in (4,8):
        pred = pd.concat([early.shift(k*168) for k in range(1,n+1)],axis=1).loc[val].mean(axis=1)
        print('July 740',n,rmse(early.loc[val],pred))
    models = dict(linear=LinearRegression(), hgb=HGB(random_state=0), hgb_depth3=HGB(random_state=0,max_depth=3),
                  hgb_l2=HGB(random_state=0,l2_regularization=1.0))
    scores = {k:rmse(early.loc[val],m.fit(x.loc[train],early.loc[train]).predict(x.loc[val])) for k,m in models.items()}
    print('July RMSE',scores)
    assert min(scores,key=scores.get)=='hgb_depth3'
    cv = TimeSeriesSplit(n_splits=3,gap=28)
    for tr,te in cv.split(x):
        last = fit[te[0]].normalize()-5*H
        assert fit[tr[-1]]<=last and te[0]-tr[-1]==29
        print('fit ends, test begins/ends, last known',fit[tr[-1]],fit[te[0]],fit[te[-1]],last)
    gs = GridSearchCV(HGB(random_state=0),{'max_depth':[2,3,None],'learning_rate':[0.05,0.1]},
                      scoring='neg_root_mean_squared_error',cv=cv).fit(x,early.loc[fit])
    print('params, CV RMSE',gs.best_params_,-gs.best_score_)
    q = HGB(random_state=0,loss='quantile',quantile=.8,**gs.best_params_).fit(x,early.loc[fit])
    predictions = []
    for day in pd.date_range('2026-08-01','2026-08-31'):
        target = pd.date_range(day, periods=24, freq='h')
        cutoff = day-4*H
        known = s.loc[:cutoff-H]
        blank = known.reindex(pd.date_range(s.index[0],target[-1],freq='h'))
        assert blank.loc[cutoff:].isna().sum()==28
        inputs = features(blank,target)
        altered = s.copy()
        altered.loc[cutoff:] += 1000
        pd.testing.assert_frame_equal(inputs,features(altered,target),check_dtype=False)
        pred = pd.DataFrame(index=target)
        pred['rule4'] = inputs.mean4w
        pred['rule8'] = np.mean([known.loc[target-k*168*H].values for k in range(1,9)],axis=0)
        pred['model'] = gs.predict(inputs).clip(min=0)
        pred['q80'] = q.predict(inputs).clip(min=0)
        assert pred.notna().all().all()
        predictions.append(pred)
    issued = pd.concat(predictions,verify_integrity=True)
    assert issued.index.equals(s.loc['2026-08'].index)
    print('first day, mean model staff (24 with overnight zeros)')
    plan = workers(issued.model.iloc[:24])
    print(plan.where((plan.index.hour>=7)&(plan.index.hour<=22),0).to_list())
    evaluate(issued.join(s,how='left'))
    full = s.loc['2026-07'].index
    for hours in [740,743,744]:
        print('retrospective July, 4-week', hours, rmse(s.loc[full[:hours]],features(s,full[:hours]).mean4w))


def transfer():
    demand = np.array([0,9,14])
    for name,p in [('A',[2,7,14]), ('B',[0,13,16])]:
        v = workers(np.array(p),7)-workers(demand,7)
        deficit,extra = -v.clip(max=0).sum(),v.clip(min=0).sum()
        print('library WAPE and two prices', name,np.abs(demand-p).sum()/demand.sum(),
              500*deficit+100*extra,100*deficit+500*extra)
    calls = np.array([17,13,0,10,17,24])[1:4]
    for n in [2,3]:
        v = n-workers(calls)
        print('call centre',n,'cost',-300*v.clip(max=0).sum()+100*v.clip(min=0).sum())


if __name__ == '__main__':
    data = source()
    calendar(data)
    project(data)
    transfer()
