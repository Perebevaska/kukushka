---
title: "Сервис в работе: пакет, время ответа, FastAPI, тесты"
lead: "Обработчик с проверкой входа и кодами ответа готов — теперь доводим его до работы. Пакет запросов, в котором одна плохая строка не роняет остальные; время ответа в процентилях p50 и p95 и цена одиночного вызова против пакета; та же логика как веб-сервис на FastAPI и pydantic; тесты, которые ловят дыры в проверке до выкладки."
files: [guests_churn.csv]
recap:
  - "Пакет запросов обрабатывают по одному гостю и возвращают ответ на каждого в том же порядке: ошибки — внутри ответов, а не исключениями, поэтому одна плохая строка не роняет пакет."
  - "Время ответа меряют `time.perf_counter()` и описывают процентилями p50 и p95, а не средним. Пакетом модель считает на строку в десятки-сотни раз быстрее, чем по одному вызову: если решение не нужно «здесь и сейчас», считайте пакетом."
  - "FastAPI + pydantic превращают ту же логику в веб-сервис: модель запроса с ограничениями полей, проверка и ответ 422 — автоматически."
  - "Проверку входа покрывают тестами: список случаев «название, запрос, ожидаемый код» прогоняют после каждого изменения; каждую найденную поломку добавляют в список."
---

Обработчик `predict_one` — проверка входа, модель оттока гостей, ответ с кодом 200, 422 или 500 — мы собрали в уроке «Модель как сервис: запрос, проверка, ответ». Здесь доводим его до работы: пакет запросов, время ответа, веб-сервис на FastAPI и тесты проверки.

## Пакет запросов

Иногда приложение присылает сразу несколько гостей. Главное правило: **одна плохая строка не должна ронять весь пакет**. Обрабатываем каждого гостя отдельно и возвращаем ответ на каждого — в том же порядке.

```python
import pandas as pd

def predict_batch(payloads, predict_one):
    results = [predict_one(p) for p in payloads]
    return pd.DataFrame(results)

# условный ответ для проверки порядка строк
def fake_predict_one(p):
    if "visits_90d" not in p:
        return {"status": 422, "errors": ["visits_90d: обязательное поле"]}
    return {"status": 200, "proba": round(1 / (1 + p["visits_90d"]), 3)}

res = predict_batch([{"visits_90d": 0}, {"city": "Уфа"}, {"visits_90d": 3}], fake_predict_one)
print(res)
print(res["status"].value_counts().to_dict())
```

**Что здесь происходит:**

- `[predict_one(p) for p in payloads]` — ответ на каждого гостя, ошибки — внутри ответов, а не исключениями.
- `pd.DataFrame(список_словарей)` — у успешных ответов есть `proba`, у ошибочных — `errors`; pandas заполнит отсутствующие значения `NaN`.

- Здесь вместо настоящей модели — функция-заглушка. Так удобно проверять обвязку отдельно от модели.

::: figure batch-isolation
Три запроса из примера: второй без `visits_90d` получает свой 422, а первый и третий — нормальные ответы. Пакет не падает целиком.
:::

{{practice: batch}}

## Сколько длится ответ

Для онлайн-сервиса скорость — часть качества: если экран бонусов ждёт ответа секунду, гость его закроет. Время меряют `time.perf_counter()` — это точный секундомер.

```python
import time
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import LogisticRegression

g = pd.read_csv("guests_churn.csv")
X = g.drop(columns=["guest_id", "churned", "card_blocked"])
NUM = ["tenure_months", "app", "visits_90d", "days_since_last", "avg_check", "delivery_share", "promo_used", "complaints"]
CAT = ["city", "fav_category"]
pre = ColumnTransformer([("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), NUM),
                         ("cat", OneHotEncoder(handle_unknown="ignore"), CAT)])
model = Pipeline([("prep", pre), ("model", LogisticRegression(max_iter=2000))]).fit(X, g["churned"])

times = []
for i in range(100):
    row = X.iloc[[i]]
    t0 = time.perf_counter()
    model.predict_proba(row)
    times.append((time.perf_counter() - t0) * 1000)      # миллисекунды

t0 = time.perf_counter()
model.predict_proba(X.head(100))
batch_ms = (time.perf_counter() - t0) * 1000

print(f"по одному: p50 = {np.percentile(times, 50):.2f} мс, p95 = {np.percentile(times, 95):.2f} мс")
print(f"пакетом: {batch_ms / 100:.3f} мс на гостя")
```

**Что здесь происходит:**

- Засекаем время до и после вызова; разница, умноженная на 1000, — миллисекунды.
- `np.percentile(times, 50)` — **p50**, медиана. `np.percentile(times, 95)` — **p95**, оценка времени, за которое завершаются примерно 95 % запросов. NumPy по умолчанию вычисляет процентиль с линейной интерполяцией. Если задержки повторяются на границе, доля строго более медленных ответов может быть меньше 5 %.

