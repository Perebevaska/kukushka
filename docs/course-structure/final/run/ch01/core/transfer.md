# Апрельский отчёт для фонда

## Прогноз до запуска

В апрельский расчёт попадут 012 на 80 ₽ для «Книг», первая читаемая запись 009 на 110 ₽ для «Питания» и первая запись 014 на 240 ₽ для «Питания». Всего ожидаю 430 ₽, из них 80 ₽ по программе «Книги» и 350 ₽ по программе «Питание».

В файле восемь записей, одна относится к маю. Из семи апрельских записей ожидаю три принятых платежа, две нечитаемые суммы, один точный повтор и один конфликт. При перестановке двух строк 014 общий итог сохранится, но 240 ₽ перейдут от «Питания» к «Книгам».

## Проверка на Python

```python
import csv
import datetime as dt
from io import StringIO

text = """payment_id,date,program,amount
009,2026-04-04,Книги,—
012,2026-04-12,Книги,80
009,2026-04-04,Питание,110
014,2026-04-15,Питание,240
012,2026-04-12,Книги,80
014,2026-04-15,Книги,240
017,2026-04-19,Книги,
018,2026-05-01,Питание,300
"""


def summarize(rows, year, month):
    accepted = {}
    unreadable = []
    repeats = 0
    conflicts = []
    in_period = 0
    outside_period = 0
    for row in rows:
        date = dt.date.fromisoformat(row["date"])
        if (date.year, date.month) != (year, month):
            outside_period += 1
            continue
        in_period += 1
        payment_id = row["payment_id"]
        try:
            amount = int(row["amount"])
        except ValueError:
            unreadable.append(payment_id)
            continue
        record = (date, row["program"], amount)
        if payment_id not in accepted:
            accepted[payment_id] = record
        elif record == accepted[payment_id]:
            repeats += 1
        else:
            conflicts.append((payment_id, accepted[payment_id], record))

    by_program = {}
    for date, program, amount in accepted.values():
        by_program[program] = by_program.get(program, 0) + amount
    assert in_period == len(accepted) + len(unreadable) + repeats + len(conflicts)
    return sum(by_program.values()), by_program, (
        in_period, outside_period, len(accepted), unreadable, repeats, conflicts
    )


rows = list(csv.DictReader(StringIO(text)))
original = summarize(rows, 2026, 4)
positions = [i for i, row in enumerate(rows) if row["payment_id"] == "014"]
first, second = positions
rows[first], rows[second] = rows[second], rows[first]
reordered = summarize(rows, 2026, 4)
assert original[:2] == (430, {"Книги": 80, "Питание": 350})
assert reordered[:2] == (430, {"Книги": 320, "Питание": 110})
print(original)
print(reordered)
```

## Письмо попечителям

Добрый день!

За апрель учли 430 ₽ по трём платежам. На программу «Книги» приходится 80 ₽, на «Питание» — 350 ₽. В выписке семь апрельских записей. Помимо трёх учтённых платежей, в ней две записи с нечитаемыми суммами, один точный повтор и одна конфликтующая запись. Платёж 018 датирован 1 мая и относится к следующему месяцу.

У банка нужно запросить читаемую сумму платежа 017 и сверить реквизиты платежа 009. У 009 в одной записи стоял прочерк и программа «Книги», а в учёт вошла строка на 110 ₽ по программе «Питание». Для платежа 014 нужно уточнить программу. Обе строки содержат 240 ₽, но указывают разные программы. Поэтому 430 ₽ — учтённая сумма, а полный итог и распределение по программам требуют сверки.

Если банк переставит строки 014, сумма останется 430 ₽. В письме нужно будет указать 320 ₽ по программе «Книги» и 110 ₽ по «Питанию» и отметить, что для 014 первой теперь идёт строка по программе «Книги».
