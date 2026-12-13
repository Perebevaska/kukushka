---
title: "Прогноз: ориентиры, горизонт и метрики"
files: [app_orders.csv]
lead: "Прежде чем хвалить модель, сравните её с простыми прогнозами вроде «как неделю назад» — у рядов они бывают пугающе сильными. Разбираемся с метриками прогноза, с тем, почему MAPE ломается на нулях, и с горизонтом: прогноз на час вперёд и на завтра — разные задачи с разными признаками."
recap:
  - "Наивные прогнозы: «как час назад», «как вчера в этот час», «как неделю назад», «среднее за этот час в 4 прошлые недели». Модель должна их обгонять."
  - "MAE — средняя ошибка в штуках, RMSE — сильнее штрафует большие промахи, WAPE = сумма |ошибок| / сумма факта — доля, определённая при положительной сумме фактов."
  - "MAPE (средняя ошибка в процентах по строкам) делит на факт и взрывается при нулевых значениях — для рядов с нулями не годится."
  - "Без задержки факта лаг 1 подходит для прогноза следующего часа. Для одного выпуска на все сутки общий минимум — 24 при выпуске в полночь и 28 при выпуске в 20:00."
  - "Для выпуска на завтра создайте 24 целевые метки, проверьте заполненность признаков при пустом y и сохраните прогнозы до получения фактов."
  - "Хороший наивный прогноз полезно добавить в модель признаком — модель будет его уточнять."
---

## Наивные прогнозы

У временного ряда есть естественные «глупые» прогнозы, и с ними обязательно сравнивают любую модель:

- **как час назад** — `s.shift(1)`;
- **как вчера в этот час** — `s.shift(24)`;
- **как неделю назад в этот час** — `s.shift(168)`;
- **среднее за этот час в 4 прошлые недели** — сглаживает случайности одной недели.

В этом сравнении прогноз обновляется **каждый час** сразу после закрытия предыдущего. Например, в 12:00 итог за 11:00–12:00 уже доступен, и `shift(1)` годится для часа с меткой 12:00. Для одного вечернего выпуска на все завтрашние часы такого обновления нет. Сравнивайте модели с ориентиром, который можно построить при том же расписании выпусков.

```python
import numpy as np
import pandas as pd

s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s.loc[:"2026-07-31"]
test = s["2026-07-01":]

def rmse(pred):
    return float(np.sqrt(((test - pred[test.index]) ** 2).mean()))

naive = {
    "час назад": s.shift(1),
    "вчера": s.shift(24),
    "неделю назад": s.shift(168),
    "среднее за 4 недели": pd.concat([s.shift(168 * k) for k in range(1, 5)], axis=1).mean(axis=1),
}
for name, pred in naive.items():
    print(f"{name:>20}: RMSE {rmse(pred):.2f}")
```

**Что здесь происходит:**

- `test = s["2026-07-01":]` — июльская валидация. Август оставляем для финального проекта.
- Каждый наивный прогноз — это просто сдвинутый ряд: в строке «12:00 18 июля» у `s.shift(168)` стоит значение «12:00 11 июля».
- `pred[test.index]` — берём прогнозы только для часов теста.
- `pd.concat([...], axis=1).mean(axis=1)` — четыре сдвинутых ряда ставим рядом столбцами и усредняем по строке: среднее «этого часа» за 4 прошлые недели. В июле все четыре значения доступны. На старте `mean` пропускает отсутствующие значения: если известны 0, 8 и 4, а ещё одна неделя отсутствует, резервное среднее трёх измерений равно 4. Ноль участвует в расчёте. При требовании четырёх измерений строгий ориентир для такого часа отсутствует.

Для субботы 18 июля в 12:00 факт составил 14 заказов. В таблице одна колонка описывает этот час, другая — все часы июльской проверки.

| Способ | Прогноз на этот час, заказов | RMSE за июль, заказов в час |
|---|---:|---:|
| Час назад | 19 | 5,57 |
| Вчера в тот же час | 10 | 5,73 |
| Неделю назад | 14 | 5,30 |
| Среднее четырёх прошлых недель | 19 | 4,24 |

В выбранный час недельный лаг попал точно. По всему июлю среднее четырёх недель даёт меньшую ошибку. Поэтому ориентир выбирают по всему заранее выделенному периоду.

::: quiz
Представьте другой сервис с одинаковым горизонтом и одними часами проверки. У бустинга RMSE 3,41 заказа в час, у простого недельного среднего — 3,46. Какой вывод разумен?

- [x] Оценить, оправдывает ли небольшое снижение RMSE усложнение прогноза
  > Без сравнения с наивным прогнозом 3,41 выглядело бы как успех модели, хотя основную работу делает сезонность.
- [ ] Выбрать бустинг, поскольку любое снижение RMSE оправдывает усложнение
  > Разница меньше десятой доли заказа: стоит ли модель своей сложности, видно только рядом с простым ориентиром.
- [ ] Исключить недельное среднее, поскольку оно использует будущий спрос
  > «Среднее за 4 прошлые недели» строится из сдвигов на 168 часов и больше — только из прошлого, это законный прогноз.
- [ ] Пересчитать обе RMSE, поскольку близость значений указывает на ошибку
  > У рядов с сильной сезонностью это обычная картина: «как обычно в это время» уже хороший прогноз.
:::

{{practice: naive, mean4w}}

## Какой метрикой мерить