**Что получилось:** на один запрос уходят миллисекунды (в браузерном Python — чуть дольше, чем на сервере). А пакетом то же самое считается в десятки-сотни раз быстрее на гостя: львиная доля времени — накладные расходы на сам вызов (проверки sklearn, создание таблицы), а не арифметика. Вывод: если решение не нужно «здесь и сейчас», считайте пакетом.

::: note Почему процентили, а не среднее
Время ответа почти всегда имеет «хвост»: большинство запросов быстрые, но изредка какой-то тормозит в десять раз (сборка мусора, соседняя задача на сервере). Среднее этот хвост размазывает, а пользователь его замечает. Поэтому требования пишут так: «p95 не больше 100 мс» — здесь это 95-й процентиль времени успешных запросов сервиса. Один гость может отправить несколько запросов. Чтобы узнать, сколько человек ждал экран целиком, нужно измерение в приложении.

Например, из 100 запросов 94 завершились за 8 мс, а ещё 6 — за 96 мс. p95 равен 96 мс, и запросов строго медленнее 96 мс нет.
:::

::: figure latency-tail
Условные 100 запросов: 92 быстрых около 8 мс и 8 медленных. Медиана и среднее говорят «быстро», а p95 попадает в хвост — в область медленных ответов сервиса.
:::

::: tip Аналогия
Время ответа — как очередь в кофейне: если в среднем гость ждёт две минуты, это ничего не говорит о том, что каждый двадцатый ждёт десять. Управляющий может посчитать p95 по посещениям и отдельно изучить жалобы. У постоянного гостя бывает несколько посещений.
:::

::: quiz
Почему требование к скорости сервиса формулируют как «p95 не больше 100 мс», а не через среднее время?

- [x] У времени ответа есть хвост редких медленных запросов, который среднее размазывает
  > По p95 видно, за какое время сервис успевает обработать примерно 95 % запросов. Чтобы оценить ожидание человека, отдельно измерьте время до появления результата на экране.
- [ ] Среднее время в миллисекундах посчитать нельзя
  > Посчитать можно, просто оно плохо описывает хвост медленных запросов.
- [ ] p95 — это 95 % от среднего времени ответа
  > p95 вычисляют по упорядоченным задержкам. По среднему времени этот процентиль вычислить нельзя.
- [ ] p95 всегда меньше среднего, поэтому требование получается мягче и его легче выполнить
  > Наоборот: при «хвосте» p95 обычно заметно больше и среднего, и медианы — требование по нему строже.
:::

{{practice: tail, latency}}

## Тот же сервис на FastAPI

Обработчик и проверка входа, которые мы написали, — обычные функции. Чтобы приложение могло вызвать их по сети, их оборачивают в веб-сервис. Самый популярный инструмент для этого в Python — **FastAPI**. В браузере его не запустить, поэтому код ниже — для вашего компьютера.

Сначала несколько слов о том, как устроен веб-сервис, — без этого код читается как заклинание:

- **Веб-сервис** — программа, которая запущена и ждёт запросов по сетевому **адресу**. Адрес состоит из компьютера и порта: `127.0.0.1` — это «этот же компьютер», а **порт** `8000` — номер «двери», за которой слушает именно наш сервис (на одном компьютере их может быть много, у каждого своя дверь).
- **Путь** — часть адреса после порта: `http://127.0.0.1:8000/predict`. У одного сервиса может быть несколько путей, например `/predict` и `/docs`.
- Приложение шлёт **запрос**. У запроса есть метод: **GET** — «дай страницу», **POST** — «вот данные, обработай». Мы шлём анкету гостя в JSON, поэтому нужен POST. Сервис отвечает JSON-текстом и кодом из раздела «Коды ответа» урока «Модель как сервис: запрос, проверка, ответ».
- `@app.post("/predict")` над функцией — **декоратор**: строка с `@`, которая стоит прямо над `def` и что-то делает с функцией. Здесь она регистрирует функцию в приложении: «на POST-запрос по пути `/predict` вызывай меня». Саму функцию вызывает FastAPI, а не вы.
- **uvicorn** — программа, которая запускает приложение FastAPI и держит его включённым: принимает запросы на порту и передаёт их вашим функциям. Команда `uvicorn service:app --port 8000` значит «возьми объект `app` из файла `service.py` и слушай порт 8000».

Сервис читает артефакт из урока «Модель как артефакт: файл, паспорт, контрольный набор»: `model.joblib` уже лежит в `models/churn/1.0/`, а паспорт `card.json` там сохранялся в текущую папку. Перед запуском переложите `card.json` рядом с моделью, в `models/churn/1.0/`. В паспорте нужны поля `features`, `threshold` и `version` — они там есть.

