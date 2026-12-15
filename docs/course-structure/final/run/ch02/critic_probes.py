"""Пары решений для аудита главы 2 на ecae8573.

Из корня проекта: /tmp/ds-pilot2/venv/bin/python
  docs/course-structure/final/run/ch02/critic_probes.py /tmp/ds-pilot2/tasks.json
"""

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from textwrap import dedent

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'site/assets'))
from harness import run

DATA = ROOT / 'site/data'
REPLAY_ANCHOR = '''            _frame.to_csv(_os.path.join(_folder, _name), index=False)
        try:
'''
RESTORE_CSV = '''        from pathlib import Path as _Path
        from shutil import copyfile as _copyfile
        for _name in ('orders_3m.csv', 'shops.csv', 'menu.csv'):
            _original = _Path(_previous, _name)
            if _name not in _tables and _original.is_file():
                _copyfile(_original, _Path(_folder, _name))
'''


@contextmanager
def task_files(task, overrides):
    previous = Path.cwd()
    with tempfile.TemporaryDirectory(prefix='ch02-critic-') as name:
        folder = Path(name)
        for file in task['files']:
            if file in overrides:
                overrides[file].to_csv(folder / file, index=False)
            else:
                shutil.copyfile(DATA / file, folder / file)
        try:
            os.chdir(folder)
            yield
        finally:
            os.chdir(previous)


def emit(**fields):
    print(json.dumps(fields, ensure_ascii=False))


def probe(key, label, code, target, overrides=None, repair_replay=False):
    task = TASKS[key]
    check = task['check']
    if repair_replay:
        assert REPLAY_ANCHOR in check, 'Имитация рассчитана на исходную проверку ecae8573.'
        check = check.replace(REPLAY_ANCHOR, REPLAY_ANCHOR.replace('        try:\n', RESTORE_CSV + '        try:\n', 1))
    with task_files(task, overrides or {}):
        verdict = run(code, check, task['setup'], task['display'])
    emit(task=key, probe=label, should_pass=target, passed=verdict['check']['passed'],
         executed=verdict['ok'], message=verdict['check']['msg'], output=verdict['out'].strip())
    return verdict['check']['passed']


def solution(key):
    return SOURCES[key]['solution']


def merge_probe():
    orders = pd.read_csv(DATA / 'orders_3m.csv')
    directory = pd.read_csv(DATA / 'shops.csv')
    for variant, shops in [('исходный', directory),
                           ('дубль первой строки', pd.concat([directory, directory.iloc[:1]])),
                           ('без второй строки', directory.drop(directory.index[1]))]:
        joined = orders.merge(shops, on='shop_id', how='left', indicator=True)
        matched = joined._merge == 'both'
        changed = joined.groupby('shop_id')['amount'].sum() - orders.groupby('shop_id')['amount'].sum()
        try:
            orders.merge(shops, on='shop_id', how='left', validate='many_to_one')
        except pd.errors.MergeError:
            guard = 'MergeError'
        else:
            guard = 'ok'
        emit(merge=variant, rows=len(joined), revenue=int(joined.amount.sum()),
             changed_by_shop={key: int(delta) for key, delta in changed.items() if delta},
             unmatched=joined.loc[~matched, 'shop_id'].value_counts().to_dict(),
             matched_revenue=int(joined.loc[matched, 'amount'].sum()), validation=guard)

    key = '05-merge/validate'
    ready = SOURCES[key]['starter']
    alternative = ready + dedent('''
        from pandas.errors import MergeError
        caught = False
        try:
            df.merge(shops_bad, on='shop_id', how='left', validate='many_to_one')
        except MergeError:
            caught = True
        counts = shops_bad['shop_id'].value_counts()
        extra = (df['shop_id'].map(counts).fillna(1) - 1).sum()
    ''')
    probe(key, 'перехват MergeError и расчёт из кратности ключей', alternative, True)
    probe(key, 'тот же расчёт с переменной orders вместо df',
          alternative.replace('df =', 'orders =').replace('df.merge', 'orders.merge').replace("df['", "orders['"), True)
    broad = alternative.replace('except MergeError:', 'except Exception:')
    probe(key, 'широкий перехват при правильном merge', broad, False)
    wrong_key = broad.replace("on='shop_id'", "on='shop'")
    probe(key, 'широкий перехват скрывает KeyError неверного ключа', wrong_key, False)


