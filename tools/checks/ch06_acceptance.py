from acceptance_runner import Chapter, ROOT
import pandas as pd


def deliveries_with_new_ids():
    deliveries = pd.read_csv('deliveries.csv')
    deliveries['delivery_id'] = [f'replay-{len(deliveries) - i}' for i in deliveries.index]
    deliveries.to_csv('deliveries.csv', index=False)


def two_orders_per_guest():
    orders = pd.read_csv('guest_orders.csv')
    orders.groupby('guest_id').head(2).to_csv('guest_orders.csv', index=False)


with Chapter('ch06') as c:
    c.probe('09-project','prepare', "X_train.iloc[0, 0] += 100")
    c.probe('09-project','final', "model.fit(X_train, y_train * 0)")
    c.probe('09-project','final', 'test_acc = round((model.predict(X_test)==y_test).mean(),3)', expected=True)
    c.probe('09-project','top','top_ids=top_ids[::-1]')
    avg = ('05-forest', 'avg-proba')
    c.probe(*avg, expected=True)
    starter = c.tasks[avg]['starter']
    previous_avg = starter + '''
manual = np.mean([t.predict_proba(X_test.to_numpy())[:, 1] for t in forest.estimators_], axis=0)
max_diff = np.max(np.abs(manual - forest.predict_proba(X_test)[:, 1]))
'''
    c.probe(*avg, code=previous_avg, expected=True)
    loop_avg = starter + '''
def average_probabilities(trees, features):
    totals = np.zeros(len(features), dtype=np.float32)
    for tree in trees:
        totals += tree.predict_proba(features)[:, 1]
    return totals / len(trees)

compare = forest.predict_proba
manual = average_probabilities(forest.estimators_, X_test.to_numpy())
reference = compare(X_test)[:, 1]
assert np.allclose(reference, manual)
max_diff = max(abs(reference - manual))
'''
    c.probe(*avg, code=loop_avg, expected=True)
    c.probe(*avg, '''
manual = np.mean([t.predict(X_test.to_numpy()) for t in forest.estimators_], axis=0)
max_diff = float(np.max(np.abs(manual - forest.predict_proba(X_test)[:, 1])))
''')
    c.probe(*avg, code=starter + '''
compare = forest.predict_proba
manual = compare(X_test)[:, 1]
max_diff = np.max(np.abs(manual - compare(X_test)[:, 1]))
''')
    c.probe(*avg, 'max_diff = 0.0')
    for diff in ('manual - official', 'official - manual'):
        c.probe(*avg, code=previous_avg + f'''
official = forest.predict_proba(X_test)[:, 1]
max_diff = np.max({diff})
''')

    residuals = ('07-regression', 'residuals')
    c.probe(*residuals, 'res = res.sort_index(ascending=False)', expected=True)
    c.probe(*residuals, 'res = res.join(ok["delivery_id"]).set_index("delivery_id")',
            prepare=deliveries_with_new_ids, expected=True)
    c.probe(*residuals, 'res = res.join(ok["delivery_id"]).iloc[::-1].reset_index(drop=True)',
            prepare=deliveries_with_new_ids, expected=True)
    c.probe(*residuals, 'res["pred"] = res["pred"].iloc[::-1].to_numpy()')
    c.probe(*residuals, '''
res = res.join(ok["delivery_id"])
res["delivery_id"] = res["delivery_id"].iloc[::-1].to_numpy()
''', prepare=deliveries_with_new_ids)

    group_split = ('08b-groups-speed', 'group-split')
    c.probe(*group_split, prepare=two_orders_per_guest, expected=True)
    c.probe(*group_split, '''
test_guests = set(groups.iloc[test_idx])
n_test_rows = groups.isin(test_guests).sum()
n_test_guests = len(test_guests)
common = sum(guest in test_guests for guest in groups.iloc[train_idx].unique())
''', prepare=two_orders_per_guest, expected=True)
    c.probe(*group_split, '''
train_rows, test_rows = train_test_split(o, test_size=0.25, random_state=4)
n_test_rows = len(test_rows)
n_test_guests = test_rows["guest_id"].nunique()
common = len(set(train_rows["guest_id"]) & set(test_rows["guest_id"]))
''', prepare=two_orders_per_guest)

    c.probe('02-split','depth-curve',expected=True)
    source=c.tasks['02-split','depth-curve']['solution']
    # Test labels may change after final ID allocation; tuning must not consult them.
    c.probe('02-split','depth-curve',code=source.replace('train_scores, validation_scores = [], []', 'y_test = ~y_test\ntrain_scores, validation_scores = [], []'),expected=True)
    p=pd.Series([0,.25,.5,.75,1])
    bins=pd.cut(p,[0,.25,.5,.75,1],include_lowest=True)
    assert bins.notna().sum()==5
    dates=pd.read_csv(ROOT/'site/data/guests_churn_dates.csv')
    assert dates.guest_id.is_unique and (dates.target_end_exclusive=='2026-11-30').all()
    fresh=pd.read_csv(ROOT/'site/data/guests_current.csv')
    assert not {'churned','card_blocked'} & set(fresh)
    print('OK calibration edges, dates, fresh schema')