- **MAE** — средняя абсолютная ошибка, в заказах: «в среднем ошибаемся на 3 заказа в час». Понятна бизнесу.
- **RMSE** — корень из среднего квадрата ошибки. Сильнее наказывает большие промахи, поэтому всегда ≥ MAE. Удобна, когда один большой промах хуже нескольких маленьких (не хватило рук в пик).
- **MAPE** — средняя ошибка в процентах по каждой строке: $\dfrac{|\text{факт} - \text{прогноз}|}{\text{факт}}$. Кажется понятной, но ночью заказов 0 или 1 — и деление на ноль или на единицу превращает ошибку в бесконечность или в 300 %.
- **WAPE** — сумма абсолютных ошибок, делённая на сумму факта: $\dfrac{\sum |\text{факт} - \text{прогноз}|}{\sum \text{факт}}$. Нулевые часы остаются в числителе. Долю умножают на 100 для перевода в проценты. При фактах [0, 0] и прогнозе [1, 2] знаменатель равен нулю: WAPE неопределена, MAE равна 1,5 заказа в час.

```python
import numpy as np
import pandas as pd

s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s.loc[:"2026-07-31"]
test = s["2026-07-01":]
pred = s.shift(168)[test.index]
err = test - pred
print("MAE: ", round(float(err.abs().mean()), 2))
print("RMSE:", round(float(np.sqrt((err ** 2).mean())), 2))
print("WAPE:", round(float(err.abs().sum() / test.sum()), 3))
print("часов с нулём в тесте:", int((test == 0).sum()))
```

Посчитаем метрики руками на трёх часах. Факт по порядку — 10, 0 и 20, прогноз — 12, 1 и 18. Ошибки равны −2, −1 и +2.

- MAE = (2 + 1 + 2) / 3 ≈ **1.67** заказа;
- RMSE $= \sqrt{(4 + 1 + 4) / 3} = \sqrt{3} \approx$ **1.73** — чуть больше MAE, потому что крупные ошибки весят больше;
- MAPE = (2/10 + 1/0 + 2/20) / 3 — **не считается**: во втором часу деление на ноль;
- WAPE = (2 + 1 + 2) / (10 + 0 + 20) = 5 / 30 ≈ **0.17**.

::: figure ts-metrics-toy
Те же три часа таблицей: одни и те же ошибки сводятся в число четырьмя способами. MAPE ломается на часе с нулём заказов, WAPE делит сумму ошибок на положительную сумму факта 30.
:::

**Что здесь происходит в коде:**

- `err = test - pred` — ошибка по каждому часу (Series).
- `err.abs().mean()` — MAE; `np.sqrt((err ** 2).mean())` — RMSE; `err.abs().sum() / test.sum()` — WAPE.

В тесте есть часы с нулём заказов — на них MAPE не посчитать вовсе. WAPE около 0,376: наивный прогноз «как неделю назад» в сумме ошибается на 37,6 % суммарного числа заказов.

::: predict
```python static
import numpy as np
fact = np.array([10, 0, 20])
pred = np.array([12, 1, 18])
print(round(float(np.abs(fact - pred).sum() / fact.sum()), 2))
```

- `0.20`
- [x] `0.17`
- `inf`

Почему: сумма ошибок 2 + 1 + 2 = 5, сумма факта 30, WAPE = 5 / 30 ≈ 0.17. MAPE для второй строки делил бы на ноль.
:::

::: quiz
Почему MAPE плохо подходит для часовых заказов, где ночью бывают нули?

- [x] При нулевом факте процент ошибки не определён из-за деления на ноль
  > WAPE делит сумму ошибок на сумму фактов, и маленькие часы не раздувают её.
- [ ] При нулевом факте вклад часа в средний процент автоматически равен нулю
  > Час с нулевым фактом даёт деление на ноль, даже если прогноз тоже равен нулю.
- [ ] Ошибки возводятся в квадрат, поэтому ночные заказы получают больший вес
  > Квадраты используются в RMSE. В MAPE большой процент может дать даже ошибка на два заказа, если факт равен одному.
- [ ] Ошибки усредняются со знаком, поэтому недобор и избыток гасят друг друга
  > В MAPE берут модуль ошибки, поэтому промахи в любую сторону увеличивают числитель.
:::

::: warn Типичные ошибки
- **Сравнивать метрики на разных периодах.** Вычисляйте их для модели и ориентира на одних часах и с одинаковым горизонтом. Так изменение состава выборки не повлияет на сравнение.
- **MAPE на ряду с нулями.** Деление на ноль даёт `inf`, а ночной час с одним заказом раздувает среднее. Для таких рядов считают MAE. Если за рассматриваемый период суммарный спрос положителен, можно рассчитать и WAPE.
- **Одна метрика без знака ошибки.** MAE и RMSE не говорят, в какую сторону ошибается модель. Средняя ошибка со знаком `(факт − прогноз).mean()` показывает систематический недопрогноз (задача «Систематический недопрогноз»).
:::

{{practice: metrics, wape, bias, by-hour-error}}

## Горизонт прогноза

Для прогноза **на следующий час** обновляйте данные раз в час. При выпуске в 12:00 можно взять лаг 1 для интервала 12:00–13:00, если итог за 11:00–12:00 уже пришёл. Для прогноза **на все сутки одним выпуском** выберите признаки, доступные даже для последней строки. В полночь последний известный факт имеет метку 23:00 предыдущего дня. Самая дальняя цель — 23:00 начавшегося дня. Между этими метками 24 часа, поэтому для всей партии годятся лаги от 24. Для 00:00 лаг 1 доступен, а для остальных 23 часов он указывает на неизвестный факт. При выпуске накануне в 20:00 доступной истории ещё меньше.

