"""Независимый расчёт проекта и двух запросов по смене без кода карточек."""
import json
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys

import numpy as np
import pandas as pd
import joblib
from sklearn.compose import make_column_transformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GridSearchCV, KFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

data = Path(__file__).resolve().parents[3] / 'site/data'
leads = pd.read_csv(data/'catering_leads.csv', parse_dates=['created'])
labels = pd.read_csv(data/'catering_labels.csv', parse_dates=['created','target_end_exclusive','label_available_at','evaluation_date'])
assert leads.lead_id.notna().all() and labels.lead_id.notna().all()
frame = leads.merge(labels.sample(frac=1, random_state=5), on=['lead_id', 'created'], validate='one_to_one')
assert len(frame) == leads.lead_id.nunique() == labels.lead_id.nunique() == len(leads) == len(labels) == 3000
assert (frame.target_end_exclusive == frame.created + pd.Timedelta(days=30)).all()
assert (frame.label_available_at == frame.target_end_exclusive).all()
assert (frame.label_available_at <= frame.evaluation_date).all()
start = pd.Timestamp('2026-07-21 10:58')
history = frame.label_available_at.lt(start)
test = frame.created.ge(start)
assert (history.sum(), test.sum()) == (1869, 750)
X = pd.read_csv(data/'catering_leads.csv', index_col='lead_id').drop(columns=['converted','contract_rub'])
y = leads.set_index('lead_id').converted
train_x, train_y = X[history.to_numpy()], y[history.to_numpy()]
test_x, test_y = X[test.to_numpy()], y[test.to_numpy()]
assert test_y.sum() == 94
folds = KFold(5, shuffle=True, random_state=42)
reports = {'last_label':str(frame.label_available_at.max()), 'test_deals':int(test_y.sum())}

def chain(early):
    num = ['guests', 'budget_pp', 'days_to_event', 'repeat_client', 'tasting', 'weekday', 'hour', 'evening']
    if not early:
        num.append('response_hours')
    cat = ['city', 'company_size', 'manager', 'channel', 'event_type']
    columns = make_column_transformer(
        (make_pipeline(SimpleImputer(strategy='constant', fill_value='не указан'), OneHotEncoder(handle_unknown='ignore')),cat),
        (make_pipeline(SimpleImputer(strategy='median'), StandardScaler()),num))
    return make_pipeline(FunctionTransformer(lead_clock), columns, LogisticRegression(max_iter=2000))

def ranking(scores):
    return pd.Series(scores, index=test_x.index).sort_index().sort_values(ascending=False, kind='stable').index

with TemporaryDirectory() as temp:
    path = Path(temp)
    (path/'lead_features.py').write_text('''import pandas as pd
def lead_clock(rows):
    t = pd.to_datetime(rows.created)
    return rows.assign(weekday=t.dt.weekday, hour=t.dt.hour, evening=t.dt.hour.ge(19).astype(int))
''')
    sys.path.insert(0,temp)
    from lead_features import lead_clock
    search = GridSearchCV(chain(False), {'logisticregression__C':[10,1,.1,.01],
        'logisticregression__class_weight':['balanced',None]}, scoring='roc_auc', cv=folds)
    search.fit(train_x, train_y)
    reports['winner'] = search.best_params_
    reports['cv_auc'] = round(float(search.best_score_), 6)
    reports['spread'] = round(float(np.ptp(search.cv_results_['mean_test_score'])), 6)
    scores = search.predict_proba(test_x)[:,1]
    reports['auc'] = round(float(roc_auc_score(test_y, scores)), 6)
    now = chain(True).fit(train_x.drop(columns='response_hours'), train_y)
    early_scores = now.predict_proba(test_x.drop(columns='response_hours'))[:,1]
    for wait in [.5, 120]:
        np.testing.assert_allclose(early_scores, now.predict_proba(test_x.assign(response_hours=wait))[:,1])
    listed = test_x.index[test_x.channel.eq('рекомендация') | test_x.repeat_client.eq(1)].sort_values()
    after, before = ranking(scores), ranking(early_scores)
    for name, ids in {'rule':listed, 'equal':after[:len(listed)], 'after':after[:225], 'early':before[:225]}.items():
        reports[name] = {'places':len(ids),'caught':int(test_y.loc[ids].sum()),'last':ids[-1]}
    reports['common'] = len(after[:225].intersection(before[:225]))
    assert [reports[key]['caught'] for key in ('rule','equal','after','early')] == [57,64,72,72]
    assert len(listed) == 166 and reports['common'] == 185
    probe = test_x.iloc[:2,::-1].assign(channel='новый', created=['2026-11-01 18:59','2026-11-01 19:00'], budget_pp=np.nan)
    probe.to_csv(path/'two.csv', index=False)
    joblib.dump(search.best_estimator_,path/'saved.joblib')
    second = subprocess.check_output([sys.executable,'-B','-c',"""import pandas as pd, joblib, json
print(json.dumps(joblib.load('saved.joblib').predict_proba(pd.read_csv('two.csv')).tolist()))"""], cwd=path)
    np.testing.assert_allclose(json.loads(second), search.predict_proba(probe))
    reports['fresh_process'] = json.loads(second)

shift = pd.read_csv(data/'catering_shift.csv')
assert shift.lead_id.nunique() == len(shift) == 40 and shift.converted.sum() == 10
db = sqlite3.connect(':memory:')
shift.sample(frac=1, random_state=71).to_sql('shift',db,index=False)
for metric in ('points', 'model'):
    rows = db.execute(f'''select lead_id, {metric}, converted, row_number() over(order by {metric} desc, lead_id)
                        from shift order by 4''').fetchall()
    for k in (12,8):
        assert rows[k-1][1] == rows[k][1]
        hits = sum(r[2] for r in rows[:k])
        reports[f'{metric}-{k}'] = {'queue':[r[0] for r in rows[:k]], 'tie':rows[k][1],
           'next':rows[k][0], 'precision':f'{hits}/{k}', 'recall':f'{hits}/{shift.converted.sum()}'}
print(json.dumps(reports,ensure_ascii=False,indent=2))
