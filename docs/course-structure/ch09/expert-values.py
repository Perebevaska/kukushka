"""Independent numerical checks on the chapter 9 data and transfer examples."""
import hashlib
import json
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import KFold, train_test_split
from sklearn.neighbors import KNeighborsRegressor
from sklearn.tree import DecisionTreeRegressor

DATA = Path('site/data') if Path('site/data').is_dir() else Path.cwd()
report = {}


def schema(filename, key):
    p = DATA / filename
    df = pd.read_csv(p)
    report[filename] = {'sha256': hashlib.sha256(p.read_bytes()).hexdigest(),
                        'rows': len(df), 'unique_keys': int(df[key].nunique()),
                        'full_duplicates': int(df.duplicated().sum()),
                        'missing': {c: int(df[c].isna().sum()) for c in df if df[c].hasnans}}
    assert df[key].is_unique and df[key].notna().all()
    return df


def ols(A, y):
    design = np.column_stack((np.ones(len(A)), A))
    return np.linalg.lstsq(design, y, rcond=None)[0]


def predict(A, w):
    return w[0] + A @ w[1:]


def r2(y, prediction):
    return float(1 - np.square(y - prediction).sum() / np.square(y - y.mean()).sum())


d = schema('deliveries.csv', 'delivery_id')
g = schema('guests_churn.csv', 'guest_id')
f = schema('family_members.csv', 'member_id')
report['deliveries.csv'].update(period=[d.created.min(), d.created.max()],
                                excluded_outside_range=int((~d.actual_min.between(1, 299) & d.actual_min.notna()).sum()))

cols = ['visits_90d', 'days_since_last', 'tenure_months']
G = g[cols].to_numpy(dtype=float)
Z = (G - G.mean(axis=0)) / G.std(axis=0)


def nearest(A):
    squared = np.square(A[1:] - A[0]).sum(axis=1)
    positions = np.argsort(squared, kind='stable')[:5]
    scale_equivalent = np.isclose(squared, squared[positions[-1]], rtol=0, atol=1e-12)
    return (positions + 1).tolist(), (np.flatnonzero(scale_equivalent) + 1).tolist()


raw, raw_ties = nearest(G)
scaled, scaled_ties = nearest(Z)
report['neighbors'] = {'std': dict(zip(cols, G.std(axis=0).tolist())), 'raw': raw, 'scaled': scaled,
                       'raw_boundary': raw_ties, 'scaled_boundary': scaled_ties,
                       'common': len(set(raw) & set(scaled)),
                       'overlap_if_swap_raw_boundary': len(set(raw[:-1] + raw_ties[-1:]) & set(scaled))}

D = d[['distance_km', 'items']].to_numpy(dtype=float)
centered = D - D.mean(axis=0)
V = np.einsum('ni,nj->ij', centered, centered)
C = V / (len(D) - 1)
C_population = V / len(D)
report['gram'] = {'shape_X': list(D.shape), 'shape_XXT': [len(D), len(D)],
                  'gram': np.einsum('ni,nj->ij', D, D).tolist(), 'sample_covariance': C.tolist(),
                  'population_covariance': C_population.tolist(), 'corr': float(np.corrcoef(D.T)[0, 1])}
assert np.allclose(C, np.cov(D, rowvar=False))
assert not np.allclose(C, C_population)

km = d.distance_km.to_numpy()
bonus = np.select([km <= 2, km <= 5], [0, 40], default=90)
fees = np.where(d.amount > 1500, 0, np.minimum(d['items'], 4) * 15)
orders = np.random.default_rng(2).uniform(0, 20, size=(30_000, 2))
shops = np.array([[3, 4], [15, 5], [10, 12], [4, 16], [17, 17], [9, 2]])
manhattan = np.abs(orders[:, None, :] - shops).sum(axis=2)
euclidean_sq = np.square(orders[:, None, :] - shops).sum(axis=2)
load = np.bincount(manhattan.argmin(axis=1))
report['vectorization'] = {'total_bonus': int(bonus.sum()), 'mid': int((bonus == 40).sum()),
                           'far': int((bonus == 90).sum()), 'fees': int(fees.sum()),
                           'load': load.tolist(), 'busiest': int(load.argmax()),
                           'different_euclidean_shop': int((manhattan.argmin(axis=1) != euclidean_sq.argmin(axis=1)).sum()),
                           'tie_shop': int(np.abs(np.array([3, 4]) - np.array([[2, 4], [4, 4]])).sum(axis=1).argmin())}