::: figure ts-horizon
Прогноз «на завтра» с решением в 20:00. Для 23:00 завтра лаг 24 указывает на 23:00 сегодня — этого часа в момент решения ещё нет; лаг 48 указывает на вчера — он законен.
:::

::: tip Аналогия
Горизонт — как разница между «долить молоко в питчер сейчас» и «вечером заказать молоко на завтра у поставщика». Для питчера бариста смотрит на очередь у стойки — самые свежие данные; для заказа на завтра завтрашней очереди ещё не видно, и опираться приходится на сегодняшние продажи и тот же день прошлой недели. Только бариста и так знает, когда принимает решение, а для модели момент прогноза надо записать явно — иначе лаг «из будущего» незаметно попадёт в признаки.
:::

```python
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s.loc[:"2026-07-31"]

def make(s, lags, roll_shift):
    df = pd.DataFrame({"y": s})
    df["hour"] = df.index.hour
    df["dow"] = df.index.dayofweek
    df["weekend"] = (df["dow"] >= 5).astype(int)
    for k in lags:
        df[f"lag_{k}"] = s.shift(k)
    df["roll"] = s.shift(roll_shift).rolling(24).mean()
    df["mean4w"] = pd.concat([s.shift(168 * k) for k in range(1, 5)], axis=1).mean(axis=1)
    return df.dropna(subset=df.columns.drop("y"))

for name, lags, roll_shift in [("на час вперёд", (1, 24, 168), 1), ("на завтра", (24, 48, 168), 24)]:
    df = make(s, lags, roll_shift).dropna(subset=["y"])
    train = df.index < "2026-07-01"
    X, y = df.drop(columns="y"), df["y"]
    p = LinearRegression().fit(X[train], y[train]).predict(X[~train])
    print(f"{name}: RMSE {np.sqrt(((y[~train] - p) ** 2).mean()):.2f}")
```

**Что здесь происходит:**

- `make(s, lags, roll_shift)` строит таблицу признаков под нужный горизонт: набор лагов и сдвиг скользящего среднего — параметры.
- Для горизонта «на час» — лаги 1, 24, 168 и среднее за сутки, сдвинутое на 1 час. Для горизонта «на завтра» — лаги не короче 24 часов (24, 48, 168) и среднее, сдвинутое на 24 часа: в момент прогноза (полночь) завтрашних часов ещё нет. В этом разделе и в задачах урока отсечка — полночь, поэтому лаг 24 законен.
- `mean4w` — недельный ориентир как признак модели. Его можно вычислить заранее, если все используемые метки уже доступны.
- Внутри `make` отбор идёт по столбцам признаков. Если дописать в часовую сетку будущее с пустым `y`, строки с полными признаками останутся. Для обучения и исторического сравнения RMSE дополнительно нужны известные `y`, поэтому их проверяем в вызывающем коде. При настоящем выпуске в `fit` передают только строки с фактами, опубликованными к этому моменту.

На июльской валидации эта линейная модель даёт примерно 3,95 заказа в час при прогнозе на час и 4,13 при выпуске в полночь на завтра. Для второго горизонта часть свежих фактов ещё недоступна.

::: deep Рекурсивный прогноз
Ещё один способ прогнозировать на много шагов: обучить модель на час вперёд и применять её по очереди — спрогнозировали 00:00, подставили прогноз как «лаг 1» для 01:00 и так далее. Это **рекурсивный** прогноз; ошибки в нём накапливаются. Подход из примера выше — отдельная модель с подходящими лагами — называется **прямым**.
:::

{{practice: p-horizon, horizon-gap, leak-horizon}}

## Разберём вместе: один выпуск на 24 часа

План на 1 августа выпускаем **31 июля в 20:00**. Метка строки — начало часового интервала. В 20:00 закрывается интервал 19:00–20:00, и его факт сразу доступен под меткой 19:00. Интервал 20:00–21:00 только начался.

| Целевая метка | От выпуска в 20:00 до начала часа | От последней доступной метки 19:00 до цели |
|---|---:|---:|
| 1 августа 00:00 | 4 ч | 5 ч |
| 1 августа 23:00 | 27 ч | 28 ч |

Лаг $k$ берёт факт с меткой на $k$ часов раньше целевой. Источник доступен, если этот час завершился и его итог пришёл к выпуску. Отсюда **28 часов — минимальный общий лаг** для всех 24 строк, хотя последняя цель начинается через 27 часов после выпуска. Лаг 24 годится для целей до 19:00 включительно. Для сдвинутого среднего проверяйте самую свежую метку окна. При сдвиге 28 это 19:00, а при сдвиге 27 — ещё недоступная метка 20:00 для последней строки плана.

Если факт публикуется через два часа после окончания интервала, к 20:00 доступна метка 17:00. До целей по-прежнему 4 и 27 часов, а минимальные лаги увеличиваются до 7 и 30. Если выпуск сдвинуть на 19:00 и оставить публикацию без задержки, последняя доступная метка — 18:00. Тогда для всего плана нужен сдвиг хотя бы на 29. Эти границы проверяют для каждого признака, включая скользящее среднее.

::: predict
```python static
horizon_hours = 28
lags = [1, 24, 48, 168]
print([k for k in lags if k >= horizon_hours])
```

- `[24, 48, 168]`
- [x] `[48, 168]`
- `[1, 24, 48, 168]`

Почему: для самого дальнего часа (23:00 завтра — 28 часов после последнего известного часа 19:00) лаги 1 и 24 указывают на часы, которых в момент прогноза ещё нет. Законны только лаги не короче горизонта.
:::

