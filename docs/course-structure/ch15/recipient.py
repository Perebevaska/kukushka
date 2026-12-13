"""Из корня в доверенном окружении курса: python recipient.py core (или full).

Запускать только после чтения приложенных программ и проверки происхождения
артефактов. Временный каталог изолирует выходные файлы, не исполнение кода.
"""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, average_precision_score

here = Path(__file__).resolve().parent
site = here.parents[2] / 'site'
db = site / 'data/office.db'
tree = ast.parse((here / 'expert-data.py').read_text())
sql = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
           and any(isinstance(i, ast.Name) and i.id == 'sql' for i in n.targets))
dates = ['2025-09-30', '2025-12-31', '2026-03-31', '2026-06-30', '2026-09-30']


def panel(src, day):
    with sqlite3.connect(src.resolve().as_uri()+'?mode=ro', uri=True) as con:
        return pd.read_sql_query(sql, con, params={'d': day}).set_index('client_id')


def compare(actual, expected):
    pd.testing.assert_frame_equal(actual[expected.columns].sort_index(), expected.sort_index(),
                                  check_dtype=False, check_exact=False, rtol=1e-10, atol=1e-8)


def early(reports, only_data):
    read = lambda filename: pd.read_csv(reports / (filename+'.csv'))
    keys = ['client_id', 'cutoff']
    stored = read('early_sample').set_index(keys)
    assert stored.index.is_unique
    for date in dates[:3]:
        compare(stored.xs(date, level='cutoff'), panel(db, date))
    june = panel(db, dates[3])
    features = read('june_features').set_index('client_id')
    assert 'churn' not in features and features.index.is_unique
    compare(features, june.drop(columns='churn'))
    folds = read('early_folds')
    assert folds.groupby('client_id').fold.nunique().eq(1).all()
    assert set(folds.client_id) == set(stored.index.get_level_values('client_id'))
    assert set(stored.index.get_level_values('cutoff')) == set(dates[:3])
    print('SQL', len(stored), 'ранних строк, 16 признаков,', folds.fold.nunique(),
          'групповых фолдов,', len(june), 'июньских ID')
    if only_data:
        return
    oof = read('early_oof').set_index(keys).sort_index()
    pd.testing.assert_series_equal(oof.churn, stored.sort_index().churn, check_dtype=False)
    pred = read('june_predictions').set_index('client_id').sort_index()
    assert pred.index.equals(june.index) and 'churn' not in pred
    for y, p in ((oof.churn, oof.p), (june.churn, pred.p)):
        assert p.between(0, 1).all()
        print('ROC/AP', roc_auc_score(y, p), average_precision_score(y, p))
    expected = order(june, pred.p, limit)
    assert read('june_queue').client_id.tolist() == expected.index.tolist()
    money = expected.revenue_90.clip(lower=0) / 3
    costs = 1500*len(money) + .2*money.sum()
    kept = .5*.35*12*(expected.churn*money).sum()
    print('Июнь', len(expected), 'ушли', int(expected.churn.sum()), 'затраты', costs,
          'сценарная чистая сумма', kept-costs)


def order(rows, p, k):
    base = rows.revenue_90.clip(lower=0)/3
    gain = p*.5*.35*12*base - 1500 - .2*base
    return rows.assign(exp_profit=gain, p_churn=p).loc[gain>0].sort_values(
        ['exp_profit', 'client_id'], ascending=[False, True]).head(k)


def verify_bundle(root, src):
    model_path = root / 'models/office_churn/1.0'
    card = json.loads((model_path / 'passport.json').read_text())
    assert card['data_md5'] == hashlib.md5(db.read_bytes()).hexdigest()
    assert card['call_limit'] == limit
    fields = card['features']
    frame = panel(src, dates[-1])
    assert len(fields) == 16 and set(fields) == set(frame)-{'churn'}
    model = joblib.load(model_path / 'model.joblib')
    p = pd.Series(model.predict_proba(frame[fields])[:, list(model.classes_).index(1)], index=frame.index)
    golden = pd.read_csv(model_path / 'golden.csv').set_index('client_id')
    assert len(golden) == 20 and golden.index.is_unique
    compare(golden, frame.loc[golden.index, fields])
    delta = (golden.expected-p.loc[golden.index]).abs()
    assert delta.le(1e-9).all()
    print('20 контрольных вероятностей, максимальное отклонение', delta.max())
    for k in (limit, 3):
        expect = order(frame, p, k)
        suffix = '' if k == limit else '_k3'
        check_csv(root / f'reports/call_list_2026-09-30{suffix}.csv', expect)
        if not suffix:
            assert len(expect) == card['n_calls']
            assert round(expect.exp_profit.sum()) == card['expected_profit']
    return model, fields


def check_csv(path, expected):
    actual = pd.read_csv(path)
    cols = ['client_id','city','p_churn','exp_profit']
    assert list(actual) == cols
    assert actual.client_id.tolist() == expected.index.tolist()
    assert actual.city.tolist() == expected.city.tolist()
    for col, precision in [('p_churn',3), ('exp_profit',0)]:
        np.testing.assert_allclose(actual[col].astype(float), expected[col].round(precision), atol=1e-10, rtol=0)
    print(path.name, len(actual), actual.client_id.head(3).tolist(), expected.exp_profit.sum())


