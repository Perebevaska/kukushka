"""Reproduce the chapter 7 economic scenarios and check student alternatives on copied files."""
import contextlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np
import pandas as pd
import sklearn

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / 'site/assets'))
import harness

tasks = {r['id']: r for r in json.loads(Path(sys.argv[1]).read_text())
         if r['kind'] == 'task' and r['lesson'] in
         {'ch07/03-threshold', 'ch07/03b-money-threshold', 'ch07/09-project'}}
output = Path(sys.argv[2]).resolve()
report = {'python': sys.version.split()[0], 'platform': sys.platform, 'numpy': np.__version__,
          'sklearn': sklearn.__version__, 'pandas': pd.__version__, 'checks': []}


def cases(task):
    r = tasks[task]
    s = r['solution']
    yield 'author', True, s
    if task == 'recall80':
        yield 'sort-rows', True, s + '\ncurve = curve.sort_values("threshold", ascending=False)'
        yield 'shift-recall', False, s + '\ncurve["recall"] = recall[1:]'
    if task == 'warm-profit':
        yield 'identity', True, r['starter'] + '''
loss = bonuses*COST + (churned-tp)*GAIN
profit = churned*GAIN - loss'''
        yield 'pay-only-FP', False, s.replace('bonuses * COST', '(bonuses - tp) * COST')
        yield 'fraction', False, s + '\nprofit += 0.5'
    if task == 'profit':
        yield 'per-guest', True, r['starter'] + '''
profits = [int((900*y_valid[p >= t]-300).sum()) for t in thresholds]
best_t, best_profit = max(zip(thresholds,profits), key=lambda x:x[1])'''
        yield 'strict-cut', False, s.replace('bonus = p >= t', 'bonus = p > t')
        yield 'pay-only-TP', False, s.replace('int(bonus.sum()) * 300', 'tp * 300')
        yield 'fraction', False, s + '\nprofits[0] += 0.5'
    if task == 'budget':
        yield 'partition', True, s.replace('np.sort(p)[::-1][99]', 'np.partition(p, -100)[-100]')
        yield 'drop-tie', False, s.replace('bonus = p >= t_raw', 'bonus = p > t_raw')
        yield 'fraction', False, s + '\nn_bonus += 0.5'
    if task == 'honest-t':
        yield 'max-with-key', True, s.replace('float(grid[int(np.argmax(vals))])',
                                             'max(grid, key=lambda x:profit(y_val,p_val,x))')
        test_predictions = 'p_test = model.predict_proba(X_test)[:, 1]\n'
        validation_predictions = 'p_val = model.predict_proba(X_val)[:, 1]\n'
        peek = s.replace(test_predictions, '').replace(
            validation_predictions, validation_predictions + test_predictions)
        yield 'optimize-test', False, peek.replace('profit(y_val, p_val, t)', 'profit(y_test, p_test, t)')
        yield 'fraction', False, s + '\nprofit_test += 0.5'
    if task == 'final':
        yield 'sort-by-index', True, s + '''
model_ids = pd.Series(scores, index=labels_by_id.index).sort_index().sort_values(
    ascending=False, kind="stable").head(int(rule.sum())).index.tolist()'''
        yield 'round-share', False, s + '\nmodel_ids = model_ids[:int(len(y_test)*rule_share_test)]'


def example(task):
    r = tasks[task]
    ns = {}
    with contextlib.redirect_stdout(None):
        exec(r['setup'] or '', ns)
        exec(r['solution'], ns)
    return ns


def summarize(yy, p, grid, gain, cost):
    rows = []
    for t in grid:
        mask = p >= t
        n = int(mask.sum())
        tp = int(yy[mask].sum())
        rows.append([float(t), n, tp, gain*tp-cost*n])
    return rows