```python static
# uv add fastapi uvicorn scikit-learn pandas joblib
# файл service.py; запуск: uv run uvicorn service:app --port 8000
import json
from typing import Literal, Optional

import joblib
import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field

model = joblib.load("models/churn/1.0/model.joblib")            # загружается один раз при старте
card = json.load(open("models/churn/1.0/card.json", encoding="utf-8"))

class Guest(BaseModel):                                          # контракт запроса
    model_config = ConfigDict(strict=True)
    city: Literal["Казань", "Пермь", "Тюмень", "Уфа"]
    fav_category: Literal["кофе", "не кофе", "еда"]
    tenure_months: int = Field(ge=1, le=120)
    app: int = Field(ge=0, le=1)
    visits_90d: int = Field(ge=0)
    days_since_last: int = Field(ge=0, le=3650)
    avg_check: Optional[float] = Field(ge=50, le=3000)          # Optional — может быть null
    delivery_share: float = Field(ge=0, le=1)
    promo_used: int = Field(ge=0)
    complaints: int = Field(ge=0)

app = FastAPI(title="Отток гостей «Зерна»")

@app.post("/predict")
def predict(guest: Guest):
    row = pd.DataFrame([guest.model_dump()])[card["features"]]
    p = float(model.predict_proba(row)[0, 1])
    return {"proba": round(p, 3), "in_campaign": p >= card["threshold"], "model_version": card["version"]}
```

**Что здесь происходит:**

- `class Guest(BaseModel)` — описание запроса библиотекой **pydantic**: каждое поле с типом и ограничениями. `Field(ge=0)` — «больше или равно 0» (*greater or equal*), `le` — «меньше или равно». `Literal[...]` — только перечисленные значения. Это та же таблица контракта, только записанная кодом.
- `app = FastAPI(...)` — само приложение. `@app.post("/predict")` — декоратор: FastAPI будет вызывать `predict` на каждый POST-запрос по пути `/predict`.
- `guest: Guest` — FastAPI сам прочитает JSON, проверит его по `Guest` и при нарушении вернёт **422** со списком ошибок — функция `predict` даже не вызовется. Проверку руками писать не нужно.
- Модель загружается **один раз** при старте сервиса, а не на каждый запрос: загрузка файла — самая медленная часть.
- Ошибка внутри `predict` автоматически превращается в ответ **500**. В отличие от нашего ручного обработчика, текст ошибки клиент не увидит: придёт только `Internal Server Error`, а подробности останутся в журнале сервиса, в терминале, где он запущен.

Запустите сервис командой из комментария в начале файла. В терминале появится строка `Uvicorn running on http://127.0.0.1:8000` — сервис работает и ждёт запросов; остановить его — `Ctrl+C`. Не закрывая этот терминал, проверьте его из второго терминала или из Python. `requests.post(адрес, json=словарь)` отправляет словарь как JSON-тело POST-запроса — так же, как это сделает приложение:

```python static
import requests   # uv add requests
r = requests.post("http://127.0.0.1:8000/predict", json={
    "city": "Пермь", "fav_category": "кофе", "tenure_months": 12, "app": 0, "visits_90d": 4,
    "days_since_last": 8, "avg_check": 446, "delivery_share": 0.04, "promo_used": 1, "complaints": 0})
print(r.status_code, r.json())
```

А по адресу `http://127.0.0.1:8000/docs` FastAPI сам построит страницу документации: все поля, их ограничения и кнопку «попробовать». Её и отдают разработчикам приложения.

::: deep
Pydantic отличается от нашей ручной проверки в мелочах. Например, по умолчанию он **приводит** типы: строку `"12"` для поля `int` примет как число 12, а `true` — как 1. Чтобы запретить это, в модели включают строгий режим (`model_config = {"strict": True}`). Решите заранее, что для вашего сервиса правильнее, и запишите в документацию.
:::

## Тесты сервиса

Проверка входа — код, в котором легко ошибиться. Поэтому для неё пишут **тесты**: набор запросов с ожидаемым результатом. Их запускают после каждого изменения.

```python
def check_status(predict_one, cases):
    failed = []
    for name, payload, expected in cases:
        got = predict_one(payload)["status"]
        if got != expected:
            failed.append((name, expected, got))
    return failed

def toy_predict(p):                       # игрушечный сервис: требует только visits_90d ≥ 0
    v = p.get("visits_90d")
    if not isinstance(v, int) or v < 0:
        return {"status": 422}
    return {"status": 200}

cases = [
    ("нормальный", {"visits_90d": 3}, 200),
    ("отрицательные визиты", {"visits_90d": -1}, 422),
    ("визиты строкой", {"visits_90d": "3"}, 422),
    ("визиты True", {"visits_90d": True}, 422),
]
print(check_status(toy_predict, cases))
```

Тест «визиты True» не прошёл: `isinstance(True, int)` — та самая ловушка из раздела «Проверка входа» урока «Модель как сервис: запрос, проверка, ответ». Без теста её бы никто не заметил, пока приложение не прислало бы `true`. В рабочих проектах тесты пишут в отдельных файлах для **pytest** — функции с именами `test_...` и `assert` внутри; запуск — `uv run pytest`.

{{practice: tests, tests-write}}

## Практика

## task: batch | Пакет без падений | base