Сначала получим прогноз для одного часа, который начинается в момент выпуска. Возьмём известный итог за тот же час неделю назад. Для завтрашнего плана применим то же правило сразу к 24 целевым меткам. Как в SQL `LEFT JOIN`, слева оставим полный календарь, справа найдём исторический факт по ключу «целевая метка минус неделя». Столбец `y` пока пуст.

```python
import pandas as pd

s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s.sort_index()
hour = pd.Timedelta(hours=1)
issued_at = pd.Timestamp("2026-07-31 20:00")
delay_hours = 0
last_label = issued_at - (1 + delay_hours) * hour
known = s.loc[:last_label]

print("Прогноз на следующий час", issued_at, known.get(issued_at - 168 * hour))

targets = pd.date_range("2026-08-01", periods=24, freq="h", name="datetime")
future = pd.DataFrame({"y": float("nan")}, index=targets)
sources = targets - 168 * hour
future["week"] = known.reindex(sources).to_numpy()
assert future.index.equals(targets) and future["y"].isna().all()

ends = targets[[0, -1]]
print("От выпуска до целей (ч)", ((ends - issued_at) / hour).astype(int).tolist())
print("От последней доступной метки (ч)", ((ends - last_label) / hour).astype(int).tolist())
print("Часов с прогнозом", future["week"].count(), "из", len(future))

issued = future[["week"]].reset_index()
issued.insert(1, "issued_at", issued_at)
csv_text = issued.to_csv(index=False)
print(issued.iloc[[0, -1]].to_string(index=False))
```

В исходном выпуске недельные прогнозы для 1 августа 00:00 и 23:00 равны 1 и 6 заказам. `reindex(sources)` ищет по меткам времени. `.to_numpy()` переносит найденные значения в целевые строки в том же порядке. Известный ноль остаётся нулём. Если ключа в истории нет, прогноз для этой цели пуст, а сама строка остаётся. Для среднего по четырём неделям заранее выберите правило на такой случай. Можно взять резерв при неполном наборе или усреднить доступные часы и указать, сколько недель вошло. Выберите правило на раннем периоде.

Проверьте сдвиг выпуска сами. Поменяйте время на `19:00`, оставив цели прежними. Последнее расстояние между метками вырастет с 28 до 29 часов. Верните `20:00` и задайте `delay_hours = 2`. Оно вырастет до 30. Во всех трёх запусках останутся 24 строки, а прогноз `week` совпадёт, поскольку все его источники уже доступны. В модели со скользящим окном сдвиг нужно пересчитать. Для дополнительной проверки измените в `s` значения **строго позже** `last_label`, включая часы между выпуском и полуночью. Числа выпуска должны сохраниться.

Сохраните `issued` до получения фактов. В браузере `csv_text` содержит готовый CSV с полями `datetime`, `issued_at`, `week`. В Jupyter можно выполнить `issued.to_csv("issued.csv", index=False)`. Когда появятся факты, присоедините их по `datetime` к уже выпущенным прогнозам. В проекте так же фиксируют суточные выпуски модели, а затем сравнивают планы смен по общим часам.

## Практика

## task: naive | Наивные прогнозы | warmup

Обновляйте прогноз к началу каждого часа, когда итог предыдущего часа уже доступен. Посчитайте на июльской валидации MAE для `s.shift(1)`, `s.shift(24)` и `s.shift(168)`. Сохраните словарь `mae` (`{1: ..., 24: ..., 168: ...}`, 3 знака) и `best_lag`. При выпуске плана на сутки лаг 1 не годится для всей партии.

### starter
```python
import pandas as pd
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
test = s["2026-07-01":]
```

### check
```python
import pandas as _pd
s0 = _pd.read_csv('app_orders.csv', parse_dates=['datetime'], index_col='datetime')['orders']; s0 = s0[s0.index < '2026-08-01']; t = s0['2026-07-01':]
s0 = s0[s0.index < '2026-08-01']
w = {k: round(float((t - s0.shift(k)[t.index]).abs().mean()), 3) for k in (1, 24, 168)}
got = need('mae', dict)
assert all(k in got and close(got[k], v, 0.002) for k, v in w.items()), f'mae = {got}, а нужно {w}.'
assert need('best_lag') == min(w, key=w.get), f'best_lag = {need("best_lag")}.'
```

### hint
Прогноз на тест: `s.shift(k)[test.index]`.

### hint
MAE одного прогноза: `(test - pred).abs().mean()`; удобно написать функцию `mae_of(pred)` и вызвать её для трёх сдвигов.

### solution
```python
import pandas as pd
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
test = s["2026-07-01":]
mae = {k: round(float((test - s.shift(k)[test.index]).abs().mean()), 3) for k in (1, 24, 168)}
best_lag = min(mae, key=mae.get)
```

## task: metrics | Метрики своими руками | warmup

Напишите функции `mae(fact, pred)`, `rmse(fact, pred)` и `wape(fact, pred)` для массивов numpy. Посчитайте их для `fact` и `pred` из заготовки: `m` — словарь `{"mae": …, "rmse": …, "wape": …}` (3 знака).

### setup
```python
import numpy as np
fact = np.array([10, 0, 20, 14, 6])
pred = np.array([12, 1, 18, 9, 6])
```

### starter
```python
import numpy as np

def mae(fact, pred):
    ...

def rmse(fact, pred):
    ...

def wape(fact, pred):
    ...
```

