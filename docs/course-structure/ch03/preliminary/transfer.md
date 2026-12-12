# Самостоятельная проба. События маркетплейса

Начало по `date` — 2026-12-12 22:00:18 +0500.

Цель — посчитать заказы и деньги, сохранив каждое отдельное событие. Прогноз до просмотра CSV и запуска расчёта:

| Вариант | Заказов | Возвраты, ₽ | Выручка после возвратов, ₽ |
|---|---:|---:|---:|
| Исходный | 1 | 100 | 700 |
| Повтор E-003 | 1 | 100 | 700 |
| Повтор E-003 и новое E-004 | 1 | 200 | 600 |

Две позиции входят в один заказ. Полная копия события ничего не меняет. Новый частичный возврат уменьшает выручку, даже если его позиция и сумма совпадают с первым.

## Код

~~~python
import pandas as pd

raw = pd.read_csv("site/data/marketplace_events.csv")
refund = raw.loc[raw["event_id"].eq("E-003")]
repeat = pd.concat([raw, refund], ignore_index=True)
second_refund = refund.assign(event_id="E-004")
two_refunds = pd.concat([repeat, second_refund], ignore_index=True)

def totals(events):
    # Одинаковые строки считаются одной доставкой события.
    events = events.drop_duplicates()
    assert events["event_id"].notna().all() and events["event_id"].is_unique
    purchase = events["event_type"].eq("purchase")
    refund = events["event_type"].eq("refund")
    assert (purchase | refund).all()
    assert events.loc[purchase, "amount_rub"].gt(0).all()
    assert events.loc[refund, "amount_rub"].lt(0).all()
    return {
        "заказов": events["order_id"].nunique(),
        "возвраты, ₽": -events.loc[refund, "amount_rub"].sum(),
        "выручка, ₽": events["amount_rub"].sum(),
    }

results = pd.DataFrame({
    "исходный": totals(raw),
    "повтор": totals(repeat),
    "повтор и новое событие": totals(two_refunds),
}).T
print(results)
~~~

## Вывод

Расчёт совпал с прогнозом. События покупки дают 800 ₽ по одному номеру заказа `M-051`. Исходный возврат уменьшает выручку на 100 ₽. При повторной доставке `E-003` денежный итог остаётся 700 ₽. `E-004` учитывается отдельно и даёт ещё 100 ₽ возврата. Позиция та же, поэтому удаление дублей по номеру заказа или позиции склеило бы разные события. Если один `event_id` останется в нескольких неполностью одинаковых строках, проверка остановит расчёт до сверки источника.

Конец по `date` — 2026-12-12 22:00:42 +0500.
