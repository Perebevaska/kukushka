"""Контрольные примеры из раздела Б плана. Выполняет координатор."""
from pathlib import Path
import re
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

data = Path(__file__).resolve().parents[3] / 'site/data'

# Время решения — 12:00. Обе доставки начаты, исход второй ещё не известен.
dates = pd.DataFrame({'start': ['11:00', '11:45'], 'end': ['11:40', '12:05']})
assert dates.query("start < '12:00' and end <= '12:00'").index.tolist() == [0]
depths = {7: 0.81, 3: 0.81, 2: 0.77}
assert min(depths, key=lambda depth: (-depths[depth], depth)) == 3

d = pd.read_csv(data / 'deliveries.csv')
d = d[d.actual_min.between(1, 299)]
train = d[['shop_id', 'courier', 'items']].copy()
new = train.iloc[:1, ::-1].copy()
new['shop_id'] = 'NEW'
columns = pd.get_dummies(train, dtype=int).columns
row = pd.get_dummies(new, dtype=int).reindex(columns=columns, fill_value=0)
assert row.columns.equals(columns)
assert row.filter(like='shop_id_').to_numpy().sum() == 0
assert row.filter(like='courier_').to_numpy().sum() == 1
late = d.actual_min > d.promised_min
rates = late.groupby(train.shop_id).mean()
assert new.shop_id.map(rates).fillna(late.mean()).iloc[0] == late.mean()

votes = np.array([.51, .52, .02])
assert (votes > .5).sum() == 2 and np.isclose(votes.mean(), .35)
history = pd.read_csv(data / 'churn_queue_history.csv').set_index('guest_id').sort_index()
top = history.risk.nlargest(10)
changed = history.risk.pow(2).nlargest(10)
assert top.index.equals(changed.index)
actual = history.loc[top.index, 'churned'].mean()
assert actual == .7 and not np.isclose(top.mean(), changed.mean())
print('Те же 10 ID. Доля уходов и два средних прогноза', actual, top.mean(), changed.mean())

residuals = np.array([36, 24]) - 30
assert residuals.tolist() == [6, -6] and residuals.mean() == 0
assert np.abs(residuals).mean() == 6

orders = pd.read_csv(data / 'guest_orders.csv')
copies = orders.iloc[[0] * 30]
groups = pd.concat([orders, copies], ignore_index=True).guest_id
for a, b in GroupKFold(5).split(groups, groups=groups):
    assert set(groups.iloc[a]).isdisjoint(groups.iloc[b])
print('После повтора заказа ещё 30 раз пересечений гостей на пяти фолдах нет.')

# Сверяем списки как последовательности, включая десятое место.
student = Path(__file__).parent / 'student'
for source, response, fields, prefix in (
    ('history', 'transfer', ('risk', 'days_since_last'), 'H'),
    ('current', 'transfer-next', ('risk',), 'N'),
):
    pool = pd.read_csv(data / f'churn_queue_{source}.csv')
    text = (student / f'{response}.md').read_text()
    ids = re.findall(prefix + r'\d{3}', text)
    for i, field in enumerate(fields):
        expected = sorted(zip(pool[field], pool.guest_id), key=lambda x: (-x[0], x[1]))
        assert ids[10*i:10*i+10] == [guest for _, guest in expected[:10]]
        print(response, field, 'совпали все десять ID', expected[9:11])
