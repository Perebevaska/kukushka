# Перенос на выгрузку маркетплейса

Начало по `date` — 2026-12-12 22:18:54 +0500.

## Прогноз до расчётов

| Выгрузка | Заказов | Возвраты, ₽ | Выручка после возвратов, ₽ |
|---|---:|---:|---:|
| Исходная | 1 | 100 | 700 |
| С повтором E-003 | 1 | 100 | 700 |
| С повтором E-003 и новым E-004 | 1 | 200 | 600 |

Событие E-003 повторено с тем же ключом и полями. У E-004 новый ключ, поэтому он учитывается отдельно. Число покупавших заказов считаю по уникальному номеру заказа, а сумма выручки — подписанная сумма событий после очистки.

## Проверка

```python
from pathlib import Path
import pandas as pd

raw = pd.read_csv(Path("site/data/marketplace_events.csv"))
refund = raw.loc[raw["event_id"].eq("E-003")]
with_copy = pd.concat([raw, refund], ignore_index=True)
with_new_refund = pd.concat([with_copy, refund.assign(event_id="E-004")], ignore_index=True)

def summarize(events):
    assert events["event_id"].notna().all()
    clean = events.drop_duplicates()
    assert clean["event_id"].is_unique, "Один event_id имеет конфликтующие версии"
    purchases = clean.loc[clean["event_type"].eq("purchase")]
    refunds = clean.loc[clean["event_type"].eq("refund")]
    return purchases["order_id"].nunique(), -refunds["amount_rub"].sum(), clean["amount_rub"].sum()

for label, frame in [("исходная", raw), ("с повтором", with_copy), ("с новым возвратом", with_new_refund)]:
    print(label, *summarize(frame))
```

Получились те же три строки, что и в прогнозе. Полная копия возврата не меняет ни одну метрику. Дополнительный возврат с другим ключом увеличивает возвраты на 100 ₽ и уменьшает чистую выручку на 100 ₽. У заказа две позиции, и ни число событий, ни число позиций не заменяет число заказов. Если один ключ встретится с разными полями, проверка остановится до подсчёта.

Завершение по `date` — 2026-12-12 22:19:17 +0500.