Готовая `predict_one` — в заготовке (полная версия: проверка + модель). В `batch_requests` — 50 запросов, среди которых есть плохие. Напишите `predict_batch(payloads)`, возвращающий DataFrame ответов в том же порядке, и примените: `res`. Сохраните `status_counts` — словарь `{код: число}` и `bad_fields` — Series: сколько раз каждое поле встречается в ошибках 422 (поле — часть строки ошибки до двоеточия), по убыванию.

### setup
```python
import random
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import LogisticRegression
_g = pd.read_csv("guests_churn.csv")
_X = _g.drop(columns=["guest_id", "churned", "card_blocked"])
_NUM = ["tenure_months", "app", "visits_90d", "days_since_last", "avg_check", "delivery_share", "promo_used", "complaints"]
_pre = ColumnTransformer([("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), _NUM),
                          ("cat", OneHotEncoder(handle_unknown="ignore"), ["city", "fav_category"])])
model = Pipeline([("prep", _pre), ("model", LogisticRegression(max_iter=2000))]).fit(_X, _g["churned"])
CARD = {"version": "1.0", "features": list(_X.columns), "threshold": 1 / 3}
def validate(p):
    e = [f"{f}: обязательное поле" for f in CARD["features"] if f not in p]
    if "visits_90d" in p and not (type(p["visits_90d"]) is int and p["visits_90d"] >= 0):
        e.append("visits_90d: ожидается целое ≥ 0")
    if "delivery_share" in p and not (type(p["delivery_share"]) in (int, float) and 0 <= p["delivery_share"] <= 1):
        e.append("delivery_share: ожидается доля 0–1")
    return e
def predict_one(payload):
    errors = validate(payload)
    if errors:
        return {"status": 422, "errors": errors}
    try:
        p = float(model.predict_proba(pd.DataFrame([payload])[CARD["features"]])[0, 1])
    except Exception as e:
        return {"status": 500, "errors": [f"{type(e).__name__}: {e}"]}
    return {"status": 200, "proba": round(p, 3), "in_campaign": p >= CARD["threshold"], "model_version": "1.0"}
_rnd = random.Random(7)
batch_requests = []
for _r in _X.head(50).to_dict("records"):
    _r = {k: (None if isinstance(v, float) and v != v else v) for k, v in _r.items()}
    for k in ["tenure_months", "app", "visits_90d", "days_since_last", "promo_used", "complaints"]:
        _r[k] = int(_r[k])
    _u = _rnd.random()
    if _u < 0.12:
        _r["delivery_share"] = round(_r["delivery_share"] * 100, 1) + 1
    elif _u < 0.2:
        _r["visits_90d"] = -1
    elif _u < 0.24:
        _r.pop("city")
    batch_requests.append(_r)
```

### starter
```python
import pandas as pd

def predict_batch(payloads):
    ...

res = predict_batch(batch_requests)

```

### check
```python
import pandas as _pd
f, po, rq = need('predict_batch'), need('predict_one'), need('batch_requests')
w = _pd.DataFrame([po(p) for p in rq])
r = need('res', _pd.DataFrame)
def _check_answers(actual, expected):
    assert isinstance(actual, _pd.DataFrame) and set(expected.columns) <= set(actual.columns), 'predict_batch возвращает DataFrame со всеми полями ответов predict_one.'
    try:
        _pd.testing.assert_frame_equal(actual.loc[:, expected.columns].reset_index(drop=True), expected.reset_index(drop=True), check_dtype=False, rtol=0, atol=1e-9)
    except AssertionError:
        raise AssertionError('res — полные ответы predict_one в порядке входных запросов: проверьте status, proba, in_campaign, model_version и errors. Индекс таблицы может быть своим.')
_check_answers(r, w)
_other_requests = rq[::9][::-1]
_check_answers(f(_other_requests), _pd.DataFrame([po(p) for p in _other_requests]))
sc = {int(k): int(v) for k, v in need('status_counts', dict).items()}
assert sc == {int(k): int(v) for k, v in w['status'].value_counts().items()}, f'status_counts = {sc}.'
errs = [e.split(':')[0] for es in w.loc[w['status'] == 422, 'errors'] for e in es]
wb = _pd.Series(errs).value_counts()
b = need('bad_fields', _pd.Series)
assert dict(b) == dict(wb), f'bad_fields:\n{b}\nа нужно\n{wb}'
assert list(b.values) == sorted(b.values, reverse=True), 'bad_fields — по убыванию.'
```

### hint
`predict_batch` — одна строка: список ответов → `pd.DataFrame(...)`. Коды: `res["status"].value_counts()` → `.to_dict()`.

### hint
Поля из ошибок: пройдите по спискам `errors` у строк со статусом 422 и возьмите `e.split(":")[0]` у каждой строки ошибки. Затем `pd.Series(список).value_counts()`.

### hint
```python
fields = [e.split(":")[0] for errs in res.loc[res["status"] == 422, "errors"] for e in errs]
bad_fields = pd.Series(fields).value_counts()
```

