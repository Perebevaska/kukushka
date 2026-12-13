import json
from pathlib import Path

root = Path.cwd()
case_root = Path('/tmp/ds15')
review_root = root / 'docs/course-structure/ch15'
tasks = {task['id']: task for task in json.loads((case_root / 'final.json').read_text())
         if task['lesson'] == 'ch15/06-final-project' and task['kind'] == 'task'}
old = {record['id'].split('/')[-1]: record['code'] for line in (review_root / 'previous.jsonl').read_text().splitlines()
       if (record := json.loads(line))['id'].startswith('06-final-project/')}
cases = []

def add(task, name, expected=True, replace=(), extra='', code=None, setup_extra=''):
    source = tasks[task]['solution'] if code is None else code
    for before, after in replace:
        assert before in source, (task, name, before)
        source = source.replace(before, after, 1)
    cases.append(dict(task=task, name=name, expected=expected, code=source + '\n' + extra, setup_extra=setup_extra))

for task in tasks:
    add(task, 'author')
    if task not in ('models', 'profit'):
        add(task, 'unchanged November program', code=old[task])

add('models', 'November model calculation, before June', code=old['models'].split('historical_budget={}')[0])
old_open = '''test = open_june(historical_budget, call_limit)
R = (test["revenue_90"] / 3).clip(lower=0)'''
old_provision = tasks['profit']['solution'].split(old_open)[0].replace('call_limit = 150', 'call_limit = 3')
old_profit = old['profit'].replace('import pandas as pd\ncall_limit=3\nframe=test.reset_index(drop=True)',
    'test = open_june(historical_budget, call_limit)\nframe = test.reset_index(drop=True)').replace(
    'calls=pick(.5)',
    'calls=pick(.5)\ntest["churn"] = june_outcomes(calls)\nframe["churn"] = test["churn"]\ntest_auc = roc_auc_score(test["churn"], test["p"])')
add('profit', 'November money program, June now opened after selection', code=old_provision + old_profit)

add('target', 'bound frame and reversed rows', extra='''def bind(frame):
    def target(cutoff, months=3):
        c = pd.Timestamp(cutoff)
        a = frame[(frame.start_date <= c) & (frame.end_date.isna() | (frame.end_date > c))].set_index('client_id')
        end = c + pd.offsets.MonthEnd(months)
        if end > pd.Timestamp('2026-09-30'):
            return a.end_date.map(lambda _: None).iloc[::-1]
        return a.end_date.le(end).astype(int).iloc[::-1]
    return target
build_target = bind(base)''')
add('target', 'empty unknown', False, replace=(("index=active['client_id'].values", 'index=[]'),))
add('target', 'duplicated working IDs', False, replace=(("index=active['client_id'].values", "index=active['client_id'].values[::-1].repeat(2)"),))
module_target = '''def build_target(tables, cutoff, months=3):
    date = pd.Timestamp(cutoff)
    a = tables['clients'].query('is_test == 0').merge(tables['contracts'], on='client_id')
    a = a[(a.start_date <= date) & (a.end_date.isna() | (a.end_date > date))].set_index('client_id')
    end = date + pd.offsets.MonthEnd(months)
    if end > tables['orders'].order_date.max():
        raise ValueError('Горизонт не наблюдался')
    return a.end_date.le(end).astype(int)
'''
add('target', 'module, explicit unobserved horizon error', extra=module_target)
add('target', 'module, missed last day', False, extra=module_target.replace('.le(end)', '.lt(end)'))

add('features', 'saved June sorted by key', extra='feat = feat.sort_index(ascending=False)')
add('features', 'saved June ID labels only', False, extra='feat.index = feat.index[::-1]')

three = ('call_limit = 150', 'call_limit = 3')
add('profit', 'caller chooses limit zero', replace=((three[0], 'call_limit = 0'),))
add('profit', 'caller chooses three and reindexes offices', replace=(three, (old_open,
    old_open.replace('\nR', '\ntest = test.set_index("client_id", drop=False).rename_axis("office").iloc[::-1]\nR'))))
add('profit', 'full June exposure bypasses freeze', False, replace=((old_open,
    old_open.replace('open_june(historical_budget, call_limit)', '_june_snapshot()')), ('june_outcomes(calls)', 'test["client_id"].map(build_target("2026-06-30"))')))
add('profit', 'changes deployed list after outcomes', False, extra='calls = calls[:-1]')
add('profit', 'one ruble too many', False, extra='profit_model += 1')
add('profit', 'one ruble sensitivity error', False, extra='sensitivity.loc[.7, "fixed_profit"] += 1')
add('profit', 'one ruble early budget error', False, extra='historical_budget[cutoff] = round(float(historical_budget[cutoff])) + 1')
negative_revenue = '''_original_snapshot = _june_snapshot
def _june_snapshot():
    june = _original_snapshot()
    june.loc[0, 'revenue_90'] = -30_000
    return june
'''
add('profit', 'negative revenue leaves only call cost', setup_extra=negative_revenue)
add('profit', 'negative revenue treated as discount received', False, setup_extra=negative_revenue,
    replace=(('(test["revenue_90"] / 3).clip(lower=0)', 'test["revenue_90"] / 3'),))
tie = '''_original_snapshot = _june_snapshot
def _june_snapshot():
    june = _original_snapshot()
    tied = june.nlargest(2, 'revenue_90').index
    june.loc[tied, ['p', 'revenue_90']] = [1., 2_000_000.]
    return june
'''
add('profit', 'tie at one spot uses ascending client_id', setup_extra=tie, replace=((three[0], 'call_limit = 1'),))
add('profit', 'tie at one spot reverses client_id', False, setup_extra=tie,
    replace=((three[0], 'call_limit = 1'), ('ascending=[False, True]).index[:call_limit]', 'ascending=[False, False]).index[:call_limit]')))

fit = ('make_pipeline(_pre(), LogisticRegression(max_iter=2000))', 'make_pipeline(_pre(), RandomForestClassifier(n_estimators=12, max_depth=5, random_state=18))')
forest = ('import hashlib', 'from sklearn.ensemble import RandomForestClassifier\nimport hashlib')
shuffled = ('pd.concat([train, test], ignore_index=True)', 'pd.concat([train, test], ignore_index=True).sample(frac=1, random_state=11)\nfit_rows = full[["client_id", "cutoff"]]')
add('package', 'seeded random forest with shuffled fit order', replace=(forest, fit, shuffled, three))
add('package', 'random forest without June', False, replace=(forest, fit, ('full[CAT + NUM], full["churn"]', 'train[CAT + NUM], train["churn"]')))
add('package', 'omitted June, claimed full', False, replace=(('full[CAT + NUM], full["churn"]', 'train[CAT + NUM], train["churn"]'),))
add('package', 'wrong classifier name in passport', False, extra='''passport["estimator_class"] = "RandomForestClassifier"
with open("passport.json", "w", encoding="utf-8") as fh:
    json.dump(passport, fh)''')
add('package', 'sum the rounded rows', False, extra='''passport["expected_profit"] = int(out.exp_profit.sum())
with open("passport.json", "w", encoding="utf-8") as fh:
    json.dump(passport, fh)''')
add('package', 'different control IDs at zero capacity', replace=((three[0], 'call_limit = 0'), ('head(20)', 'tail(20).iloc[::-1]')))
add('package', 'same golden IDs with another office probability', False, extra='golden["expected"] = golden["expected"].iloc[::-1].to_numpy()\ngolden.to_csv("golden.csv", index=False)')
(case_root / 'practice-cases.json').write_text(json.dumps(cases, ensure_ascii=False))
