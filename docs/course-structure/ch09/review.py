"""Независимые пробы главы 9. Запуск через review.mjs из корня проекта."""
import json
import sys
import numpy as np
import pandas as pd
import sklearn
import pyodide
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from _dsc_harness import run


def emit(**row):
    print(json.dumps(row, ensure_ascii=False, allow_nan=False))


emit(pyodide=pyodide.__version__, python=sys.version.split()[0], numpy=np.__version__,
     pandas=pd.__version__, sklearn=sklearn.__version__)


def tasks(path):
    with open(path) as src:
        return {t['lesson'][5:] + '/' + t['id']: t for t in json.load(src)
                if t['lesson'].startswith('ch09/') and t['kind'] == 'task'}


before, current = tasks('frozen.json'), tasks('tasks.json')
errors = []


def probe(label, tail, expected):
    card = current[key]
    code = before[key]['starter'].split('    ...')[0].rstrip() + '\n' + tail
    result = run(code, card['check'], card.get('setup'), card['display'])
    check = result.get('check') or {}
    passed = check.get('passed')
    emit(card=key, probe=label, expected=expected, passed=passed, msg=check.get('msg'),
         error=result.get('error'), out=result.get('out', '').strip())
    if not result.get('ok') or passed != expected:
        errors.append(label)


key = '01-vectors/neighbors-scale'
neighbors = '''    d = ((A-A[i])**2).sum(axis=1)
    return sorted((j for j in range(len(A)) if j != i), key=lambda j:(d[j],-j))[:k]
near_raw = nearest(G, 0)
near_scaled = nearest(G/G.std(axis=0), 0)
common = len(set(near_raw).intersection(near_scaled))
dominant = cols[np.var(G, axis=0).argmax()]
print(near_raw, near_scaled, common, dominant)'''
probe('Reverse tie', neighbors, True)
probe('Drop first zero', neighbors.replace('if j != i', 'if j != np.argmin(d)'), False)
probe('Fractional indices', neighbors + '\nnear_raw = [j+.1 for j in near_raw]', False)

key = '02-matrices/gram'
gram = '''diag_ok = np.allclose(G.diagonal(), np.einsum("ij,ij->j",X,X))
off_ok = np.isclose(G[1,0], np.dot(*X.T))
Xc = np.subtract(X, np.mean(X,axis=0))
C = np.cov(X.T)
cov_ok = np.allclose(C*(n-1), Xc.T @ Xc)
corr = round(C[1,0]/np.prod(C.diagonal()**.5), 3)
print(corr)'''
probe('Covariance on transpose', gram, True)
probe('Center rows', gram + '\nXc = X - X.mean(axis=1,keepdims=True)', False)
probe('String instead of flag', gram + '\ndiag_ok = str(diag_ok)', False)
probe('Round correlation up', gram + '\ncorr = np.ceil(np.corrcoef(X.T)[0,1]*1000)/1000\nprint(corr)', False)
probe('Population covariance', gram.replace('np.cov(X.T)', 'np.cov(X.T,bias=True)').replace('C*(n-1)', 'C*n'), False)

key = '02b-vectorize/nearest-shop'
shop = '''    D = abs(orders[:,None]-shops).sum(-1)
    return np.argmin(D,axis=1)
a,t_loop = timed_call("loop", nearest_loop, orders, shops)
b,t_vec = timed_call("vec", nearest_vec, orders, shops)
speedup = t_loop/t_vec if t_vec else None
load = (b[:,None] == np.arange(len(shops))).sum(0)
busiest = load.argmax()
print(load)'''
probe('Broadcast', shop, True)
probe('Last tie', shop.replace('np.argmin(D,axis=1)', 'len(shops)-1-D[:,::-1].argmin(1)'), False)
probe('Row loop', shop.replace('abs(orders[:,None]-shops).sum(-1)',
                               'np.array([abs(row-shops).sum(-1) for row in orders])'), False)