def calculate():
    a, b, v = map(example, ('profit', 'budget', 'honest-t'))
    g = a['g']
    leads = pd.read_csv('catering_leads.csv')
    dates = pd.read_csv('catering_labels.csv')
    for key, frame in [('guest_id', g), ('lead_id', leads), ('label', dates)]:
        report[key] = dict(rows=len(frame), unique=frame.iloc[:, 0].nunique(),
                           missing={k: int(n) for k,n in frame.isna().sum().items() if n})
    joined = leads.merge(dates, on=['lead_id', 'created'], validate='one_to_one')
    assert len(joined) == len(leads) == len(dates)
    assert (pd.to_datetime(joined.label_available_at) == pd.to_datetime(joined.created)+pd.Timedelta(days=30)).all()
    assert (pd.to_datetime(joined.label_available_at) <= pd.to_datetime(joined.evaluation_date)).all()
    report['lead_id']['created'] = [leads.created.min(), leads.created.max()]
    report['lead_id']['last_available'] = dates.label_available_at.max()
    assert g.loc[g.avg_check.isna(), 'visits_90d'].eq(0).all()
    assert a['X_test'].index.isin(b['X_test'].index).all()
    assert v['X_test'].index.equals(b['X_test'].index)
    report['overlap'] = [len(a['X_test']), len(v['X_test'])]
    report['grid_columns'] = ['t', 'bonuses', 'TP', 'profit_rub']
    for price in (300, 150):
        report[f'profit_{price}'] = summarize(a['y_valid'],a['p'],a['thresholds'],900,price)
    m = example('recall80')
    report['recall80'] = [m['best_t'],m['best_prec'],int(m['y_valid'].sum())]
    p = b['p']
    report['theory'] = summarize(b['y_test'],p,[0.2,0.25,0.3,0.5,0.55,0.56,0.57,0.7],1000,200)
    report['budget'] = dict(t=b['t100'], n=b['n_bonus'], tie=int((p==b['t100']).sum()),
                            prec=b['prec'], rec=b['rec'])
    rank = g.loc[b['X_test'].index, ['guest_id', 'churned']].assign(p=p).sort_values(
        ['p', 'guest_id'], ascending=[False, True])
    report['budget']['boundary'] = rank.iloc[98:102].to_dict('records')
    report['honest-t'] = dict(t=v['t_val'], valid=max(v['vals']), test=v['profit_test'], half=v['profit_05'],
                              valid_n=len(v['y_val']), test_n=len(v['y_test']))
    f = example('final')
    report['final'] = dict(test=len(f['y_test']),contracts=int(f['y_test'].sum()),
                           top30=int(f['labels_by_id'].loc[f['rank'].head(225).lead_id].sum()))
    for key in ('model_ids','rule_ids'):
        ids = f[key]
        report['final'][key] = dict(unique=len(set(ids)), tp=int(f['labels_by_id'].loc[ids].sum()), last=ids[-1])
    early = example('speed')
    early_scores = early['now'].predict_proba(early['X_test'])[:, 1]
    early_ids = set(f['rank'].assign(score=pd.Series(early_scores, index=early['X_test'].index))
                    .sort_values(['score', 'lead_id'], ascending=[False, True]).head(225).lead_id)
    late_ids = set(f['rank'].head(225).lead_id)
    report['final']['before_vs_after_response'] = dict(
        early_tp=int(f['labels_by_id'].loc[list(early_ids)].sum()), overlap=len(early_ids & late_ids),
        early_only_tp=int(f['labels_by_id'].loc[list(early_ids - late_ids)].sum()),
        late_only_tp=int(f['labels_by_id'].loc[list(late_ids - early_ids)].sum()))


with tempfile.TemporaryDirectory() as work:
    for name in ['guests_churn.csv','catering_leads.csv','catering_labels.csv']:
        shutil.copyfile(root/'site/data'/name, Path(work)/name)
    with contextlib.chdir(work):
        calculate()
        for task in ('recall80','warm-profit','profit','budget','honest-t','final'):
            r = tasks[task]
            for label, expected, code in cases(task):
                assert label == 'author' or code != r['solution'], (task, label)
                result = harness.run(code, r['check'], r['setup'])
                assert result['ok'], result['error']
                verdict = result['check']
                report['checks'].append(dict(task=task, case=label, expected=expected, **verdict))
output.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=int)+'\n')
failures = [x for x in report['checks'] if x['expected'] != x['passed']]
print(len(report['checks']), 'checks, mismatches:', len(failures))
raise SystemExit(bool(failures))