valid = d.loc[d.actual_min.between(1, 299)].copy()
valid['walk'] = valid.courier.eq('пеший').astype(int)
A = valid[['distance_km', 'items', 'walk']].to_numpy(dtype=float)
Y = valid.actual_min.to_numpy(dtype=float)
wb = ols(A, Y)
noise = np.random.default_rng(0).normal(0, 50, len(valid))
A1 = np.column_stack((A, 1000 * A[:, 0] + noise))
wn = ols(A1, Y)
full = np.column_stack((np.ones(len(A)), A[:, 0], pd.get_dummies(valid.courier).to_numpy()))
wa = np.linalg.pinv(full) @ Y
w_shifted = wa + [10, 0, -10, -10, -10]
resid = Y - predict(A, wb)
report['ols'] = {'weights': wb.tolist(), 'train_r2': r2(Y, predict(A, wb)), 'train_mae': float(np.abs(resid).mean()),
                 'ranks_with_and_without_redundant_flag': [int(np.linalg.matrix_rank(full)), int(np.linalg.matrix_rank(full[:, :-1]))],
                 'sse_all_courier_flags': float(np.square(Y - full @ wa).sum()),
                 'shift_predictions_max_diff': float(np.abs(full @ wa - full @ w_shifted).max()),
                 'residual_dot_products': (np.column_stack((np.ones(len(A)), A)).T @ resid).tolist(),
                 'noisy_weights': wn.tolist(), 'km_effects': [round(float(z), 2) for z in [wb[1], wn[1], wn[1] + 1000 * wn[4]]],
                 'noisy_predict_max_diff_from_base': float(np.abs(predict(A1, wn) - predict(A, wb)).max())}
rank_examples = [np.array([[2., 1.], [4., 2.]]), np.array([[1., 1.], [2., 2.]])]
report['singular_solver'] = []
for matrix in rank_examples:
    seen = {}
    for name, solve in [('inverse', lambda matrix: np.linalg.inv(matrix)),
                        ('solve', lambda matrix: np.linalg.solve(matrix, [590, 1180]))]:
        try:
            with np.errstate(all='ignore'):
                result = solve(matrix)
            seen[name] = 'finite' if np.isfinite(result).all() else 'nonfinite'
        except np.linalg.LinAlgError as e:
            seen[name] = type(e).__name__
    report['singular_solver'].append(seen)

folds = []
for train, test in KFold(5).split(valid):
    training = valid.iloc[train]
    held_out = valid.iloc[test]
    assert set(held_out.courier) <= set(training.courier)
    by_courier = training.groupby('courier').actual_min.mean()
    folds.append([float(np.abs(held_out.actual_min - training.actual_min.mean()).mean()),
                  float(np.abs(held_out.actual_min - held_out.courier.map(by_courier)).mean()),
                  float(np.abs(Y[test] - predict(A[test], ols(A[train], Y[train]))).mean())])
report['cv'] = {'names': ['mean', 'group_mean', 'linear'], 'fold_mae': folds,
                'average_mae': np.mean(folds, axis=0).tolist(),
                'walk_mean': float(valid.loc[valid.walk.eq(1), 'actual_min'].mean())}

P = np.random.default_rng(1).normal(size=(3, 3))
B = A @ P
knn = [KNeighborsRegressor(n_neighbors=15).fit(X, Y) for X in (A, B)]
ids = [np.asarray(model.kneighbors(X, return_distance=False)) for model, X in zip(knn, (A, B))]
report['transforms'] = {'same_rows_rank_of_design': int(np.linalg.matrix_rank(np.column_stack((np.ones(len(A)), A)))),
                        'knn_scores': [float(model.score(X, Y)) for model, X in zip(knn, (A, B))],
                        'knn_overlap': float(np.mean([len(set(left) & set(right)) for left, right in zip(*ids)])),
                        'tree_scores': {depth: [float(DecisionTreeRegressor(max_depth=depth, random_state=0).fit(X, Y).score(X, Y))
                                                for X in (A, B)] for depth in (1, 2, 4, 8)}}
row = np.array([[0., 2.]])
training = np.array([[0., 0.], [1., 1.], [2., 2.]])
regularized_key = np.diag([1., 2.])
old = ols(training, np.arange(3.))
newfit = ols(training @ regularized_key, np.arange(3.))
moved = np.r_[old[0], np.linalg.solve(regularized_key, old[1:])]
report['new_rank_deficient_case'] = {'original': predict(row, old)[0],
                                    'explicit_transfer': predict(row @ regularized_key, moved)[0],
                                    'independent_fit': predict(row @ regularized_key, newfit)[0]}
assert np.allclose(list(report['new_rank_deficient_case'].values()), [1., 1., 1.6])

features = ['gender', 'age', 'income_k', 'family_size']
F = f[features].to_numpy(dtype=float)
spend = f.spend_k.to_numpy(dtype=float)
report['family_members.csv'].update(repeated_profiles=int(f.duplicated(features).sum()),
                                    ranges={c: [float(f[c].min()), float(f[c].max())] for c in features + ['spend_k']},
                                    mean_spend=float(spend.mean()))