key = '03-normal-equation/gd-preview'
noise = '''M = np.c_[np.ones(len(y)), ok[["distance_km","items","walk","noisy"]]]
def estimate(A):
    return np.linalg.inv(A.T @ A) @ (A.T @ y)
w_base, w_noisy = estimate(M[:,:-1]), estimate(M)
km_base, km_noisy, km_total = np.round([w_base[1],w_noisy[1],w_noisy@[0,1,0,0,1000]], 2)
print(km_base, km_noisy, km_total)'''
probe('Normal equation via inverse', noise, True)
probe('Missing coefficient', noise+'\nw_noisy = w_noisy[:-1]', False)
probe('Truncated effects', noise+'\nkm_base,km_noisy,km_total=np.trunc([w_base[1]*100,w_noisy[1]*100,(w_noisy@[0,1,0,0,1000])*100])/100\nprint(km_base,km_noisy,km_total)', False)

key = '03b-own-model/group-mean'
courier = '''    def fit(self,X,y):
        self.means_=X.assign(minutes=np.asarray(y)).groupby("courier").minutes.mean().to_dict()
        return self
    def predict(self,X):
        return X.courier.map(self.means_).values
cv_courier=-cross_val_score(CourierMean(),Xc,y,cv=5, scoring='neg_mean_absolute_error')
cv_courier_mean=round(cv_courier.mean(),2)
model=CourierMean().fit(Xc,y)
walk_mean=round(model.means_['пеший'],1)
beats_mean=cv_courier_mean < 8.24
print(cv_courier_mean, walk_mean, model.predict(pd.DataFrame(dict(courier=['робот']))))'''
changed_group = before[key]['check'] != current[key]['check']
probe('Dictionary and unseen type', courier, not changed_group)
courier = courier.replace('self.means_=', 'self.overall_=np.average(y)\n        self.means_=').replace('map(self.means_).values','map(self.means_).fillna(self.overall_).values')
probe('Training average', courier, True)
if changed_group:
    probe('Unweighted average of groups', courier.replace('self.overall_)','np.mean(list(self.means_.values())))'), False)
probe('Leakage before split', courier+'''
from sklearn.model_selection import KFold
cv_courier = np.array([abs(y.iloc[te]-model.predict(Xc.iloc[te])).mean() for _,te in KFold(5).split(Xc)])
cv_courier_mean = round(cv_courier.mean(),2)''', False)

key = '03b-own-model/class-cv'
pipeline = '''class MyLinearRegression(RegressorMixin, BaseEstimator, MyLinearRegression):
    pass
cv_mine,cv_sklearn = [-cross_val_score(m,X,y,cv=5, scoring='neg_mean_absolute_error')
                      for m in (MyLinearRegression(),LinearRegression())]
same_cv = np.allclose(cv_mine,cv_sklearn)
pipe = make_pipeline(StandardScaler(),MyLinearRegression()).fit(X,y)
r2_pipe = round(pipe.score(X,y),4)
top_feature = pd.Series(abs(pipe[-1].coef_),index=X.columns).idxmax()'''
probe('Wrapped estimator', pipeline, True)
probe('External scaling', pipeline.replace('StandardScaler(),MyLinearRegression()).fit(X,y)',
      'MyLinearRegression()).fit(StandardScaler().fit_transform(X),y)').replace('pipe.score(X,y)', 'pipe.score(StandardScaler().fit_transform(X),y)'), False)

key = '04-transform/same-quality'
quality = '''model_x, model_p = [LinearRegression().fit(A,y) for A in [X,X@P]]
pred_x, pred_p = model_x.predict(X), model_p.predict(X@P)
r2_x, r2_p = round(model_x.score(X,y),4), round(model_p.score(X@P,y),4)
max_pred_diff = np.linalg.norm(pred_x-pred_p, ord=np.inf)'''
probe('Sup norm', quality, True)
probe('Reversed labels', quality + '\npred_p = pred_p[::-1]', False)

key = '05-project/hidden-quality'
hidden = '''    return np.isclose(base, hidden, atol=tol, rtol=0)
hidden_model = LinearRegression().fit(np.matmul(X_train,P), y_train)
r2_full = hidden_model.score(np.matmul(X_test,P), y_test)
same = quality_equal(r2_full, r2_base)
r2_hidden = round(r2_full,4)
print(r2_full)'''
probe('Absolute tolerance', hidden, True)
probe('Rounded before comparison', hidden.replace('quality_equal(r2_full, r2_base)', 'quality_equal(round(r2_full,4), round(r2_base,4))'), False)
probe('Relative tolerance', hidden.replace('rtol=0', 'rtol=1e-5'), False)