### solution
```python
import pandas as pd

def predict_batch(payloads):
    return pd.DataFrame([predict_one(p) for p in payloads])

res = predict_batch(batch_requests)
status_counts = {int(k): int(v) for k, v in res["status"].value_counts().items()}
fields = [e.split(":")[0] for errs in res.loc[res["status"] == 422, "errors"] for e in errs]
bad_fields = pd.Series(fields).value_counts()
print(status_counts)
print(bad_fields)
```

### explain
Из 50 запросов 15 плохих — почти каждый третий, но остальные получили нормальные ответы — пакет не упал. А разбивка ошибок по полям сразу показывает, где у клиента проблема: чаще всего ломается `delivery_share` — похоже на проценты вместо доли. Это и есть ценность понятных сообщений об ошибках: без них в журнале было бы «что-то не так в 10 запросах».

## task: tail | Хвост в цифрах | warmup

В заготовке `times` — время ответа сервиса на 20 запросов в миллисекундах. Требование к сервису: «p95 не больше 100 мс». Посчитайте `p50`, `p95` (через `np.percentile`), `mean_ms` — среднее, `slow` — сколько запросов дольше 50 мс, и `meets` — выполнено ли требование (обычный `bool`).

### setup
```python
times = [8, 9, 7, 8, 10, 9, 8, 7, 9, 8, 11, 8, 9, 7, 8, 95, 9, 8, 120, 8]
```

### starter
```python
import numpy as np

p50 = ...
```

### check
```python
import numpy as _np
t = need('times')
assert close(need('p50'), _np.percentile(t, 50)), f'p50 = {need("p50")}: медиана — np.percentile(times, 50).'
assert close(need('p95'), _np.percentile(t, 95)), f'p95 = {need("p95")}: np.percentile(times, 95), без округления.'
assert close(need('mean_ms'), _np.mean(t)), f'mean_ms = {need("mean_ms")}: np.mean(times).'
assert int(need('slow')) == 2, f'slow = {need("slow")}: сколько чисел в times больше 50.'
m = need('meets')
assert type(m) is bool, f'meets = {m!r}: нужен обычный bool — оберните сравнение в bool(...).'
assert m is True, 'meets: p95 ≤ 100?'
```

### hint
`np.percentile(times, 50)` и `np.percentile(times, 95)`; среднее — `np.mean(times)`. Медленные: `sum(t > 50 for t in times)`.

### hint
Сравнение с числом numpy даёт `np.bool_`. Для обычного `bool`: `meets = bool(p95 <= 100)`.

### solution
```python
import numpy as np

p50 = np.percentile(times, 50)
p95 = np.percentile(times, 95)
mean_ms = np.mean(times)
slow = sum(t > 50 for t in times)
meets = bool(p95 <= 100)
print(p50, p95, mean_ms, slow, meets)
```

### explain
Медиана — 8 мс, а среднее — 18.3 мс: всего два медленных запроса (95 и 120 мс) больше чем вдвое подняли среднее, хотя 18 из 20 запросов завершились примерно за 8 мс. p95 = 96.25 мс: требование выполнено, но с запасом меньше 4 мс. Ещё один запрос дольше 100 мс среди двадцати — и p95 перевалит за 100. Медиана описывает обычный запрос, а p95 помогает следить за временем ответа в хвосте распределения.

## task: latency | Время ответа | plus

Модель `model` и таблица `X` — в заготовке. Замерьте время `model.predict_proba` на одной строке для первых 200 гостей (по одному вызову на гостя) и время одного вызова на всех 200 сразу. Сохраните `times` — список из 200 времён в миллисекундах, `p50`, `p95` (миллисекунды, `np.percentile`), `mean_ms` — среднее, `batch_per_row` — время пакета, делённое на 200, и `speedup` — во сколько раз пакет быстрее на строку (`p50 / batch_per_row`).

### setup
```python
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import LogisticRegression
_g = pd.read_csv("guests_churn.csv")
X = _g.drop(columns=["guest_id", "churned", "card_blocked"])
_NUM = ["tenure_months", "app", "visits_90d", "days_since_last", "avg_check", "delivery_share", "promo_used", "complaints"]
_pre = ColumnTransformer([("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), _NUM),
                          ("cat", OneHotEncoder(handle_unknown="ignore"), ["city", "fav_category"])])
model = Pipeline([("prep", _pre), ("model", LogisticRegression(max_iter=2000))]).fit(X, _g["churned"])
```

### starter
```python
import time
import numpy as np

times = []

```

### check
```python
import numpy as _np
t = need('times', list)
assert len(t) == 200 and all(x > 0 for x in t), 'times — 200 положительных времён в миллисекундах (по одному на гостя).'
assert max(t) < 5000, 'Похоже, время в секундах×1000×1000 или накоплено: каждое — (perf_counter() после − до) × 1000.'
assert close(need('p50'), _np.percentile(t, 50), 1e-6) and close(need('p95'), _np.percentile(t, 95), 1e-6), 'p50, p95 — np.percentile(times, 50) и 95.'
assert close(need('mean_ms'), _np.mean(t), 1e-6), 'mean_ms — np.mean(times).'
assert need('p95') >= need('p50'), 'p95 не может быть меньше p50.'
assert need('batch_per_row') > 0 and close(need('speedup'), need('p50') / need('batch_per_row'), 1e-6), 'speedup = p50 / batch_per_row.'
assert need('speedup') > 3, f'speedup = {need("speedup")}: пакет должен быть заметно быстрее. Проверьте, что пакет — один вызов на X.head(200).'
```

