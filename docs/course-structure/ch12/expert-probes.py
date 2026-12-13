"""Arguments: chapter export, destination .jsonl, optional --frozen for original programs."""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'site/assets'))
from harness import run


def replace(text, old, new):
    assert old in text, old
    return text.replace(old, new)


def cases(task):
    if '--frozen' in sys.argv:
        for line in (HERE / 'expert-before.jsonl').read_text().splitlines():
            saved = json.loads(line)
            if saved['id'] == task['lesson'] + '/' + task['id']:
                yield saved['case'], saved['expected'], saved['code']
        return
    s = task['solution']
    key = task['id']
    yield 'author', True, s
    def change(a,b):
        return replace(s,a,b)
    if key == 'baseline':
        yield 'time slice', True, change('(valid & (y.index < "2026-07-31 20:00") & y.notna())', '(valid & (y.index <= "2026-07-31 19:00"))')
        yield 'all July, including four unknown hours', False, change('[valid_score]', '[valid]').replace('loc[valid_score,', 'loc[valid,')
        yield 'through 22, same rounded RMSE', False, change('2026-07-31 20:00', '2026-07-31 23:00')
    elif key == 'select':
        yield 'reordered mask pairs', True, s+'\nfit_mask = pd.Series(fit_mask,index=y.index).iloc[::-1]\nvalid_score = pd.Series(valid_score,index=y.index).iloc[::-1]'
        yield 'wrong time keys', False, s+'\nfit_mask = pd.Series(np.asarray(fit_mask),index=y.index[::-1])'
        yield 'integer indexing', False, s+'\nvalid_score = valid_score.astype(int)'
        yield 'all July', False, change('valid & (y.index < "2026-07-31 20:00")', 'valid')
    elif key == 'split':
        yield 'reordered mask pairs', True, s+'\ntest=pd.Series(test,index=y.index).iloc[::-1]'
        yield 'wrong time keys', False, s+'\ntest=pd.Series(test,index=y.index[::-1])'
    elif key == 'grid':
        yield 'other order', True, change('[2, 3, None]', '[None, 3, 2]')
        yield 'no gap', False, change('gap=28', 'gap=0')
    elif key == 'final':
        yield 'reordered forecasts', True, s+'\npred_test=pd.Series(pred_test,index=X[test].index).iloc[::-1]'
        yield 'wrong time keys', False, s+'\npred_test=pd.Series(pred_test,index=X[test].index[::-1])'
        yield 'unknown labels included', False, change(' & (y.index < "2026-07-31 20:00")', '')
    elif key == 'staffing':
        yield 'reordered needs', True, s+'\nneeded=pd.Series(needed,index=y_test.index).iloc[::-1]'
        yield 'wrong time keys', False, s+'\nneeded=pd.Series(needed,index=y_test.index[::-1])'
        yield 'all hours in coverage', False, change('y_test.values[open_hours]<=p[open_hours]', 'y_test.values<=p')
    elif key == 'quantile':
        yield 'work coverage by sum', True, change('(y_test.values[open_hours]<=p[open_hours]).mean()', '(y_test.values[open_hours]<=p[open_hours]).sum()/open_hours.sum()')
        yield 'all hours in coverage', False, s+'\ncoverage_work=coverage'
        yield 'unknown labels included', False, change(' & (y.index < "2026-07-31 20:00")', '')
    elif key == 'daily':
        yield 'full week mask', True, change('weekly_mean[week_days == 7]', 'weekly_mean.where(week_days.eq(7)).dropna()')
        yield 'all weeks', False, change('weekly_mean[week_days == 7]', 'weekly_mean')
    elif key == 'zeros':
        yield 'daytime slice', True, change('s[(s.index.hour >= 8) & (s.index.hour <= 20)]', 's.between_time("08:00","20:00")')
        yield 'exclude noon', False, change('>= 8', '>= 13')
    elif key == 'toy-trend':
        yield 'backward mean shifted to center', True, change('toy.rolling(7, center=True).mean()', 'toy.rolling(7).mean().shift(-3)')
        yield 'off-center', False, change('center=True','center=False')
        yield 'zero input', False, change('trend7 =', 'toy=toy*0\ntrend7 =')
    elif key == 'acf-plot':
        yield 'reverse bar order', True, change('ax.bar(lags, acf_vals)', 'ax.bar(lags[::-1], acf_vals[::-1])')
        yield 'change lag 24', False, change('ax.bar(lags, acf_vals)', 'ax.bar(lags, acf_vals[:23]+[0]+acf_vals[24:])')
    elif key == 'adf':
        yield 'reverse names', True, s+'\nstationary.reverse()'
        yield 'all names', False, s+'\nstationary=list(res)'
    elif key == 'promo-feature':
        yield 'calendar matching', True, change('index.normalize()', 'index.floor("D")')
        yield 'ignore future promo', False, change(', "2026-08-21"', '')
    elif key == 'make-features':
        yield 'calendar reindex', True, change('s.asfreq("h")', 's.reindex(pd.date_range(s.index.min(),s.index.max(),freq="h"))')
        yield 'row shift across gap', False, change('s.asfreq("h")', 's')
    elif key == 'leak-test':
        yield 'linear perturbation', True, change('**2','')
        yield 'one direction', False, change('(1,-1)', '(1,)')
    elif key == 'noshuffle':
        yield 'first time after sorting', True, change('X_te.index.min()', 'X_te.index.sort_values()[0]')
        yield 'string', False, s+'\ntest_start=str(test_start)'
    elif key == 'check-order':
        yield 'earliest after sorting', True, change('X_te_s.index.min()', 'min(X_te_s.index)')
        yield 'first row', False, change('X_te_s.index.min()', 'X_te_s.index[0]')
        yield 'fractional', False, s+'\nn_later+=0.1'
    elif key == 'same-period':
        yield 'reordered pairs', True, s+'\npaired=paired.iloc[::-1]'
        yield 'wrong time keys', False, s+'\npaired.index=paired.index[::-1]'
        yield 'fractional', False, s+'\nn_tail+=0.1'
    elif key == 'folds':
        yield 'sort shuffled times', True, change('train_sizes, test_starts =', 's=s.sample(frac=1,random_state=5).sort_index()\ntrain_sizes, test_starts =')
        yield 'off by one', False, change('s.index[te[0]]', 's.index[te[1]]')
    elif key == 'wape':
        yield 'pairwise sum', True, change('np.abs(fact - pred).sum()', 'sum(abs(a-b) for a,b in zip(fact,pred))')
        yield 'drop zeros in numerator', False, change('np.abs(fact - pred).sum()', 'sum(abs(a-b) for a,b in zip(fact,pred) if a)')
    elif key in ('horizon-gap','leak-horizon'):
        yield 'RMSE via mean square', True, change('np.sqrt(((y[~train] - p) ** 2).mean())', 'np.mean(np.square(y[~train] - p))**.5')
        yield 'hourly information for daily forecast', False, change('(24, 48, 168), 24', '(1, 24, 168), 1')