### check
```python
import numpy as _np
a, b = _np.array([3.0, 5.0]), _np.array([1.0, 5.0])
assert close(need('mae')(a, b), 1.0) and close(need('rmse')(a, b), _np.sqrt(2)) and close(need('wape')(a, b), 0.25), 'Проверьте формулы на [3, 5] и [1, 5]: MAE 1, RMSE √2, WAPE 2/8.'
f, p = need('fact'), need('pred')
w = {'mae': round(float(_np.abs(f - p).mean()), 3), 'rmse': round(float(_np.sqrt(((f - p) ** 2).mean())), 3), 'wape': round(float(_np.abs(f - p).sum() / f.sum()), 3)}
g = need('m', dict)
assert all(close(g[k], w[k], 0.0011) for k in w), f'm = {g}, а нужно {w}.'
assert close(need('wape')(_np.array([10.,0.,20.]),_np.array([12.,1.,18.])),5/30), 'WAPE включает ошибки часов с нулевым фактом в числитель.'
```

### hint
Ошибка — `fact - pred`. MAE — среднее модулей, RMSE — корень из среднего квадратов, WAPE — сумма модулей / сумма факта.

### hint
Для ошибок `e` используйте `np.abs(e).mean()` и `np.sqrt((e ** 2).mean())`. На этих данных общий спрос положителен, поэтому WAPE равна `np.abs(e).sum() / fact.sum()`.

### solution
```python
import numpy as np

def mae(fact, pred):
    return float(np.abs(fact - pred).mean())

def rmse(fact, pred):
    return float(np.sqrt(((fact - pred) ** 2).mean()))

def wape(fact, pred):
    return float(np.abs(fact - pred).sum() / fact.sum())

m = {"mae": round(mae(fact, pred), 3), "rmse": round(rmse(fact, pred), 3), "wape": round(wape(fact, pred), 3)}
print(m)
```

## task: wape | WAPE против MAPE | warmup

Напишите функцию `wape(fact, pred)`, которая возвращает долю. Если за весь период не было ни одного заказа, WAPE не определена. Для этого случая верните `np.nan` или сообщите о нулевом знаменателе через `ValueError`. Для прогноза «неделю назад» на июле сохраните `w` (3 знака) и `zeros` — число часов теста с нулевым фактом (на них MAPE не определена).

### starter
```python
import pandas as pd
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
test = s["2026-07-01":]
pred = s.shift(168)[test.index]
```

### check
```python
import numpy as _np, pandas as _pd
f = need('wape')
for _pred in (_np.array([0, 0]), _np.array([2, 1])):
    try:
        _undefined = f(_np.zeros(2), _pred)
    except ValueError:
        continue
    assert _np.isscalar(_undefined) and _pd.isna(_undefined), 'При сумме факта 0 WAPE не определена. Верните np.nan или вызовите ValueError.'
assert close(f(_np.array([10, 0, 20]), _np.array([12, 1, 18])), 5 / 30), 'wape([10, 0, 20], [12, 1, 18]) должна быть 5/30.'
s0 = _pd.read_csv('app_orders.csv', parse_dates=['datetime'], index_col='datetime')['orders']; s0 = s0[s0.index < '2026-08-01']; t = s0['2026-07-01':]; p = s0.shift(168)[t.index]
s0 = s0[s0.index < '2026-08-01']
assert close(need('w'), round(float((t - p).abs().sum() / t.sum()), 3), 0.002), f'w = {need("w")}.'
assert need('zeros') == int((t == 0).sum()), f'zeros = {need("zeros")}.'
```

### hint
WAPE — сумма модулей ошибок, делённая на сумму факта; MAPE — среднее отношений |ошибка| / факт по строкам.

### hint
Сначала посчитайте `total = fact.sum()`. Если он равен нулю, верните `np.nan` или вызовите `ValueError`. При положительном спросе верните `np.abs(fact - pred).sum() / total`.

### solution
```python
import numpy as np
import pandas as pd
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
test = s["2026-07-01":]
pred = s.shift(168)[test.index]

def wape(fact, pred):
    total = fact.sum()
    if total == 0:
        return np.nan
    return np.abs(fact - pred).sum() / total

w = round(float(wape(test, pred)), 3)
zeros = int((test == 0).sum())
```

## task: p-horizon | Признаки на завтра | warmup

Соберите признаки для выпуска на все сутки в полночь (только лаги от 24) и напечатайте их названия.

### parsons
```python
import pandas as pd
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
df = pd.DataFrame({"y": s})
for k in (24, 48, 168):
    df[f"lag_{k}"] = s.shift(k)
df["roll"] = s.shift(24).rolling(24).mean()
print(list(df.columns[1:]))
```

### check
```python
assert _lines == ["['lag_24', 'lag_48', 'lag_168', 'roll']"], f'Сейчас: {_lines}.'
```

### hint
Сначала таблица с ответом, потом лаги в цикле, потом скользящее среднее.

### hint
Для прогноза на завтра скользящее среднее сдвигают на 24 часа: `s.shift(24).rolling(24).mean()`.

## task: bias | Систематический недопрогноз | base

**Смещение** — средняя ошибка со знаком. Для прогноза «среднее за 4 недели» (`m4` в заготовке) на июле посчитайте `bias` — среднюю ошибку `факт − прогноз`, `share_under` — долю часов, где прогноз меньше факта, и `ratio` — сумму факта, делённую на сумму прогноза. Сохраните три знака после запятой.