### hint
Шаблон замера: `t0 = time.perf_counter()` → действие → `(time.perf_counter() - t0) * 1000`. Одна строка таблицы как таблица — `X.iloc[[i]]` (двойные скобки!).

### hint
В цикле по `i in range(200)` замеряйте и добавляйте в `times`. Пакет — один замер вокруг `model.predict_proba(X.head(200))`.

### hint
`p50, p95 = np.percentile(times, 50), np.percentile(times, 95)`; `batch_per_row = batch_ms / 200`; `speedup = p50 / batch_per_row`.

### solution
```python
import time
import numpy as np

times = []
for i in range(200):
    row = X.iloc[[i]]
    t0 = time.perf_counter()
    model.predict_proba(row)
    times.append((time.perf_counter() - t0) * 1000)

t0 = time.perf_counter()
model.predict_proba(X.head(200))
batch_ms = (time.perf_counter() - t0) * 1000

p50, p95 = np.percentile(times, 50), np.percentile(times, 95)
mean_ms = np.mean(times)
batch_per_row = batch_ms / 200
speedup = p50 / batch_per_row
print(f"p50 {p50:.2f} мс, p95 {p95:.2f} мс, среднее {mean_ms:.2f} мс, пакет {batch_per_row:.4f} мс/строку, ×{speedup:.0f}")
```

### explain
Числа зависят от компьютера и меняются от запуска к запуску — это нормально для замеров времени. Устойчивы соотношения: p95 выше p50, а пакет быстрее одиночных вызовов в десятки-сотни раз. Среднее и медиана у вас, скорее всего, почти равны: в браузере на свободной машине хвост короткий. Длинный хвост, о котором говорит заметка «Почему процентили, а не среднее», появляется под нагрузкой — когда сервис обрабатывает много запросов одновременно и они ждут друг друга. Типичная ошибка — `X.iloc[i]` с одинарными скобками: получится Series, а не таблица из одной строки, и модель откажется её принимать.

## task: tests | Найти дыру в проверке | plus

В редактор уже загружены `validate_v0`, пример корректного запроса `GOOD` и список `cases`. Каждый случай состоит из названия, запроса и ожидаемого статуса. Если функция вернула список ошибок, статус равен 422, если список пуст — 200.

1. Запустите первые строки заготовки и сравните ожидаемый и фактический статусы одного запроса. Затем проверьте все случаи и сохраните в `failed` названия расхождений в порядке `cases`.
2. Напишите `validate_v1(p)`, которая возвращает список ошибок. Проверьте поля по тому же контракту, что в уроке «Модель как сервис». Все ключи обязательны. Допустимые города (`city`) — Казань, Пермь, Тюмень и Уфа, категории (`fav_category`) — «кофе», «не кофе» и «еда». Стаж — целое от 1 до 120 месяцев, `app` — целое 0 или 1, `days_since_last` — целое от 0 до 3650. Визиты, акции и жалобы — целые от нуля. Доля доставки лежит в пределах 0–1, чек — 50–3000 ₽ или `None`. Границы включены. Числовые поля принимают числа JSON. Строка с цифрами или логическое значение в таком поле дают ошибку.
3. Повторите тот же набор запросов с новой функцией. Сохраните названия оставшихся расхождений в `failed_v1`. У исправленной функции список будет пуст.

### setup
```python
GOOD = {"city": "Пермь", "tenure_months": 12, "app": 0, "visits_90d": 4, "days_since_last": 8,
        "avg_check": 446, "delivery_share": 0.04, "fav_category": "кофе", "promo_used": 1, "complaints": 0}
def validate_v0(p):
    errors = []
    for f in GOOD:
        if f not in p:
            errors.append(f"{f}: обязательное поле")
    for f in ["tenure_months", "app", "visits_90d", "days_since_last", "promo_used", "complaints"]:
        if f in p and (not isinstance(p[f], int) or p[f] < 0):
            errors.append(f"{f}: ожидается целое ≥ 0")
    if "delivery_share" in p and not 0 <= p["delivery_share"] <= 100:
        errors.append("delivery_share: ожидается доля")
    if "avg_check" in p and p["avg_check"] is not None and p["avg_check"] < 50:
        errors.append("avg_check: слишком мал")
    return errors
cases = [
    ("норма", GOOD, 200),
    ("чек не указан", dict(GOOD, avg_check=None), 200),
    ("визиты −1", dict(GOOD, visits_90d=-1), 422),
    ("нет города", {k: v for k, v in GOOD.items() if k != "city"}, 422),
    ("app = True", dict(GOOD, app=True), 422),
    ("доставка в процентах", dict(GOOD, delivery_share=40), 422),
    ("чек в копейках", dict(GOOD, avg_check=44600), 422),
    ("доля доставки 1.0", dict(GOOD, delivery_share=1.0), 200),
    ("стаж 0 месяцев", dict(GOOD, tenure_months=0), 422),
]
```