train, test = train_test_split(np.arange(len(f)), test_size=.25, random_state=42)
P = np.random.default_rng(42).normal(size=(4, 4))
key_wrong = np.random.default_rng(43).normal(size=(4, 4))
bad = np.column_stack([P[:, :3], P[:, 0] + P[:, 1]])
w = ols(F[train], spend[train])
wh = ols(F[train] @ P, spend[train])
open_p, hidden_p = predict(F[test], w), predict(F[test] @ P, wh)
comparison = pd.DataFrame({'member_id': f.member_id.iloc[test].to_numpy(), 'original': open_p, 'new_basis': hidden_p})
joined = comparison[['member_id', 'original']].merge(comparison[['member_id', 'new_basis']].iloc[::-1], on='member_id', validate='one_to_one')
assert len(joined) == len(test)
new = np.array([[1., 34., 95., 3.]])
open_r2 = r2(spend[test], open_p)
hidden_r2 = r2(spend[test], hidden_p)
bad_r2 = r2(spend[test], predict(F[test] @ bad, ols(F[train] @ bad, spend[train])))
report['project'] = {'train_size': len(train), 'test_size': len(test), 'shared_member_ids': int(np.intersect1d(train, test).size),
                     'rank_with_intercept': int(np.linalg.matrix_rank(np.column_stack((np.ones(len(train)), F[train])))),
                     'rank_key': int(np.linalg.matrix_rank(P)), 'cond_key': float(np.linalg.cond(P)),
                     'rank_bad_key': int(np.linalg.matrix_rank(bad)), 'r2_open': open_r2, 'r2_hidden': hidden_r2,
                     'r2_bad': bad_r2, 'loss_from_raw_r2': round(open_r2 - bad_r2, 4),
                     'loss_from_rounded_r2': round(round(open_r2, 4) - round(bad_r2, 4), 4),
                     'max_abs_by_identifier': float((joined.original - joined.new_basis).abs().max()),
                     'max_abs_if_hidden_rows_reversed_without_identifiers': float(np.abs(open_p - hidden_p[::-1]).max()),
                     'weights_original': w.tolist(), 'weights_hidden': wh.tolist(),
                     'new': [predict(new, w)[0], predict(new @ P, wh)[0], predict(new @ key_wrong, wh)[0]],
                     'sklearn_r2': [float(LinearRegression().fit(Z[train], spend[train]).score(Z[test], spend[test])) for Z in (F, F @ P)],
                     'trees': {dep: [float(DecisionTreeRegressor(max_depth=dep, random_state=0).fit(Z[train], spend[train]).score(Z[test], spend[test]))
                                     for Z in (F, F @ P)] for dep in (3, 5, 8)}}

names = ['train_features.csv', 'train_target.csv', 'test_features.csv']
output_cols = ['mix_1', 'mix_2', 'mix_3', 'mix_4']
allowed_schema = dict(zip(names, [output_cols, ['spend_k'], output_cols]))
transformed = F @ P
package = {names[0]: pd.DataFrame(transformed[train], columns=output_cols),
           names[1]: pd.DataFrame({'spend_k': spend[train]}),
           names[2]: pd.DataFrame(transformed[test], columns=output_cols)}
modified = package | {names[2]: package[names[2]].assign(member_id=f.member_id.iloc[test].to_numpy())}
report['package'] = {}
for label, tables in [('agreed_demo', package), ('same_name_extra_field', modified)]:
    transferred = {name: pd.read_csv(StringIO(df.to_csv(index=False))) for name, df in tables.items()}
    manifest_ok = set(transferred) == set(names)
    differences = {name: list(df.columns) for name, df in transferred.items() if list(df.columns) != allowed_schema[name]}
    data_ok = not differences and all(df.notna().all().all() for df in transferred.values())
    report['package'][label] = {'manifest_ok': manifest_ok, 'extra_schema': differences, 'demo_content_ok': data_ok}
assert report['package']['agreed_demo']['demo_content_ok'] and not report['package']['same_name_extra_field']['demo_content_ok']

report['counterexamples'] = {
    'equal_r2_different_predictions': [r2(np.array([1., 3.]), pred) for pred in (np.array([0., 3.]), np.array([1., 4.]))],
    'rounding_can_hide_bad_loss': [round(.371253 - .333649, 4), round(round(.371253, 4) - round(.333649, 4), 4)],
}
# A singular transformation can keep one direction and remove another independent one.
independent = np.array([[0., 0.], [0., 1.], [1., 0.], [1., 1.]])
short = independent[:, :1]
report['counterexamples']['rank_deficient_target_unchanged_or_lost'] = [r2(independent[:, i], predict(short, ols(short, independent[:, i]))) for i in range(2)]
print(json.dumps(report, indent=2, ensure_ascii=False))