def replay_files(simulate_csv_copy):
    cases = [
        ('05-merge/per-seat', 'menu.csv',
         'best_per_seat = t.sort_values("per_seat", ascending=False)["shop_id"].iloc[0]',
         'best_per_seat = t.sort_values("revenue", ascending=False)["shop_id"].iloc[0]'),
        ('05-merge/margin', 'shops.csv',
         'full["cost_s"] * full["size"].map(SIZE_K) * full["qty"]',
         'full["cost_s"] * full["size"].map(SIZE_K)'),
        ('05b-join-index/align', 'menu.csv', None, None),
        ('07s-subqueries-cte/cheap', 'shops.csv', None, None),
        ('07s-subqueries-cte/subquery', 'menu.csv', None, None),
    ]
    for key, existing, target, error in cases:
        code = f'import pandas as pd\ncontext = pd.read_csv({existing!r})\n' + solution(key)
        probe(key, 'решение с дополнительным чтением доступного ' + existing, code, True)
        if simulate_csv_copy:
            probe(key, 'та же попытка с копированием исходного CSV в повтор', code, True, repair_replay=True)
        if target:
            assert target in code
            wrong = code.replace(target, error)
            probe(key, 'содержательная ошибка', wrong, False, repair_replay=simulate_csv_copy)


def conclusion_probe():
    key = '08a-nb-report/conclusion'
    code = solution(key)
    alternate = code.replace('сравнить декабрь с ноябрём и проверить, держится ли рост без сезонного напитка.',
                             'сравнить декабрь с ноябрём и проверить вклад PRM-1 в динамику.')
    probe(key, 'точные метрики и свободная строка с названием филиала', alternate, True)
    wrong = code.replace('df.groupby("shop_id")["amount"].sum()', 'df.groupby("shop_id")["amount"].mean()')
    probe(key, 'лидер по среднему чеку принят за лидера по выручке', wrong, False)
    orders = pd.read_csv(DATA / 'orders_3m.csv', parse_dates=['datetime'])
    first_kzn = orders.index[orders['shop_id'] == 'KZN-1'][0]
    orders.loc[first_kzn, 'amount'] += 5000
    by_shop = orders.groupby('shop_id')['amount']
    emit(conclusion_control='первая сумма KZN-1 +5000',
         top_revenue=by_shop.sum().idxmax(), top_check=by_shop.mean().idxmax())
    override = {'orders_3m.csv': orders}
    probe(key, 'правильная сумма на контрольном CSV', code, True, override)
    probe(key, 'средний чек на контрольном CSV', wrong, False, override)


def verdict_probe():
    key = '09-project/verdicts'
    code = solution(key)
    alternate = code.replace('verdicts["H1"] = verdict((growth > 0).all())',
                             'verdicts["H1"] = "подтвердилась" if growth.gt(0).all() else "не подтвердилась"')
    wrong = code.replace('verdicts["H1"] = verdict((growth > 0).all())',
                         'verdicts["H1"] = verdict((growth.add(1).prod() - 1) > 0)')
    rounded = code.replace('margin = (g["amount"] - g["cost"]) / g["amount"] * 100',
                           'margin = ((g["amount"] - g["cost"]) / g["amount"] * 100).round(1)')
    probe(key, 'условное выражение для H1', alternate, True)
    probe(key, 'H1 заменяет оба прироста одним итоговым', wrong, False)
    probe(key, 'H6 округляет маржу перед сравнением', rounded, False)
    h2_wrong = code.replace('bool(set(shops.index[shops["seats"] == shops["seats"].max()]) & set(shops.index[shops["revenue"] == shops["revenue"].max()]))',
                            'shops["seats"].idxmax() == shops["revenue"].idxmax()')
    probe(key, 'H2 выбирает одного лидера при возможной ничьей', h2_wrong, False)
    h5_tie = code.replace('peak = load.stack().idxmax()', 'peak = load.stack().iloc[::-1].idxmax()')
    probe(key, 'H5 при равной нагрузке берёт последнюю клетку', h5_tie, True)
    orders = pd.read_csv(DATA / 'orders_3m.csv', parse_dates=['datetime'])
    nov = orders['datetime'].dt.month == 11
    for factor in (0.50, 0.88):
        changed = orders.copy()
        changed.loc[nov, 'amount'] = (changed.loc[nov, 'amount'] * factor).round().astype(int)
        revenues = changed.groupby(changed['datetime'].dt.month)['amount'].sum().to_dict()
        emit(verdict_control=f'ноябрь × {factor}', revenue=revenues)
        override = {'orders_3m.csv': changed}
        probe(key, f'условное выражение при ноябре × {factor}', alternate, True, override)
        probe(key, f'итоговый прирост при ноябре × {factor}', wrong, False, override)
    # Выручки подобраны так, чтобы округление разницы чуть ниже 3 п. п. перевернуло вердикт.
    full = orders.merge(pd.read_csv(DATA / 'shops.csv'), on='shop_id').merge(pd.read_csv(DATA / 'menu.csv'), on='drink')
    cost = full['cost_s'] * full['size'].map({'S': 1.0, 'M': 1.25, 'L': 1.5}) * full['qty']
    by_category = full.assign(cost=cost).groupby('category')[['amount', 'cost']].sum()
    coffee_margin = (1 - by_category.loc['кофе', 'cost'] / by_category.loc['кофе', 'amount']) * 100
    target = int(by_category.loc['не кофе', 'cost'] / (1 - (coffee_margin + 3) / 100)) - 1
    delta = target - int(by_category.loc['не кофе', 'amount'])
    changed = orders.copy()
    non_coffee = full.loc[full['category'] == 'не кофе', 'order_id'].iloc[0]
    changed.loc[changed['order_id'] == non_coffee, 'amount'] += delta
    other_margin = (1 - by_category.loc['не кофе', 'cost'] / target) * 100
    emit(verdict_control='граница H6', coffee_margin=coffee_margin, other_margin=other_margin,
         gap=other_margin - coffee_margin, rounded_gap=round(other_margin, 1) - round(coffee_margin, 1))
    override = {'orders_3m.csv': changed}
    probe(key, 'H6 без округления на контрольном CSV', code, True, override)
    probe(key, 'H6 с округлением на контрольном CSV', rounded, False, override)