Поправленный прогноз `adj` — это `m4`, умноженный на отношение факта за последние 168 часов к прогнозу за те же часы. Коэффициент `_k` обновляется каждый час. Сдвиг `shift(1)` позволяет включить только закончившиеся к этому часу интервалы. Для `adj` найдите `bias_adj` и сравните `rmse_m4` с `rmse_adj`. Сохраните три знака после запятой и здесь. Для единого плана на завтра нужен коэффициент, вычисленный по доступной на момент выпуска неделе и зафиксированный на все 24 строки. Ежечасная поправка использовала бы факты, которые появятся позже.

### setup
```python
import numpy as np
import pandas as pd
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
test = s["2026-07-01":]
_m4 = pd.concat([s.shift(168 * k) for k in range(1, 5)], axis=1).mean(axis=1)
m4 = _m4[test.index]
# Ежечасное обновление: оба окна заканчиваются на предыдущем часе.
_k = s.rolling(168).mean().shift(1) / _m4.rolling(168).mean().shift(1)
adj = m4 * _k[test.index]
_bias_ref = (test.copy(), m4.copy(), adj.copy())
```

### starter
```python
import numpy as np
# Уже готовы три ряда на одних и тех же 744 часах июля.
# test — факт, m4 — прогноз четырёх недель, adj — прогноз с поправкой.
# Для первых часов июля в поправке уже учтена история июня.
```

### check
```python
import numpy as _np
t, a, b = need('_bias_ref')
e, e2 = t - a, t - b
assert close(need('bias'), float(e.mean()), 0.000500001), 'bias — среднее разностей факта и исходного прогноза за июль.'
assert close(need('share_under'), float((a < t).mean()), 0.000500001), 'Для share_under посчитайте долю часов июля, в которых прогноз строго ниже факта.'
assert close(need('ratio'), float(t.sum() / a.sum()), 0.000500001), 'Для ratio разделите сумму факта на сумму прогноза за те же часы июля.'
assert close(need('bias_adj'), float(e2.mean()), 0.000500001), 'Проверьте bias_adj на всех 744 часах. В начале июля для поправки нужны и июньские прогнозы. Можно взять готовый adj.'
assert close(need('rmse_m4'), float(_np.sqrt((e ** 2).mean())), 0.000500001), 'Для rmse_m4 возьмите корень из среднего квадрата ошибки m4 за июль.'
assert close(need('rmse_adj'), float(_np.sqrt((e2 ** 2).mean())), 0.000500001), 'Для rmse_adj сравните adj с фактом на всех 744 часах июля, включая первую неделю.'
```

### hint
Смещение — `(test - m4).mean()`: положительное значит, что прогноз в среднем ниже факта.

### hint
Доля недопрогноза — `(m4 < test).mean()`; отношение сумм — `test.sum() / m4.sum()`.

### hint
Те же формулы для `adj`; RMSE — `np.sqrt(((test - pred) ** 2).mean())`.

### solution
```python
import numpy as np

e = test - m4
bias = round(float(e.mean()), 3)
share_under = round(float((m4 < test).mean()), 3)
ratio = round(float(test.sum() / m4.sum()), 3)
e2 = test - adj
bias_adj = round(float(e2.mean()), 3)
rmse_m4 = round(float(np.sqrt((e ** 2).mean())), 3)
rmse_adj = round(float(np.sqrt((e2 ** 2).mean())), 3)
print(bias, share_under, ratio, bias_adj, rmse_m4, rmse_adj)
```

### explain
В июле средняя ошибка со знаком равна +0,406 заказа в час. Отношение суммарного факта к прогнозу — 1,044. Поправка по предыдущей неделе уменьшает среднюю ошибку до −0,044, но увеличивает RMSE с 4,239 до 4,271. Выбор зависит от принятой меры потерь.

Недопрогноз возник в 49,6 % часов. Его доля и сумма нехватки отвечают на разные вопросы: вклад часа с недостачей десяти заказов больше вклада часа с недостачей одного.

## task: mean4w | Сильный наивный прогноз | base

Постройте прогноз «среднее за этот час в k прошлых недель» для k = 1, 2, 4, 8 и посчитайте RMSE на июле. Сохраните словарь `rmse_k` (3 знака) и `best_k`. Нужная история для k = 8 есть: к началу июля уже есть история для восьми недель.

### starter
```python
import numpy as np
import pandas as pd
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
test = s["2026-07-01":]
```

### check
```python
import numpy as _np, pandas as _pd
s0 = _pd.read_csv('app_orders.csv', parse_dates=['datetime'], index_col='datetime')['orders']; s0 = s0[s0.index < '2026-08-01']; t = s0['2026-07-01':]
s0 = s0[s0.index < '2026-08-01']
w = {}
for k in (1, 2, 4, 8):
    p = _pd.concat([s0.shift(168 * j) for j in range(1, k + 1)], axis=1).mean(axis=1)
    w[k] = round(float(_np.sqrt(((t - p[t.index]) ** 2).mean())), 3)
got = need('rmse_k', dict)
assert all(k in got and close(got[k], v, 0.002) for k, v in w.items()), f'rmse_k = {got}, а нужно {w}.'
assert need('best_k') == min(w, key=w.get), f'best_k = {need("best_k")}.'
```

### hint
Среднее за k прошлых недель — это k сдвинутых рядов (`s.shift(168)`, `s.shift(336)`, …), усреднённых по строке.

### hint
`pd.concat([s.shift(168 * j) for j in range(1, k + 1)], axis=1).mean(axis=1)`.