def run(*args, cwd):
    result = subprocess.run([sys.executable,'-B', *map(str,args)], cwd=cwd,
                            text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        print(result.stdout[-3500:])
        result.check_returncode()
    if isinstance(args[0], Path):
        print(args[0].name, 'код 0')
        print('\n'.join(line for line in result.stdout.splitlines()
                        if line.startswith(('Итог:', '  •', 'Стоит посмотреть'))))
    else:
        print(args[0], 'код 0', result.stdout.strip().splitlines()[-1])


def tie(folder, profile):
    # Две точно равные пользы и одна на 14 копеек больше, все три округлятся до 5100.
    check = """
import pandas as pd
x = pd.DataFrame({'client_id':['B','A','C','D'],'p':[.2,.2,.2+.14/63000,.9],
                  'revenue_90':[90000,90000,90000,0]})
if __import__('sys').argv[1]=='core':
    from src.policy import score_calls, choose_queue
    select = lambda rows,k: choose_queue(score_calls(rows),k)
else:
    from src.modeling import call_queue
    select = call_queue
for rows in [x, x.iloc[::-1]]:
    for k in (0,1,2,3,4):
        assert select(rows,k).client_id.tolist()==['C','A','B'][:k]
print('Порядок C, A, B и пропуск D для двух порядков входа и лимитов 0–4')
"""
    subprocess.run([sys.executable,'-B','-c',check,profile],cwd=folder,check=True)


def replay(src, work, incident=False):
    for p in src.rglob('*'):
        assert not p.is_symlink()
    shutil.copytree(src,work)
    (work / 'data').mkdir()
    for name in (['service_log.jsonl','guests_churn.csv'] if incident else ['office.db']):
        shutil.copyfile(site/'data'/name, work/'data'/name)
    notebook = 'service_project.ipynb' if incident else 'final_project.ipynb'
    run(site/'notebooks/check_notebook.py', notebook, '--timeout', '1800', cwd=work)
    if incident:
        return
    for title, bundle in [('переданный',src), ('после перезапуска',work)]:
        print(title)
        result = verify_bundle(bundle, db)
        if bundle == src:
            model, fields = result
    # Отдельная чистая выдача с исходной моделью, даже если блокнот записал другую.
    folder = work.parent/'release'
    shutil.copytree(src, folder)
    (folder/'data').mkdir()
    current = folder/'data/office.db'
    shutil.copy(db,current)
    tie(folder, src.parent.name)
    for name,k in [('normal',limit),('three',3),('zero',0),('future',3),('changed',3)]:
        if name == 'future':
            with sqlite3.connect(current) as con:
                con.execute("insert into orders values ('future',?,'2026-10-01',1,1e8,0,'доставлен')",
                            (chosen,))
        if name == 'changed':
            with sqlite3.connect(current) as con:
                con.execute('delete from orders where client_id=?',(chosen,))
        frame = panel(current, dates[-1])
        prob = model.predict_proba(frame[fields])[:,list(model.classes_).index(1)]
        expected = order(frame,prob,k)
        if name == 'three':
            chosen = str(expected.index[0])
        if name == 'changed':
            assert chosen not in expected.index
        output = folder/'reports'/(name+'.csv')
        run('score.py','--cutoff',dates[-1], '--output',output,
            *([] if name=='normal' else ['--call-limit',k]),
            *(['--allow-different-db'] if name in ('future','changed') and src.parent.name=='full' else []),
            cwd=folder)
        check_csv(output, expected)
        if name == 'future':
            assert output.read_bytes() == (output.parent/'three.csv').read_bytes()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('profile', choices=('core','full'))
    parser.add_argument('--data-only',action='store_true')
    args=parser.parse_args()
    student=here/args.profile
    locked=[json.loads(line) for line in (student/'chronology.jsonl').read_text().splitlines()]
    for row in locked:
        assert hashlib.sha256((student/row['file']).read_bytes()).hexdigest()==row['sha256'],row['file']
    print(args.profile, 'SHA-256',len(locked))
    project=student/'project'
    if not args.data_only:
        assert list(dict.fromkeys(r['stage'] for r in locked if r['stage'].startswith('stage')))==[
            'stage1','stage2','stage3','stage4','stage5']
        limit=json.loads((project/'models/office_churn/1.0/passport.json').read_text())['call_limit']
    early(project/'reports', args.data_only)
    if not args.data_only:
        with tempfile.TemporaryDirectory() as temp:
            for name in ('MPLCONFIGDIR','IPYTHONDIR','JUPYTER_RUNTIME_DIR','JUPYTER_CONFIG_DIR'):
                os.environ[name]=str(Path(temp)/name)
            replay(project,Path(temp)/'project')
            if args.profile=='full':
                replay(student/'incident', Path(temp)/'incident', True)
