# Первая сверка выпуска на 1 сентября

Факт присоединён к 24 выпущенным строкам по уникальной часовой метке. Для оценки взяты одни и те же 16 часов с метками с 07:00 по 22:00 включительно. Суммарный фактический спрос на них 183 заказа, это знаменатель WAPE. Доля рабочих часов с нехваткой для каждого плана составляет 3/16. При 6 заказах нужен один человек, при 7 — двое.

| Прогноз и план | Сумма абсолютных ошибок, заказы | WAPE | Недостающие бариста-часы | Лишние бариста-часы | Стоимость 4:1 | Стоимость 1:1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A, неделя назад | 66 | 36,07 % | 4 | 6 | 22 | 10 |
| B, среднее недель | 71,25 | 38,93 % | 3 | 9 | 21 | 12 |

При цене дефицита 4 и избытка 1 предпочтителен план B. Он покупает дополнительный бариста-час покрытия ценой трёх бариста-часов избытка, что снижает стоимость на 1 у.е. При одинаковых ставках выбираю A, он дешевле на 2 у.е. WAPE для A ниже. WAPE считает абсолютный промах в заказах, а стоимость округляет прогноз и факт по порогу мощности и применяет разные ставки к двум направлениям ошибки. Сравнение на одном дне отражает заданные условия, для вывода о стабильности решения нужна серия выпусков.

## Расчёт

Первый аргумент — сохранённый issued.csv, второй — facts.csv. Код читает файлы и печатает сверку.

```python
import sys

import numpy as np
import pandas as pd

plan = pd.read_csv(sys.argv[1], parse_dates=["datetime"])
facts = pd.read_csv(sys.argv[2], parse_dates=["datetime"]).rename(columns={"orders": "y"})
joined = plan.merge(facts[["datetime", "y"]], on="datetime", how="left", validate="one_to_one")
assert len(joined) == 24 and joined["y"].notna().all()
work = joined.loc[joined["datetime"].dt.hour.between(7, 22)]
needed = np.ceil(work["y"] / 6).clip(lower=1).astype(int)
denominator = work["y"].sum()
assert len(work) == 16 and denominator > 0
print("Рабочие часы", len(work), "Спрос", denominator)

for forecast in ("week", "mean4w"):
    error_sum = (work[forecast] - work["y"]).abs().sum()
    delta = work[f"staff_{forecast}"] - needed
    shortage = int((-delta).clip(lower=0).sum())
    surplus = int(delta.clip(lower=0).sum())
    print({
        "forecast": forecast,
        "error_sum": error_sum,
        "wape": error_sum / denominator,
        "short_hours": int(delta.lt(0).sum()),
        "shortage": shortage,
        "surplus": surplus,
        "cost_4_1": 4 * shortage + surplus,
        "cost_1_1": shortage + surplus,
    })
```