### solution
```python
import numpy as np
import pandas as pd
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
test = s["2026-07-01":]

rmse_k = {}
for k in (1, 2, 4, 8):
    pred = pd.concat([s.shift(168 * j) for j in range(1, k + 1)], axis=1).mean(axis=1)
    rmse_k[k] = round(float(np.sqrt(((test - pred[test.index]) ** 2).mean())), 3)
best_k = min(rmse_k, key=rmse_k.get)
```

### explain
При окнах 1, 2, 4 и 8 недель июльский RMSE равен примерно 5,301, 4,535, 4,239 и 4,089. На июльской проверке лучшим оказалось окно в восемь недель. Зафиксируйте выбор до оценки на следующем месяце.

## task: horizon-gap | Цена горизонта | base

На июльских данных сравните две модели `HistGradientBoostingRegressor(random_state=0)` с признаками из `make`. Для первой имитируйте обновление каждый час, для второй — выпуск всех 24 прогнозов в полночь. При выпуске в полночь лаг 24 доступен для всех целевых часов. В этом сравнении июльские факты уже известны и нужны для расчёта RMSE. Сохраните `rmse_hour`, `rmse_day` (3 знака) и `gap_pct` — на сколько процентов RMSE на завтра больше (1 знак).

### setup
```python
import pandas as pd
def make(s, lags, roll_shift):
    df = pd.DataFrame({"y": s})
    df["hour"] = df.index.hour
    df["dow"] = df.index.dayofweek
    df["weekend"] = (df["dow"] >= 5).astype(int)
    for k in lags:
        df[f"lag_{k}"] = s.shift(k)
    df["roll"] = s.shift(roll_shift).rolling(24).mean()
    df["mean4w"] = pd.concat([s.shift(168 * k) for k in range(1, 5)], axis=1).mean(axis=1)
    return df.dropna(subset=df.columns.drop("y"))
```

### starter
```python
# уже есть: make(s, lags, roll_shift) из теории
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
```

### check
```python
import numpy as _np, pandas as _pd
from sklearn.ensemble import HistGradientBoostingRegressor as _H
s0 = _pd.read_csv('app_orders.csv', parse_dates=['datetime'], index_col='datetime')['orders']
s0 = s0[s0.index < '2026-08-01']
w = {}
for k, lags, rs in [('h', (1, 24, 168), 1), ('d', (24, 48, 168), 24)]:
    d = make(s0, lags, rs).dropna(subset=['y']); tr = d.index < '2026-07-01'; X, y = d.drop(columns='y'), d['y']
    p = _H(random_state=0).fit(X[tr], y[tr]).predict(X[~tr]); w[k] = float(_np.sqrt(((y[~tr] - p) ** 2).mean()))
assert close(need('rmse_hour'), round(w['h'], 3), 0.002) and close(need('rmse_day'), round(w['d'], 3), 0.002), f'rmse_hour, rmse_day = {need("rmse_hour")}, {need("rmse_day")}.'
assert close(need('gap_pct'), round((w['d'] / w['h'] - 1) * 100, 1), 0.15), f'gap_pct = {need("gap_pct")}.'
```

### hint
Как в теории, только модель — бустинг.

### hint
Вызовите `make` с двумя наборами лагов и сдвигов. Для исторической оценки оставьте строки с известным `y` и обучите обе модели на строках до 1 июля.

### solution
```python
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']

res = {}
for name, lags, roll_shift in [("hour", (1, 24, 168), 1), ("day", (24, 48, 168), 24)]:
    df = make(s, lags, roll_shift).dropna(subset=["y"])
    train = df.index < "2026-07-01"
    X, y = df.drop(columns="y"), df["y"]
    p = HistGradientBoostingRegressor(random_state=0).fit(X[train], y[train]).predict(X[~train])
    res[name] = float(np.sqrt(((y[~train] - p) ** 2).mean()))
rmse_hour, rmse_day = round(res["hour"], 3), round(res["day"], 3)
gap_pct = round((res["day"] / res["hour"] - 1) * 100, 1)
```

### explain
В июле RMSE бустинга вырос с 4,160 для часового горизонта до 4,366 для выпуска в полночь на завтра. Для всех часов завтрашнего дня можно использовать лаг 24. Лаг 1 оказался бы неизвестен при выпуске для большинства этих часов.

## task: leak-horizon | Утечка из-за горизонта | plus

Сравните два варианта для выпуска на все сутки в полночь. Обучите `LinearRegression` на признаках `make(s, (1, 24, 48, 168), 1)` и на доступных к выпуску `make(s, (24, 48, 168), 24)`. В архиве для первого варианта можно вычислить лаг 1 и окно со сдвигом 1, хотя на момент выпуска этих данных для большинства целевых часов ещё нет. Сохраните `rmse_leak`, `rmse_fair` (3 знака) и `fooled` — `True`, если прогноз с утечкой выглядит лучше.

### setup
```python
import pandas as pd
def make(s, lags, roll_shift):
    df = pd.DataFrame({"y": s})
    df["hour"] = df.index.hour
    df["dow"] = df.index.dayofweek
    df["weekend"] = (df["dow"] >= 5).astype(int)
    for k in lags:
        df[f"lag_{k}"] = s.shift(k)
    df["roll"] = s.shift(roll_shift).rolling(24).mean()
    df["mean4w"] = pd.concat([s.shift(168 * k) for k in range(1, 5)], axis=1).mean(axis=1)
    return df.dropna(subset=df.columns.drop("y"))
```

### starter
```python
# уже есть: make(s, lags, roll_shift)
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
```

