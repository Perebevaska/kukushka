from acceptance_runner import Chapter, ROOT
import pandas as pd
import numpy as np
from sklearn.base import TransformerMixin,BaseEstimator
from sklearn.model_selection import KFold

with Chapter('ch07') as c:
    c.probe('09-project','metric',expected=True)
    c.probe('09-project','final',expected=True)
    c.probe('09-project', 'pipe', expected=True)
    pipe = c.tasks['09-project', 'pipe']['solution']
    reversed_rows = pipe.replace(
        'pre = make_pipeline',
        'X_train, y_train = X_train.iloc[::-1], y_train.iloc[::-1]\npre = make_pipeline',
        1,
    )
    c.probe('09-project', 'pipe', code=reversed_rows)

    c.probe('09-project', 'grid', expected=True)
    reordered_grid = """
from sklearn.model_selection import GridSearchCV
params = {"model__C": [10, 1, 0.1, 0.01], "model__class_weight": ["balanced", None]}
grid = GridSearchCV(pipe, params, cv=kf, scoring="roc_auc").fit(X_train, y_train)
res = pd.DataFrame(grid.cv_results_).iloc[::-1].reset_index(drop=True)
best_params = grid.best_params_
best_auc = round(grid.best_score_, 3)
spread = round(res['mean_test_score'].max() - res['mean_test_score'].min(), 3)
"""
    c.probe('09-project', 'grid', code=reordered_grid, expected=True)
    c.probe('09-project', 'grid', suffix='res["mean_test_score"] = res["mean_test_score"].round(3)', expected=True)
    c.probe('09-project', 'grid', suffix="res['mean_test_score'] = res['mean_test_score'].to_numpy()[::-1]")
    c.probe('09-project', 'grid', suffix="""
close_rows = [2, 6]
res.loc[close_rows, 'mean_test_score'] = res.loc[close_rows, 'mean_test_score'].to_numpy()[::-1]
""")
    c.probe('09-project', 'grid', suffix='res["param_model__C"] = res["param_model__C"].iloc[::-1].to_numpy()')
    c.probe('09-project', 'grid', suffix='grid.fit(X_test, y_test)')
    c.probe('09-project', 'grid', suffix='grid.best_estimator_.fit(X_test, y_test)')

    c.probe('09-project', 'speed', expected=True)
    speed = c.tasks['09-project', 'speed']['solution']
    fit_now = '.fit(X_train, y_train)'
    predict_now = 'now.predict_proba(X_test)'
    without_response = (
        speed.replace('now = Pipeline(', 'intake = Pipeline(')
        .replace(fit_now, '.fit(X_train.drop(columns="response_hours"), y_train)')
        .replace(predict_now, 'intake.predict_proba(X_test.drop(columns="response_hours"))')
    )
    c.probe('09-project', 'speed', code=without_response + '\nnow = pd.Timestamp.now()', expected=True)
    with_response = speed.replace('num_now = [c for c in num if c != "response_hours"]', 'num_now = num')
    c.probe('09-project', 'speed', code=with_response)

    setup=c.tasks['09-project','final']['setup']
    ns={};exec(setup,ns)
    final=ns['X_test']; train=ns['X_train']
    assert pd.to_datetime(train.created).max()+pd.Timedelta(days=30)<pd.to_datetime(final.created).min()
    assert len(final)==750
    print('OK disjoint mature temporal windows',len(train),len(final))
source=(ROOT/'content/ch07/07b-own-steps.md').read_text()
start=source.index('class RateBy('); end=source.index('\ng = pd.read_csv',start)
ns=dict(pd=pd,np=np,TransformerMixin=TransformerMixin,BaseEstimator=BaseEstimator,KFold=KFold)
exec(source[start:end],ns)
X=pd.DataFrame({'city':['singleton'+str(i) for i in range(10)]}); y=pd.Series([0,1]*5)
t=ns['RateBy'](); a=t.fit_transform(X,y); y2=y.copy(); y2.iloc[0]=1-y2.iloc[0]
b=ns['RateBy']().fit_transform(X,y2)
assert a.loc[0,'churn_rate_city']==b.loc[0,'churn_rate_city']
assert np.isfinite(t.transform(pd.DataFrame({'city':['new',None]})).churn_rate_city).all()
print('OK OOF own-target mutation, unseen fallback')