def main():
    data = json.loads(Path(sys.argv[1]).read_text())
    cards = {d['id']: d for d in data if d['lesson'].startswith('ch12/') and 'solution' in d}
    names = ('baseline select split final staffing quantile grid daily zeros toy-trend make-features leak-test '
             'noshuffle check-order same-period folds wape horizon-gap leak-horizon acf-plot adf promo-feature').split()
    count = errors = 0
    with Path(sys.argv[2]).open('w') as stream, tempfile.TemporaryDirectory(prefix='exp12-') as tmp:
        shutil.copy(ROOT/'site/data/app_orders.csv', tmp)
        os.chdir(tmp)
        for key in names:
            task=cards[key]
            for label, expected, code in cases(task):
                result=run(code, check=task['check'], setup=task.get('setup'))
                actual=result['check']['passed']
                line=dict(id=f"{task['lesson']}/{key}", case=label, expected=expected, actual=actual, code=code,
                          message=result['check']['msg'], error=result['error'], out=result['out'])
                print(json.dumps(line, ensure_ascii=False), file=stream,flush=True)
                count+=1
                if expected != actual or result['error']:
                    errors+=1
                    print('Mismatch', key,label,result['check'],result['error'], flush=True)
        os.chdir(ROOT)
    assert count == 75
    print(f'{len(names)} tasks, {count} cases, {errors} discrepancies')
    return int(errors>0)

if __name__ == '__main__':
    sys.exit(main())