### check
```python
import numpy as _np, pandas as _pd
from sklearn.linear_model import LinearRegression as _LR
s0 = _pd.read_csv('app_orders.csv', parse_dates=['datetime'], index_col='datetime')['orders']
s0 = s0[s0.index < '2026-08-01']
w = {}
for k, lags, rs in [('leak', (1, 24, 48, 168), 1), ('fair', (24, 48, 168), 24)]:
    d = make(s0, lags, rs).dropna(subset=['y']); tr = d.index < '2026-07-01'; X, y = d.drop(columns='y'), d['y']
    p = _LR().fit(X[tr], y[tr]).predict(X[~tr]); w[k] = round(float(_np.sqrt(((y[~tr] - p) ** 2).mean())), 3)
assert close(need('rmse_leak'), w['leak'], 0.002) and close(need('rmse_fair'), w['fair'], 0.002), f'rmse_leak, rmse_fair = {need("rmse_leak")}, {need("rmse_fair")}, а нужно {w["leak"]}, {w["fair"]}.'
assert need('fooled') == (w['leak'] < w['fair']), f'fooled = {need("fooled")}.'
```

### hint
Две таблицы через `make`, две модели, два RMSE.

### hint
При выпуске в полночь для цели 01:00 лаг 1 берёт факт за 00:00–01:00. Этот интервал ещё не закончился, хотя его итог есть в архиве. То же относится к самому свежему часу окна со сдвигом 1.

### solution
```python
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']

res = {}
for name, lags, roll_shift in [("leak", (1, 24, 48, 168), 1), ("fair", (24, 48, 168), 24)]:
    df = make(s, lags, roll_shift).dropna(subset=["y"])
    train = df.index < "2026-07-01"
    X, y = df.drop(columns="y"), df["y"]
    p = LinearRegression().fit(X[train], y[train]).predict(X[~train])
    res[name] = round(float(np.sqrt(((y[~train] - p) ** 2).mean())), 3)
rmse_leak, rmse_fair = res["leak"], res["fair"]
fooled = rmse_leak < rmse_fair
```

### explain
В июльской проверке модель с лагом 1 и окном со сдвигом 1 получает меньшую RMSE. Если построить признаки при пустом будущем, из всей партии для неё останется только строка 00:00. Проверьте расписание выпусков и доступность источников до обучения.

## task: by-hour-error | Где модель ошибается | star

Для честного прогноза «на завтра» с отсечкой в полночь (`LinearRegression`, признаки `make(s, (24, 48, 168), 24)`) посчитайте MAE по часам суток на тесте. Сохраните Series `mae_by_hour` (индекс 0–23, 2 знака), `worst_hour` и `night_share` — долю суммарной абсолютной ошибки, приходящуюся на часы 0–5 (3 знака).

### setup
```python
import pandas as pd
def make(s, lags, roll_shift):
    df = pd.DataFrame({"y": s})
    df["hour"] = df.index.hour
    df["dow"] = df.index.dayofweek
    df["weekend"] = (df["dow"] >= 5).astype(int)
    for k in lags:
        df[f"lag_{k}"] = s.shift(k)
    df["roll"] = s.shift(roll_shift).rolling(24).mean()
    df["mean4w"] = pd.concat([s.shift(168 * k) for k in range(1, 5)], axis=1).mean(axis=1)
    return df.dropna(subset=df.columns.drop("y"))
```

### starter
```python
# уже есть: make(s, lags, roll_shift)
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
```

### check
```python
import numpy as _np, pandas as _pd
from sklearn.linear_model import LinearRegression as _LR
s0 = _pd.read_csv('app_orders.csv', parse_dates=['datetime'], index_col='datetime')['orders']
s0 = s0[s0.index < '2026-08-01']
d = make(s0, (24, 48, 168), 24).dropna(subset=['y']); tr = d.index < '2026-07-01'; X, y = d.drop(columns='y'), d['y']
e = (y[~tr] - _LR().fit(X[tr], y[tr]).predict(X[~tr])).abs()
mh = e.groupby(e.index.hour).mean()
got = need('mae_by_hour', _pd.Series)
assert all(close(got[h], round(mh[h], 2), 0.006) for h in range(24)), 'MAE по часам не совпадает.'
assert need('worst_hour') == int(mh.idxmax()), f'worst_hour = {need("worst_hour")}.'
assert close(need('night_share'), round(e[e.index.hour <= 5].sum() / e.sum(), 3), 0.002), f'night_share = {need("night_share")}.'
```

### hint
Ошибки — Series с индексом-временем: `(y_test - p).abs()`, затем `groupby(err.index.hour).mean()`.

### hint
Прогноз модели — массив без индекса; чтобы получить Series с датами, оберните: `pd.Series(p, index=y_test.index)`.

### solution
```python
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']

df = make(s, (24, 48, 168), 24).dropna(subset=["y"])
train = df.index < "2026-07-01"
X, y = df.drop(columns="y"), df["y"]
p = LinearRegression().fit(X[train], y[train]).predict(X[~train])
err = (y[~train] - p).abs()
mae_by_hour = err.groupby(err.index.hour).mean().round(2)
worst_hour = int(err.groupby(err.index.hour).mean().idxmax())
night_share = round(err[err.index.hour <= 5].sum() / err.sum(), 3)
```

### explain
Ошибки сосредоточены в пиковые часы — где и заказов больше, и цена ошибки выше. На часы 0–5 приходится меньше 10 % всей ошибки. Отдельный нюанс: линейная модель в принципе может выдать отрицательный прогноз заказов. На практике прогноз обрезают снизу нулём (`np.clip(p, 0, None)`) — и для честности, и для красоты отчёта.