### starter
```python
def status_of(validate, payload):
    return 422 if validate(payload) else 200

name, payload, expected = cases[0]
print(name, payload, expected, status_of(validate_v0, payload))

failed = ...

def validate_v1(p):
    ...

failed_v1 = [name for name, p, exp in cases if status_of(validate_v1, p) != exp]
print(failed, failed_v1)
```

### check
```python
v0, cs = need('validate_v0'), need('cases')
st = lambda v, p: 422 if v(p) else 200
w = [n for n, p, e in cs if st(v0, p) != e]
assert need('failed', list) == w, f'failed = {need("failed")}, а нужно {w}.'
v1 = need('validate_v1')
for _name, _payload, _expected in cs:
    _actual = st(v1, _payload)
    assert _actual == _expected, f'validate_v1, случай «{_name}»: получен статус {_actual}, ожидается {_expected}. Откройте этот запрос в cases.'
assert need('failed_v1', list) == [], 'failed_v1 должен быть пустым.'
G = need('GOOD')
for _field, _value, _status in [
    ('tenure_months', 120, 200), ('tenure_months', 121, 422),
    ('days_since_last', 3650, 200), ('days_since_last', 3651, 422),
    ('avg_check', 50, 200), ('avg_check', 3000, 200), ('avg_check', '300', 422),
    ('delivery_share', 0, 200), ('delivery_share', True, 422),
    ('complaints', True, 422), ('app', 5, 422),
    ('city', 'Уфа', 200), ('city', 'Омск', 422),
    ('fav_category', 'не кофе', 200), ('fav_category', 'пицца', 422),
]:
    try:
        _actual = st(v1, dict(G, **{_field: _value}))
    except (TypeError, ValueError):
        raise AssertionError(f'{_field}={_value!r}: проверьте тип до сравнения с границами и верните список ошибок.')
    assert _actual == _status, f'{_field}={_value!r}: получен статус {_actual}, ожидается {_status}. Сверьте тип и допустимые значения в условии.'
```

### hint
Сначала `failed` — то же списковое выражение, что для `failed_v1`, только с `validate_v0`. Посмотрите на список: каждая не прошедшая строка подсказывает, какую проверку исправить.

### hint
Сравните случаи из `failed` с таблицей контракта (раздел «Проверка входа» урока «Модель как сервис: запрос, проверка, ответ»): у каких полей границы в `validate_v0` другие или их нет вовсе? И что будет с `isinstance(True, int)`?

### hint
Четыре дыры: `bool` проходит как `int`; доля доставки проверяется до 100, а не до 1; у чека нет верхней границы; у стажа и `app` нет своих диапазонов (стаж от 1, `app` — 0 или 1). Для новой функции понадобятся `isinstance(p[f], bool)` как отдельное условие ошибки, `0 <= ... <= 1`, `50 <= чек <= 3000`, словарь нижних/верхних границ для целых полей.

### solution
```python
def status_of(validate, payload):
    return 422 if validate(payload) else 200

failed = [name for name, p, exp in cases if status_of(validate_v0, p) != exp]

RANGES = {"tenure_months": (1, 120), "app": (0, 1), "visits_90d": (0, None),
          "days_since_last": (0, 3650), "promo_used": (0, None), "complaints": (0, None)}

def validate_v1(p):
    errors = []
    for f in GOOD:
        if f not in p:
            errors.append(f"{f}: обязательное поле")
    for field, allowed in [('city', ('Казань', 'Пермь', 'Тюмень', 'Уфа')),
                           ('fav_category', ('кофе', 'не кофе', 'еда'))]:
        if field in p and p[field] not in allowed:
            errors.append(f"{field}: неизвестное значение")
    for f, (lo, hi) in RANGES.items():
        if f not in p:
            continue
        v = p[f]
        if not isinstance(v, int) or isinstance(v, bool):
            errors.append(f"{f}: ожидается целое число")
        elif v < lo or (hi is not None and v > hi):
            errors.append(f"{f}: вне диапазона")
    if "delivery_share" in p and (type(p["delivery_share"]) not in (int, float) or not 0 <= p["delivery_share"] <= 1):
        errors.append("delivery_share: ожидается доля 0–1")
    if "avg_check" in p and p["avg_check"] is not None and (type(p["avg_check"]) not in (int, float) or not 50 <= p["avg_check"] <= 3000):
        errors.append("avg_check: ожидается 50–3000")
    return errors

failed_v1 = [name for name, p, exp in cases if status_of(validate_v1, p) != exp]
print(failed, failed_v1)
```