key = '05-project/new-member'
member = '''x = np.array([1.,34.,95.,3.])
Q = np.random.default_rng(43).normal(size=P.shape)
def pred(m,x):
    return np.round(x @ m.coef_ + m.intercept_, 2)
pred_open, pred_hidden, pred_wrong = pred(m_open,x), pred(m_hidden,x@P), pred(m_hidden,x@Q)
print(pred_open,pred_hidden,pred_wrong)'''
probe('Formula from fitted coefficients', member, True)
probe('Incorrect feature order', member.replace('34.,95.', '95.,34.'), False)
probe('Floor negative-control prediction', member + '\npred_wrong = np.floor(m_hidden.predict((x@Q)[None])[0]*100)/100\nprint(pred_wrong)', False)

key = '05-project/attack'
package = '''    def delta(a,b):
        return sorted(name for name in set(a) if name not in b)
    return delta(allowed,actual), delta(actual,allowed)'''
probe('Ordered distinct names', package, True)
probe('Ignore folders', '    actual=[f.split("/")[-1] for f in actual]\n'+package, False)

# Задания переноса проверяются на данных, отдельно от автозачётов.
w = np.array([2., .1, .2, 1.5])
assert np.allclose(np.array([[1,40,80,3],[0,28,60,2]])@w+3, [29.5,20.8])
f = pd.read_csv('family_members.csv').set_index('member_id')
assert f.index.is_unique
train,test = train_test_split(f, test_size=.25, random_state=42)
cols = ['gender','age','income_k','family_size']
x = np.array([[1,30,90,2],[1,30,110,2]])
perm = np.eye(4)[:,[0,2,1,3]]
w = np.array([1.5,.2,.1,2.])
manual = [float(x[0]@w+4),float(x[0]@perm@np.linalg.solve(perm,w)+4),float(x[0]@perm@w+4)]
assert np.allclose(manual, [24.5,24.5,30.5])
emit(manual=manual)
atol = 1e-8
for name,P in [('permutation',perm), ('drop_income',np.diag([1.,1.,0.,1.]))]:
    def fit(P, t):
        m = LinearRegression().fit(train[cols].values@P, train.spend_k)
        return pd.Series(m.predict(t[cols].values@P), index=t.index), m.predict(x@P)
    left,a = fit(np.eye(4),test)
    right,b = fit(P,test.iloc[::-1])
    assert left.index.is_unique and right.index.is_unique and set(left.index)==set(right.index)
    delta = (left-right).abs()
    assert delta.notna().all() and len(delta)==1250
    assert (delta.max()<=atol) == (name=='permutation')
    assert (abs(b[0]-b[1])<=atol) == (name=='drop_income')
    assert max(abs(left.values-right.values))>atol
    emit(matrix=name, n=len(delta), atol=atol, max_diff=float(delta.max()), failed=int((delta>atol).sum()),
         open=a.tolist(), transformed=b.tolist())
A, y = np.array([[1.,2],[2,4],[3,6]]), [2.,4.,6.]
test = np.array([[4.,8],[4.,10]])
a,b = [LinearRegression().fit(A*s,y).predict(test*s) for s in [[1,1],[2,1]]]
assert np.allclose([a,b],[[8,9.6],[8,9]])
from sklearn.neighbors import KNeighborsRegressor
d = pd.read_csv("deliveries.csv")
d = d[d.actual_min.between(1,299)].copy()
d["walk"] = (d.courier=="пеший").astype(int)
X = d[["distance_km","items","walk"]].to_numpy(dtype=float)
nn = [KNeighborsRegressor(15).fit(A, d.actual_min).kneighbors(A, return_distance=False)
      for A in [X, X @ np.random.default_rng(1).normal(size=(3,3))]]
emit(common_neighbors=float(np.mean([len(set(i)&set(j)) for i,j in zip(*nn)])))
u,v = .371253,.333649
emit(raw_loss=round(u-v,4), early_rounding=round(round(u,4)-round(v,4),4))
emit(dependent=[a.tolist(),b.tolist()], errors=errors)
int(bool(errors))
