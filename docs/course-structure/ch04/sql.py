"""Запуск SQL из текста уроков в DuckDB, сверка с pandas из корня проекта."""
from pathlib import Path
import math
import re

import duckdb
import pandas as pd


def queries(lesson):
    text = Path(f'content/ch04/{lesson}.md').read_text()
    return re.findall(r'^```sql\n(.*?)^```', text, flags=re.MULTILINE | re.DOTALL)


deliveries = pd.read_csv('site/data/deliveries.csv', parse_dates=['created'])
all_shops, bad_weather = queries('04-slices')
rolling, = queries('05-time')
corr, = queries('06-correlation')
for extra in [False, True]:
    if extra:
        # Добавим три спорных строки. Они не должны изменить ни один результат.
        rows = deliveries.iloc[:3].copy()
        rows['delivery_id'] = ['D-X', 'D-Y', 'D-Z']
        rows['actual_min'] = [0, None, 300]
        deliveries = pd.concat([deliveries, rows], ignore_index=True)
    valid = deliveries.loc[deliveries.actual_min.between(1, 299)].copy()
    valid['late'] = valid.actual_min > valid.promised_min
    for sql, key, frame in [(all_shops, 'shop_id', valid),
                            (bad_weather, 'courier', valid[valid.weather.isin(['снег', 'дождь'])])]:
        grouped = frame.groupby(key)
        result = duckdb.sql(sql).df().set_index(key).sort_index()
        assert result.index.tolist() == sorted(grouped.groups)
        assert result.iloc[:, 0].tolist() == grouped.size().tolist()
        assert result.late_pct.tolist() == (grouped.late.mean()*100).round(1).tolist()
        if 'median_min' in result:
            assert result.median_min.tolist() == grouped.actual_min.median().tolist()
    r = duckdb.sql(corr).fetchone()[0]
    assert math.isclose(r, valid.distance_km.corr(valid.actual_min))
    shop = valid[valid.shop_id == 'KZN-2']
    print('Строк', len(deliveries), 'в фильтре', len(valid), 'KZN-2', shop.late.sum(), len(shop), 'r', round(r, 4))

daily = pd.DataFrame({'day':pd.date_range('2026-03-01', periods=8), 'revenue':range(1,9)})
for first in [1, 0, None]:
    daily.loc[0, 'revenue'] = first
    values = duckdb.sql(rolling).df().smooth
    pd.testing.assert_series_equal(values, daily.revenue.rolling(7).mean(), check_names=False)
    print('Первая выручка', first, 'средние', values.tolist())