def sql_probe():
    key = '11-sql-project/p-tables'
    code = solution(key)
    left_anti = code.replace('WHERE NOT EXISTS (SELECT 1 FROM items AS i WHERE i.order_id = o.order_id)',
                             'LEFT JOIN items AS i ON i.order_id = o.order_id WHERE i.order_id IS NULL')
    inner_anti = left_anti.replace('LEFT JOIN', 'INNER JOIN')
    first = pd.read_csv(DATA / 'zdb_orders.csv')['order_id'].iloc[0]
    items = pd.read_csv(DATA / 'zdb_items.csv')
    override = {'zdb_items.csv': items.loc[items['order_id'] != first]}
    emit(sql_control='удалены все позиции заказа', order=first, removed_rows=len(items) - len(override['zdb_items.csv']))
    probe(key, 'антисоединение LEFT JOIN до удаления позиций', left_anti, True)
    probe(key, 'антисоединение INNER JOIN до удаления позиций', inner_anti, False)
    probe(key, 'антисоединение LEFT JOIN при одном пустом заказе', left_anti, True, override)
    probe(key, 'антисоединение INNER JOIN при одном пустом заказе', inner_anti, False, override)

    key = '11-sql-project/p-city-month'
    code = solution(key)
    city_alt = code.replace('city_month = duckdb.sql("""', 'city_month = duckdb.sql("""\n'
                            '    WITH amounts AS (SELECT order_id, SUM(qty * price) AS total FROM items GROUP BY order_id)')
    city_alt = city_alt.replace('COUNT(DISTINCT o.order_id) AS orders, SUM(i.qty * i.price) AS revenue',
                                'COUNT(*) AS orders, SUM(i.total) AS revenue').replace('JOIN items AS i', 'JOIN amounts AS i')
    probe(key, 'CTE сворачивает позиции до заказов перед агрегированием', city_alt, True)
    probe(key, 'COUNT(*) считает позиции после прямого JOIN', code.replace('COUNT(DISTINCT o.order_id)', 'COUNT(*)'), False)

    key = '11-sql-project/p-cohorts'
    code = solution(key)
    cohort_alt = code.replace('SELECT DISTINCT o.guest_id', 'SELECT o.guest_id').replace('COUNT(*) AS guests',
                                                                                       'COUNT(DISTINCT guest_id) AS guests')
    probe(key, 'COUNT DISTINCT вместо DISTINCT на промежуточных строках', cohort_alt, True)
    probe(key, 'COUNT(*) считает заказы вместо уникальных гостей', code.replace('SELECT DISTINCT o.guest_id', 'SELECT o.guest_id'), False)


def task_index(export):
    return {f"{task['lesson'].removeprefix('ch02/')}/{task['id']}": task
            for task in json.loads(export.read_text())
            if task['kind'] == 'task' and task['lesson'].startswith('ch02/')}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('export', type=Path)
    parser.add_argument('--candidate-export', type=Path, help='Экспорт до исправлений для неизменных программ проб.')
    parser.add_argument('--simulate-csv-copy', action='store_true', help='Проверить копирование CSV поверх исходной проверки ecae8573.')
    args = parser.parse_args()
    TASKS = task_index(args.export)
    SOURCES = task_index(args.candidate_export) if args.candidate_export else TASKS
    emit(python=sys.version.split()[0], pandas=pd.__version__, duckdb=duckdb.__version__)
    merge_probe()
    replay_files(args.simulate_csv_copy)
    conclusion_probe()
    verdict_probe()
    sql_probe()