### explain
Четыре из девяти случаев прошли «не туда», и каждый — реальный инцидент в будущем: `True` вместо 0/1, проценты вместо доли, копейки вместо рублей, новичок со стажем 0. Тесты стоят пять минут, а находят такое до выкладки. Хорошая привычка: каждый раз, когда в работе находится новая поломка, добавлять её в `cases` — чтобы она не вернулась.

## task: tests-write | Тесты, которые ловят ошибки | base

В заготовке — исправленная проверка `predict_ok` и две версии с ошибками, которые однажды попадали в работу: в `predict_bug_bool` поле `app` принимает `True`, в `predict_bug_share` доля доставки проверяется до 100, а не до 1. Все три возвращают словарь `{"status": ...}`. Функция `check_status` — из раздела «Тесты сервиса», запрос `GOOD` — нормальный гость.

Составьте список `cases` из кортежей `(название, запрос, ожидаемый статус)` — не меньше трёх случаев. Требования: на `predict_ok` все случаи проходят (`check_status(predict_ok, cases) == []`), а каждая версия с ошибкой проваливает хотя бы один случай.

### setup
```python
GOOD = {"city": "Пермь", "tenure_months": 12, "app": 0, "visits_90d": 4, "days_since_last": 8,
        "avg_check": 446, "delivery_share": 0.04, "fav_category": "кофе", "promo_used": 1, "complaints": 0}
def check_status(predict_one, cases):
    failed = []
    for name, payload, expected in cases:
        got = predict_one(payload)["status"]
        if got != expected:
            failed.append((name, expected, got))
    return failed
def _make(app_ok, share_hi):
    def predict(p):
        errors = [f for f in GOOD if f not in p]
        for f in ["tenure_months", "app", "visits_90d", "days_since_last", "promo_used", "complaints"]:
            if f in p and not app_ok(p[f]):
                errors.append(f)
        if "app" in p and app_ok(p["app"]) and p["app"] not in (0, 1):
            errors.append("app")
        if "delivery_share" in p and not (isinstance(p["delivery_share"], (int, float)) and 0 <= p["delivery_share"] <= share_hi):
            errors.append("delivery_share")
        return {"status": 422 if errors else 200}
    return predict
_strict = lambda v: isinstance(v, int) and not isinstance(v, bool) and v >= 0
_loose = lambda v: isinstance(v, int) and v >= 0
predict_ok = _make(_strict, 1)
predict_bug_bool = _make(_loose, 1)
predict_bug_share = _make(_strict, 100)
```

### starter
```python
cases = [
    ("норма", GOOD, 200),
    # добавьте случаи, на которых ошибаются версии с багами
]

print(check_status(predict_ok, cases))
print(check_status(predict_bug_bool, cases))
print(check_status(predict_bug_share, cases))
```

### check
```python
cs = need('cases', list)
assert len(cs) >= 3, f'В cases {len(cs)} случаев, нужно не меньше трёх.'
assert all(isinstance(c, tuple) and len(c) == 3 for c in cs), 'Каждый случай — кортеж (название, запрос, ожидаемый статус).'
cst, ok, bb, bs = need('check_status'), need('predict_ok'), need('predict_bug_bool'), need('predict_bug_share')
bad = cst(ok, cs)
assert bad == [], f'На исправленной проверке не прошли: {bad}. Ожидаемый статус должен быть верным: 422 для плохого запроса, 200 для хорошего.'
assert cst(bb, cs), 'Ни один случай не ловит predict_bug_bool: добавьте запрос, где app (или другое целое поле) равно True, с ожиданием 422.'
assert cst(bs, cs), 'Ни один случай не ловит predict_bug_share: добавьте запрос с долей доставки больше 1 (например, 40 — проценты), с ожиданием 422.'
```

### hint
Тест ловит ошибку, если на нём версия с багом отвечает не так, как правильная. Для бага с `True` нужен запрос, где `app=True`; правильная проверка ответит 422, а версия с багом — 200.

### hint
Запрос на основе нормального: `dict(GOOD, app=True)` и `dict(GOOD, delivery_share=40)` — оба с ожиданием 422.

### solution
```python
cases = [
    ("норма", GOOD, 200),
    ("app = True", dict(GOOD, app=True), 422),
    ("доставка в процентах", dict(GOOD, delivery_share=40), 422),
    ("доля доставки 1.0", dict(GOOD, delivery_share=1.0), 200),
]

print(check_status(predict_ok, cases))
print(check_status(predict_bug_bool, cases))
print(check_status(predict_bug_share, cases))
```

### explain
Правильная проверка проходит все случаи, а каждая версия с багом проваливает свой: `predict_bug_bool` отвечает 200 на `app=True`, `predict_bug_share` — 200 на долю 40. Случай «доля 1.0 → 200» полезен в другую сторону: он ловит слишком строгую проверку, например `< 1` вместо `<= 1`. Хороший набор тестов проверяет и плохие запросы, и граничные хорошие. Так и пополняют `cases` в работе: нашли поломку — добавили запрос, на котором она видна.
