---
title: Признаки для прогноза ряда
files: [app_orders.csv]
lead: "Чтобы предсказать заказы в следующий час обычной моделью — линейной регрессией или бустингом, — ряд превращают в таблицу признаков: календарь, значения в прошлом (лаги), скользящие средние. Главное правило — в признаках только то, что известно на момент прогноза. Нарушить его здесь проще, чем кажется, поэтому в конце урока пишем автоматический тест на утечку. Как честно делить ряд на обучение и тест — в следующем уроке."
recap:
  - "Час, день недели и выходной известны по метке. Для признака акции используйте расписание, опубликованное к выпуску."
  - "Лаги: `s.shift(k)` — значение k шагов назад. Для часовых заказов полезны лаги 1, 24 и 168."
  - "Скользящие статистики считают по прошлому: `s.shift(1).rolling(24).mean()`. Без `shift(1)` в окно попадает текущее значение — утечка."
  - "Для обучения нужны известные ответы. Для выпуска сохраняйте целевые часы с пустым `y` и проверяйте заполненность `X` отдельно."
  - "Тест на утечку: изменить неизвестный к выпуску хвост и сравнить признаки для того же прогноза."
  - "Для проверки в этом уроке — маска по дате: учимся на данных до июля, сравниваем варианты на июле. Подробно о проверке по времени — в следующем уроке."
---

## Ряд как таблица

В главе 8 классификатор на бустинге оценивал вероятность покупки. Здесь обучаем регрессор через `fit(X, y)`, где `y` — число заказов. Вызов `predict(X)` возвращает прогноз числа заказов для каждого часа. RMSE измеряет ошибку в заказах за час и сильнее учитывает крупные промахи.

Выпускаем прогноз в 12:00 на интервал 12:00–13:00. К этому моменту при публикации сразу после закрытия часа уже знаем 13 заказов за интервал 11:00–12:00. Именно 13 попадёт в `lag_1`. Столбец `y` в таблице ниже показывает факты из архива. Итог интервала 12:00–13:00 станет известен только в 13:00.

| время | y (ответ) | hour | lag_1 (час назад) | lag_2 (два часа назад) |
|---|---|---|---|---|
| 08:00 | 12 | 8 | — | — |
| 09:00 | 15 | 9 | 12 | — |
| 10:00 | 11 | 10 | 15 | 12 |
| 11:00 | 13 | 11 | 11 | 15 |
| 12:00 | 18 | 12 | 13 | 11 |

::: figure ts-to-table
Та же таблица со стрелками: каждое значение ряда «спускается» по диагонали — на строку ниже в `lag_1`, на две строки ниже в `lag_2`. У первых двух строк истории нет, их удаляют.
:::

::: tip Аналогия
Это как дневник кофейни, где на каждой странице выписаны вчерашние и позавчерашние продажи: чтобы угадать сегодняшние, не нужно листать назад — всё нужное уже на странице. Первые страницы дневника неполные: «вчера» для них ещё не было.
:::

Соберём обучающую таблицу на истории. Сортируем ряд и восстанавливаем часовую сетку перед позиционными сдвигами.

```python
import pandas as pd
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s.sort_index().loc[:"2026-07-31"].asfreq("h")

df = pd.DataFrame({"y": s})
df["hour"] = df.index.hour
df["dow"] = df.index.dayofweek
df["weekend"] = (df["dow"] >= 5).astype(int)
df["lag_1"] = s.shift(1)          # час назад
df["lag_24"] = s.shift(24)        # это же время вчера
df["lag_168"] = s.shift(168)      # это же время неделю назад
df["roll_24"] = s.shift(1).rolling(24).mean()   # среднее за предыдущие сутки
print(df.iloc[166:170])
print("пропусков в начале:", df.isna().any(axis=1).sum())
df = df.dropna()
```

**Что здесь происходит:**

- `pd.DataFrame({"y": s})` — таблица с одним столбцом-ответом и временным индексом.
- `df.index.hour`, `df.index.dayofweek` — календарные признаки берутся прямо из индекса.
- `(df["dow"] >= 5).astype(int)` — флаг выходного: 1 для субботы и воскресенья.
- `s.shift(k)` — лаг: значение ряда `k` часов назад.
- `s.shift(1).rolling(24).mean()` — среднее за 24 часа **до** текущего: сначала сдвиг, потом окно (почему так — раздел про утечку ниже).
- `df.isna().any(axis=1)` отмечает строки, где пропущен признак или ответ. Для обучения на этой таблице `dropna()` удаляет такие строки.

Первые 168 строк без недельного лага выпадают из обучения. При реальном выпуске оставьте строку 12:00 с пустым `y`. Передайте в `predict` только признаки, рассчитанные на 12:00. В уроке о горизонте применим тот же порядок к 24 целевым часам.

{{practice: make-features}}

## Календарь и лаги

Признаки делятся на две группы, и у них разный смысл:

- **календарь** (час, день недели, выходной) — известен заранее. Акции берите из версии расписания, доступной к выпуску. Если акцию на завтра объявили сегодня в 13:00, выпуск в 12:00 её ещё не учитывает;
- **лаги и скользящие средние** — что было недавно. Описывают текущий уровень: если приложение сегодня в ударе (или в сбое), лаги это видят.

::: warn Лаги и горизонт прогноза
В этом уроке каждый выпуск прогнозирует один час сразу после закрытия предыдущего. Для плана смен на завтра момент выпуска общий для всех 24 часов, и лаг 1 может указывать на ещё неизвестные заказы. Для каждого лага проверьте, завершился ли исходный час и успел ли поступить его итог. В уроке о горизонте рассчитаем эту границу для суток.
:::

Сравним бустинг на разных наборах признаков. Обучение — март–июнь, проверка — июль.

| признаки | RMSE на июле |
|---|---|
| только календарь | ≈ 4.25 |
| + лаги 1, 24, 168 | ≈ 4.01 |
| + среднее за сутки | ≈ 4.14 |

Числа получены в задаче «Какие признаки помогают» на июле с одной моделью и разбиением. Изменяется только список столбцов. Добавление среднего за сутки на этой проверке повысило ошибку относительно одних лагов.

Лаги добавляют информацию об уровне спроса. В линейной регрессии из главы 6 числовой час даёт один коэффициент: каждый следующий час меняет прогноз на одну и ту же величину. В задаче «Час как число и как категория» сравним это с отдельной поправкой для каждого часа суток.

::: predict
```python static
import pandas as pd
s = pd.Series([5, 7, 9, 11])
print(s.shift(1).rolling(2).mean().tolist())
```

- `[nan, 6.0, 8.0, 10.0]`
- [x] `[nan, nan, 6.0, 8.0]`
- `[6.0, 8.0, 10.0, nan]`

Почему: `shift(1)` даёт `[nan, 5, 7, 9]`, а окно из двух значений по нему — `[nan, nan, 6, 8]`. Для третьего часа среднее считается по первому и второму — по прошлому.
:::

{{practice: calendar, p-lags, feature-sets, onehot-hours, promo-feature}}

## Утечка через скользящее окно

Самая частая ошибка: `s.rolling(24).mean()` **без** `shift(1)`. Окно заканчивается на текущем значении — то есть в признак «среднее за сутки» попадают заказы того самого часа, который мы предсказываем.

::: tip Аналогия
Это как предсказывать выручку кофейни за вечер по «средней выручке за сегодня», в которую уже вписан и сам вечер: прогноз выходит отличным, потому что ответ частично лежит в признаке. Днём, когда прогноз действительно нужен, такого числа ещё нет. В нашем окне подсказка слабее: текущий час — лишь одно значение из 24, поэтому «улучшение» скромное, но это всё равно подглядывание.
:::

Разберём на четырёх часах из «Предскажите вывод» выше — 5, 7, 9, 11 заказов в 09:00…12:00 — и окне из двух часов. Предсказываем 12:00. Честный признак `s.shift(1).rolling(2).mean()` в строке 12:00 — (7 + 9) / 2 = 8: только прошлое. Признак без сдвига `s.rolling(2).mean()` — (9 + 11) / 2 = 10: в нём уже сидит ответ 11.

::: figure ts-roll-shift
Окно признака для строки 12:00. Со сдвигом оно заканчивается в 11:00 — до момента прогноза. Без сдвига оно захватывает сам 12:00, то есть ответ.
:::

```python
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s.loc[:"2026-07-31"]

def make(s, leak):
    df = pd.DataFrame({"y": s})
    df["hour"] = df.index.hour
    df["dow"] = df.index.dayofweek
    for k in (1, 24, 168):
        df[f"lag_{k}"] = s.shift(k)
    df["roll_24"] = s.rolling(24).mean() if leak else s.shift(1).rolling(24).mean()
    return df.dropna()

for leak in (False, True):
    df = make(s, leak)
    train = df.index < "2026-07-01"
    X, y = df.drop(columns="y"), df["y"]
    p = HistGradientBoostingRegressor(random_state=0).fit(X[train], y[train]).predict(X[~train])
    print("с утечкой" if leak else "честно   ", "RMSE:", round(float(np.sqrt(((y[~train] - p) ** 2).mean())), 3))
```

**Что здесь происходит:**

- `make(s, leak)` строит одну и ту же таблицу признаков; отличается только `roll_24`: с `leak=True` окно включает текущий час.
- `train = df.index < "2026-07-01"` — маска обучающих строк: март–июнь. Июль — валидация (`~train`).
- RMSE считается вручную: корень из среднего квадрата ошибок.

В этом примере утечка снижает RMSE. Такую оценку нельзя воспроизвести в реальном выпуске: факта за целевой час ещё нет.

::: quiz
Что выдаёт утечку в `roll_24 = s.rolling(24).mean()` для часа t?

- [x] Среднее включает заказы часа t
  > Правильно: `s.shift(1).rolling(24).mean()` — среднее только по прошлым часам.
- [ ] Окно охватывает одни сутки
  > Длина окна — вопрос качества, а утечка от длины не зависит.
- [ ] В первых 23 строках окна дают пропуски
  > Пропуски в начале вызваны нехваткой истории.
- [ ] Два соседних окна включают общие прошлые часы
  > Перекрытие окон допустимо, если каждый источник был доступен к выпуску.
:::

{{practice: leak-check}}

## Разберём вместе: тест на утечку для любого признака

Проверка «на пальцах» из предупреждения выше легко превращается в код. Идея: если признак для часа t честный, он не должен меняться, когда мы **испортим** значение ряда в час t. Испортим ряд в одной точке и посмотрим, у каких признаков изменилось значение в этой же строке.

```python
import pandas as pd

s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s.loc[:"2026-07-31"]

def features(s):
    df = pd.DataFrame(index=s.index)
    df["lag_1"] = s.shift(1)
    df["roll_24_honest"] = s.shift(1).rolling(24).mean()
    df["roll_24_leak"] = s.rolling(24).mean()
    df["diff_next"] = s.shift(-1) - s          # «на сколько изменится к следующему часу»
    return df

t = pd.Timestamp("2026-07-15 12:00")
spoiled = s.copy()
spoiled[t] = spoiled[t] + 1000                  # портим только час t
changed = features(spoiled).loc[t] != features(s).loc[t]
print(changed)
```

**Что здесь происходит:**

- `spoiled[t] + 1000` — меняем ответ в одном часе на заведомо невозможное значение.
- Строим признаки по исходному и по испорченному ряду и сравниваем строку `t`.
- Если признак строки `t` изменился, значит, он «видит» ответ этого часа — это утечка.

::: figure ts-leak-test
Идея теста: испортили ответ одного часа — и смотрим, какие признаки той же строки «почувствовали» это. Почувствовал — значит, видит ответ.
:::

**Что получилось:** лаг и честное среднее остались прежними. Окно с текущим ответом и разность с участием текущего часа изменились. А если признак вернёт только количество заказов следующего часа? Порча одного текущего значения оставит его прежним.

Для более широкой проверки сохраните прошлое и измените весь неизвестный к выпуску хвост, начиная с t. Используйте разные приращения по часам и повторите опыт с противоположным знаком. Общий сдвиг всех будущих значений сохраняет разность двух будущих часов. Сравнивайте значения каждого признака в t, считая совпадающие пропуски равными. Такой опыт обнаруживает зависимость на проверенных продолжениях. Отдельно проследите источник данных каждого признака.

{{practice: leak-test}}

## Практика

## task: calendar | Календарные признаки | warmup

Используйте часы до 1 августа из заготовки. Август отложен для итоговой проверки модели. Соберите DataFrame `df` со столбцами `y` (заказы), `hour`, `dow`, `weekend` (1 для субботы и воскресенья). Сохраните `weekend_share` — долю выходных часов (3 знака).

### starter
```python
import pandas as pd
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
```

### check
```python
import pandas as _pd
s0 = _pd.read_csv('app_orders.csv', parse_dates=['datetime'], index_col='datetime')['orders']
s0 = s0[s0.index < '2026-08-01']
d = need('df', _pd.DataFrame).sort_index()
assert d.columns.is_unique and {'y', 'hour', 'dow', 'weekend'} <= set(d.columns), f'Проверьте названия столбцов df: {list(d.columns)}.'
assert d.index.equals(s0.index), 'Проверьте календарь и состав строк: здесь нужны все часы до 1 августа, август в таблицу не входит.'
assert d['y'].eq(s0).fillna(False).all(), 'Сохраните известные заказы каждого часа в колонке y, включая нули.'
assert d['weekend'].eq((d.index.dayofweek >= 5).astype(int)).fillna(False).all(), 'Проверьте weekend для каждого часа недели: 1 для субботы и воскресенья, 0 в будни.'
assert d['hour'].eq(d.index.hour).fillna(False).all() and d['dow'].eq(d.index.dayofweek).fillna(False).all(), 'hour и dow — из индекса: .index.hour, .index.dayofweek.'
assert close(need('weekend_share'), round((s0.index.dayofweek >= 5).mean(), 3)), f'weekend_share = {need("weekend_share")}.'
```

### hint
`df = pd.DataFrame({"y": s})`, затем `df["hour"] = df.index.hour` и т. д.

### hint
Выходной — `(df.index.dayofweek >= 5).astype(int)`.

### solution
```python
import pandas as pd
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
df = pd.DataFrame({"y": s})
df["hour"] = df.index.hour
df["dow"] = df.index.dayofweek
df["weekend"] = (df["dow"] >= 5).astype(int)
weekend_share = round(df["weekend"].mean(), 3)
```

## task: p-lags | Лаги | warmup

Соберите код, который добавляет лаги 1 и 24 и печатает, сколько строк остаётся после удаления пропусков.

### parsons
```python
import pandas as pd
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
df = pd.DataFrame({"y": s})
df["lag_1"] = s.shift(1)
df["lag_24"] = s.shift(24)
df = df.dropna()
print(len(df))
```

### check
```python
assert _lines == ['4392'], f'Сейчас: {_lines}.'
```

### hint
Лаги — до удаления пропусков.

### hint
Лаг k — `s.shift(k)`; строки с пропусками удаляет `dropna()`.

## task: leak-check | Найти утечку | warmup

Ниже — четыре признака для строки «час t». Сохраните список `leaky` — названия тех, в которые попадают данные часа t или позже.

### starter
```python
import pandas as pd
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
features = {
    "a": s.shift(1),
    "b": s.rolling(3).mean(),
    "c": s.shift(1).rolling(3).mean(),
    "d": s.shift(-1),
}
```

### check
```python
assert sorted(need('leaky')) == ['b', 'd'], f'leaky = {need("leaky")}. b включает текущий час, d — следующий.'
```

### hint
Для каждого признака задайте вопрос: можно ли его посчитать в 12:00 сразу после закрытия предыдущего часа для строки 12:00?

### hint
`rolling(3)` без сдвига включает текущее значение, `shift(-1)` — это значение следующего часа.

### solution
```python
import pandas as pd
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
features = {
    "a": s.shift(1),
    "b": s.rolling(3).mean(),
    "c": s.shift(1).rolling(3).mean(),
    "d": s.shift(-1),
}
leaky = ["b", "d"]
```

## task: make-features | Функция признаков | base

У ряда `s` уникальные, отсортированные метки начала часа. Если одна запись пропала, между соседними строками может пройти два часа. Восстановите полную часовую сетку через `s.asfreq("h")` и оставьте неизвестные заказы пустыми. Затем считайте лаги и среднее за предыдущие 24 часа.

Напишите функцию `make_features(s)`, которая возвращает DataFrame без пропусков со столбцами: `y`, `hour`, `dow`, `weekend`, `lag_1`, `lag_24`, `lag_168`, `roll_24` (среднее за предыдущие 24 часа). Сохраните `df = make_features(s)` и `first_ts` — время первой строки.

### starter
```python
import pandas as pd
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
```

### check
```python
import numpy as _np, pandas as _pd
def _same_frame(got, expected):
    assert isinstance(got, _pd.DataFrame), 'Сохраните DataFrame.'
    assert got.columns.is_unique and set(got.columns) == set(expected.columns), 'Верните ровно восемь перечисленных столбцов. Спрос текущего часа хранится только в y.'
    assert got.index.is_unique and len(got)==len(expected), 'Проверьте число строк и уникальность дат.'
    assert got.index.sort_values().equals(expected.index.sort_values()), 'Даты результата не совпадают.'
    assert _np.allclose(got.reindex(expected.index)[expected.columns].to_numpy(), expected.to_numpy(), atol=1e-8, rtol=0, equal_nan=True), 'Сверьте все значения по временным ключам.'
s0 = _pd.read_csv('app_orders.csv',parse_dates=['datetime'],index_col='datetime')['orders']
s0=s0[s0.index<'2026-08-01']
def _reference(z):
    z = z.asfreq("h")
    d=_pd.DataFrame({'y':z,'hour':z.index.hour,'dow':z.index.dayofweek,'weekend':(z.index.dayofweek>=5).astype(int)})
    for k in (1,24,168):d[f'lag_{k}']=z.shift(k)
    d['roll_24']=z.shift(1).rolling(24).mean()
    return d.dropna()
f=need('make_features')
_same_frame(f(s0.copy()),_reference(s0))
_same_frame(need('df'),_reference(s0))
assert need('first_ts') == _reference(s0).index[0], 'first_ts — первая строка, где известны ответ и все часовые признаки.'
for n in (200,400):
    z=_pd.Series((_np.arange(n)*17)%71,index=_pd.date_range('2027-02-01 03:00',periods=n,freq='h'))
    if n == 400:
        z = z.drop(z.index[240])
    _same_frame(f(z.copy()),_reference(z))
```

### hint
Код из начала теории, обёрнутый в функцию; в конце — `return df.dropna()`.

### hint
Функция должна строить признаки по переданному ряду, а не по глобальной переменной: используйте её параметр внутри.

### solution
```python
import pandas as pd
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']

def make_features(s):
    s = s.asfreq("h")
    df = pd.DataFrame({"y": s})
    df["hour"] = df.index.hour
    df["dow"] = df.index.dayofweek
    df["weekend"] = (df["dow"] >= 5).astype(int)
    df["lag_1"] = s.shift(1)
    df["lag_24"] = s.shift(24)
    df["lag_168"] = s.shift(168)
    df["roll_24"] = s.shift(1).rolling(24).mean()
    return df.dropna()

df = make_features(s)
first_ts = df.index[0]
```

### explain
После восстановления сетки лаг 1 соответствует предыдущему календарному часу. Если за тот час нет записи, его спрос остаётся неизвестным и строка с таким лагом выпадает при dropna(). Первая строка — 8 марта: самому длинному лагу (`lag_168`, неделя назад) нужно 168 часов истории, и `dropna()` отрезает первые 7 суток ряда, который начинается 1 марта. `roll_24` считается от `s.shift(1)`, то есть только по прошлым часам: среднее, включающее текущий час, было бы утечкой ответа в признаки.

## task: feature-sets | Какие признаки помогают | base

С помощью `make_features` из заготовки сравните `HistGradientBoostingRegressor(random_state=0)` на трёх наборах признаков: только календарь (`hour`, `dow`, `weekend`), календарь + лаги (`lag_1`, `lag_24`, `lag_168`), всё. Обучение — до 1 июля, валидация — июль. Сохраните словарь `rmse` (`{"календарь": ..., "лаги": ..., "всё": ...}`, 3 знака).

### setup
```python
import pandas as pd
def make_features(s):
    df = pd.DataFrame({"y": s})
    df["hour"] = df.index.hour
    df["dow"] = df.index.dayofweek
    df["weekend"] = (df["dow"] >= 5).astype(int)
    df["lag_1"] = s.shift(1)
    df["lag_24"] = s.shift(24)
    df["lag_168"] = s.shift(168)
    df["roll_24"] = s.shift(1).rolling(24).mean()
    return df.dropna()
```

### starter
```python
# уже есть: make_features(s) из прошлой задачи
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
df = make_features(s)
train = df.index < "2026-07-01"
```

### check
```python
import numpy as _np, pandas as _pd
from sklearn.ensemble import HistGradientBoostingRegressor as _H
s0 = _pd.read_csv('app_orders.csv', parse_dates=['datetime'], index_col='datetime')['orders']
s0 = s0[s0.index < '2026-08-01']
d = make_features(s0); tr = d.index < '2026-07-01'; y = d['y']
sets = {'календарь': ['hour', 'dow', 'weekend'], 'лаги': ['hour', 'dow', 'weekend', 'lag_1', 'lag_24', 'lag_168'],
        'всё': ['hour', 'dow', 'weekend', 'lag_1', 'lag_24', 'lag_168', 'roll_24']}
got = need('rmse', dict)
for k, c in sets.items():
    p = _H(random_state=0).fit(d.loc[tr, c], y[tr]).predict(d.loc[~tr, c])
    w = round(float(_np.sqrt(((y[~tr] - p) ** 2).mean())), 3)
    assert k in got and close(got[k], w, 0.002), f'rmse[{k!r}] = {got.get(k)}, а нужно {w}.'
```

### hint
Сначала таблица признаков и разбиение по дате (`df.index < "2026-07-01"`), потом цикл по наборам столбцов.

### hint
Словарь наборов столбцов и цикл; RMSE: `np.sqrt(((y_test - p) ** 2).mean())`.

### solution
```python
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
df = make_features(s)
train = df.index < "2026-07-01"

sets = {
    "календарь": ["hour", "dow", "weekend"],
    "лаги": ["hour", "dow", "weekend", "lag_1", "lag_24", "lag_168"],
    "всё": ["hour", "dow", "weekend", "lag_1", "lag_24", "lag_168", "roll_24"],
}
y = df["y"]
rmse = {}
for name, cols in sets.items():
    p = HistGradientBoostingRegressor(random_state=0).fit(df.loc[train, cols], y[train]).predict(df.loc[~train, cols])
    rmse[name] = round(float(np.sqrt(((y[~train] - p) ** 2).mean())), 3)
```

### explain
На июле RMSE календарной модели — около 4,25 заказа в час. С лагами получается 4,01, со средним за сутки — 4,14. На этих данных дополнительное среднее проиграло набору с одними лагами.

## task: leak-test | Автоматический тест на утечку | base

В редакторе уже есть почасовой ряд заказов `s` с датой и временем в индексе и готовая функция `features(s)`. Она возвращает таблицу из шести признаков с тем же индексом. Выберите строку момента прогноза t: какие её значения изменятся, если переписать заказы с этого часа и дальше? Три приёма в ней вам пока не встречались:

- `s.expanding().max()` — окно, которое начинается в начале ряда и растёт до текущей строки включительно: «максимум до сих пор»;
- `s.ewm(span=12).mean()` — экспоненциальное среднее: среднее по всему прошлому, где у свежих значений вес больше, а старые затухают; `span=12` задаёт скорость затухания: чем больше `span`, тем дольше помнится прошлое;
- `s.groupby(s.index.hour).transform(f)` — применяет `f` отдельно к ряду каждого часа суток (все 9:00 подряд, все 10:00 подряд…) и возвращает результат на места исходных строк.

Напишите `leak_test(features, s, t)`. Сохраните ряд до t и дважды измените его начиная с t: в первом опыте прибавьте заметные разные по часам величины, во втором вычтите их. Так меняются и сами будущие значения, и разности между ними. Сравните признаки в строке t с исходными и верните отсортированный список названий, изменившихся хотя бы в одном опыте. Два пропуска в одной позиции считайте совпадением. Сохраните результат для `pd.Timestamp("2026-07-15 12:00")` в `leaking`.

### setup
```python
import pandas as pd
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
def features(s):
    df = pd.DataFrame(index=s.index)
    df["lag_24"] = s.shift(24)                                   # то же время вчера
    df["change"] = s - s.shift(1)                                 # изменение к прошлому часу
    df["max_so_far"] = s.expanding().max()                        # максимум от начала ряда до этой строки
    df["ewm_prev"] = s.shift(1).ewm(span=12).mean()               # среднее с затухающими весами по прошлым часам
    df["hour_mean_prev_days"] = s.groupby(s.index.hour).transform(lambda x: x.shift(1).rolling(7).mean())  # этот час за 7 прошлых дней
    df["share_of_day"] = s / s.groupby(s.index.date).transform("sum")  # доля часа в сумме своего дня
    return df
```

### starter
```python
import pandas as pd

def leak_test(features, s, t):
    ...
```

### check
```python
import pandas as _pd
import numpy as _np
s0,f0=need('s'),need('features')
def _expected(features,t):
    original=features(s0).loc[t]; changed=set()
    for sign in (1,-1):
        spoiled=s0.copy(); tail=spoiled.index>=t
        spoiled.loc[tail]+=sign*(1000+_np.arange(int(tail.sum()))**2)
        altered=features(spoiled).loc[t]
        same=(altered==original)|(altered.isna()&original.isna())
        changed.update(same.index[~same])
    return sorted(changed)
assert need('leaking')==_expected(f0,_pd.Timestamp('2026-07-15 12:00')), 'Проверяйте весь неизвестный хвост, включая следующий час.'
lt=need('leak_test')
for t in [_pd.Timestamp('2026-05-10 09:00'),_pd.Timestamp('2026-07-15 12:00')]:
    assert lt(f0,s0.copy(),t)==_expected(f0,t), 'Проверка должна работать для другого момента.'
    def _toy(z):
        return _pd.DataFrame(dict(prev=z.shift(1),now=z,next=z.shift(-1),future_difference=z.shift(-1)-z.shift(-2)))
    assert lt(_toy,s0.copy(),t)==['future_difference','next','now'], 'Честный prev сохраняется; текущее, будущее и разность двух будущих часов должны обнаруживаться.'

def _extrema(z):
    return _pd.DataFrame({'lowest': z.expanding().min(), 'highest': z.expanding().max(), 'past': z.shift(1)})

_flat = _pd.Series(10.0, index=_pd.date_range('2026-01-01', periods=8, freq='h'))
assert lt(_extrema, _flat, _flat.index[3]) == ['highest', 'lowest'], 'На постоянном ряду увеличение текущего часа выдаёт максимум, уменьшение — минимум. Сравните оба опыта и объедините найденные названия.'
```

### hint
На копии выделите `tail = s.index >= t`. Прибавьте к первому значению хвоста 1000, ко второму 1001, к третьему 1004 и так далее. Для второго опыта возьмите свежую копию и вычтите эти величины.

### hint
Сравните строки `features(s).loc[t]` и `features(spoiled).loc[t]`. Признак совпал, если значения равны либо оба пропущены.

### hint
Объедините имена изменившихся признаков из обоих опытов и отсортируйте.

### solution
```python
import pandas as pd
import numpy as np

def leak_test(features, s, t):
    original=features(s).loc[t]
    changed=set()
    for sign in (1,-1):
        spoiled=s.copy()
        tail=spoiled.index>=t
        spoiled.loc[tail]=spoiled.loc[tail]+sign*(1000+np.arange(int(tail.sum()))**2)
        altered=features(spoiled).loc[t]
        same=(altered==original)|(altered.isna()&original.isna())
        changed.update(same.index[~same])
    return sorted(changed)

leaking=leak_test(features,s,pd.Timestamp('2026-07-15 12:00'))
```

### explain
Три признака из шести подглядывают: «изменение за час» `s − s.shift(1)` включает текущий час; «максимум до сих пор» `expanding().max()` — тоже (окно заканчивается на текущем значении); «доля часа в дне» — делит на сумму **всего дня**, включая будущие часы. Честные — лаг, экспоненциальное среднее **после** сдвига и среднее того же часа за прошлые дни. Обратите внимание: «доля в дне» выглядит безобидно, а подглядывает сильнее всех — в ней сразу и текущий час, и весь остаток дня.

## task: onehot-hours | Час как число и как категория | plus

Линейная регрессия на признаке «час» как числе не может описать суточный профиль с несколькими пиками. Сравните три линейные регрессии (обучение — до 1 июля, валидация — июль): `num` — признаки `hour` и `dow` числами; `onehot` — те же признаки, закодированные `pd.get_dummies(df[["hour", "dow"]].astype(str))`; `onehot_trend` — `onehot` плюс номер часа от начала ряда `t = np.arange(len(df))`. Сохраните `rmse` — словарь `{"num": …, "onehot": …, "onehot_trend": …}` (3 знака) и `n_onehot_cols` — число столбцов после кодирования.

### setup
```python
import numpy as np
import pandas as pd
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
df = pd.DataFrame({"y": s})
df["hour"] = df.index.hour
df["dow"] = df.index.dayofweek
train = df.index < "2026-07-01"
```

### starter
```python
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

def rmse(a, b):
    return round(float(np.sqrt(((a - b) ** 2).mean())), 3)
```

### check
```python
import numpy as _np
import pandas as _pd
from sklearn.linear_model import LinearRegression as _LR
d0, tr = need('df'), need('train')
y = d0['y']
def _r(X):
    p = _LR().fit(X[tr], y[tr]).predict(X[~tr]); return round(float(_np.sqrt(((y[~tr] - p) ** 2).mean())), 3)
X1 = d0[['hour', 'dow']]; X2 = _pd.get_dummies(d0[['hour', 'dow']].astype(str)); X3 = X2.assign(t=_np.arange(len(d0)))
w = {'num': _r(X1), 'onehot': _r(X2), 'onehot_trend': _r(X3)}
g = need('rmse', dict)
assert all(close(g[k], w[k], 0.006) for k in w), f'rmse = {g}, а нужно {w}.'
assert need('n_onehot_cols') == X2.shape[1], f'n_onehot_cols = {need("n_onehot_cols")}.'
```

### hint
`astype(str)` нужен, чтобы `get_dummies` увидел в часах категории, а не числа: иначе он оставит столбец как есть.

### hint
Для каждого набора признаков — одна и та же процедура: `LinearRegression().fit(X[train], y[train]).predict(X[~train])` и RMSE с `y[~train]`.

### hint
Признак тренда: `X_onehot.assign(t=np.arange(len(df)))`.

### solution
```python
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

def rmse(a, b):
    return round(float(np.sqrt(((a - b) ** 2).mean())), 3)

y = df["y"]
def score(X):
    p = LinearRegression().fit(X[train], y[train]).predict(X[~train])
    return rmse(y[~train], p)

X_num = df[["hour", "dow"]]
X_onehot = pd.get_dummies(df[["hour", "dow"]].astype(str))
X_trend = X_onehot.assign(t=np.arange(len(df)))
rmse_vals = {"num": score(X_num), "onehot": score(X_onehot), "onehot_trend": score(X_trend)}
rmse = rmse_vals
n_onehot_cols = X_onehot.shape[1]
print(rmse, n_onehot_cols)
```

### explain
Час как число даёт RMSE около 7,18. При отдельном индикаторе каждого часа получается 4,50, с линейным трендом — 4,21. Сравните числа на своих июльских строках.

Почему здесь 31 столбец без `drop_first` (урок «Категориальные признаки и утечки» главы 6)? Полный набор флагов вместе со свободным членом — мультиколлинеарность: коэффициенты определены неоднозначно, и читать их нельзя. Но прогноз от этого не меняется: с `drop_first=True` получается 29 столбцов и сопоставимая ошибка на июле. Для прогноза хватает полного набора, для интерпретации коэффициентов берите `drop_first=True`.

## task: promo-feature | Признак «день акции» | star

Маркетинг заранее передал учебный календарь 2026 года: 17 апреля, 22 мая, 19 июня, 24 июля и 21 августа. На каждой дате акция действует на часы с метками 10:00–20:00 включительно. Напишите функцию `make_promo(index)`, которая принимает DatetimeIndex и возвращает Series с теми же часовыми ключами и значениями 0/1. Запишите `df["promo"] = make_promo(df.index)`. Для будущего индекса, в котором ещё нет заказов, функция использует только опубликованное расписание. В этом упражнении сравните на июле модели без признака promo и с ним. Отдельно измерьте ошибку на часах акции 24 июля. Сохраните `rmse_without`, `rmse_with`, `promo_without` и `promo_with` (3 знака).

### setup
```python
import pandas as pd
def make_features(s):
    df = pd.DataFrame({"y": s})
    df["hour"] = df.index.hour
    df["dow"] = df.index.dayofweek
    df["weekend"] = (df["dow"] >= 5).astype(int)
    df["lag_1"] = s.shift(1)
    df["lag_24"] = s.shift(24)
    df["lag_168"] = s.shift(168)
    df["roll_24"] = s.shift(1).rolling(24).mean()
    return df.dropna()
```

### starter
```python
# уже есть: make_features(s)
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
promo_days = pd.to_datetime(["2026-04-17", "2026-05-22", "2026-06-19", "2026-07-24", "2026-08-21"])

def make_promo(index):
    # Верните Series 0/1 с часовыми ключами index; даты известны из promo_days.
    # Акция действует с 10:00 до 20:00 включительно. Будущие orders не нужны.
    pass

future_index = pd.to_datetime(["2026-08-21 09:00", "2026-08-21 10:00", "2026-08-21 20:00", "2026-08-21 21:00"])
# make_promo(future_index) должен дать 0, 1, 1, 0 по этим временным ключам.
# Для текущей таблицы: df["promo"] = make_promo(df.index).
```

### check
```python
import numpy as _np, pandas as _pd
from sklearn.ensemble import HistGradientBoostingRegressor as _H
s0 = _pd.read_csv('app_orders.csv', parse_dates=['datetime'], index_col='datetime')['orders']
s0 = s0[s0.index < '2026-08-01']
pdays = _pd.to_datetime(['2026-04-17', '2026-05-22', '2026-06-19', '2026-07-24', '2026-08-21'])
d = make_features(s0)
d['promo'] = (d.index.normalize().isin(pdays) & (d.index.hour >= 10) & (d.index.hour <= 20)).astype(int)
tr = d.index < '2026-07-01'; y = d['y']
pm = (d.index[~tr].normalize() == _pd.Timestamp('2026-07-24')) & (d.index[~tr].hour >= 10) & (d.index[~tr].hour <= 20)
r = lambda a, b: float(_np.sqrt(((a - b) ** 2).mean()))
c0 = [c for c in d.columns if c not in ('y', 'promo')]
p0 = _H(random_state=0).fit(d.loc[tr, c0], y[tr]).predict(d.loc[~tr, c0])
p1 = _H(random_state=0).fit(d.loc[tr, c0 + ['promo']], y[tr]).predict(d.loc[~tr, c0 + ['promo']])
yt = y[~tr].values
w = {'rmse_without': r(yt, p0), 'rmse_with': r(yt, p1), 'promo_without': r(yt[pm], p0[pm]), 'promo_with': r(yt[pm], p1[pm])}
for k, v in w.items():
    assert close(need(k), round(v, 3), 0.002), f'{k} = {need(k)}, а нужно {round(v, 3)}.'
import numpy as _np, pandas as _pd
def _same_frame(got, expected):
    assert isinstance(got, _pd.DataFrame), 'Сохраните DataFrame.'
    assert set(expected.columns)<=set(got.columns), 'Не хватает заявленных столбцов.'
    assert got.index.is_unique and len(got)==len(expected), 'Проверьте число строк и уникальность дат.'
    assert got.index.sort_values().equals(expected.index.sort_values()), 'Даты результата не совпадают.'
    assert _np.allclose(got.reindex(expected.index)[expected.columns].to_numpy(), expected.to_numpy(), atol=1e-8, rtol=0, equal_nan=True), 'Сверьте все значения по временным ключам.'
import numpy as _np, pandas as _pd
def _same_series(got, expected, atol=1e-8):
    assert isinstance(got, _pd.Series), 'Сохраните Series с исходными ключами.'
    assert got.index.is_unique and len(got)==len(expected), 'Проверьте число строк и уникальность ключей.'
    assert got.index.sort_values().equals(expected.index.sort_values()), 'Ключи/даты результата не совпадают.'
    assert _np.allclose(got.reindex(expected.index).to_numpy(), expected.to_numpy(), atol=atol, rtol=0, equal_nan=True), 'Проверьте значения по каждому ключу/дате.'

_same_frame(need('df'),d)
f=need('make_promo')
dates=_pd.to_datetime(['2026-04-17','2026-05-22','2026-06-19','2026-07-24','2026-08-21'])
future=_pd.DatetimeIndex([day+_pd.Timedelta(hours=h) for day in dates for h in (9,10,20,21)]+[_pd.Timestamp('2026-08-20 10:00'),_pd.Timestamp('2026-08-22 10:00')])
expected=_pd.Series((future.normalize().isin(dates)&(future.hour>=10)&(future.hour<=20)).astype(int),index=future)
_same_series(f(future),expected)
permuted=future[::-1]
_same_series(f(permuted),expected.reindex(permuted))
```

### hint
Признак: `df.index.normalize().isin(promo_days) & (df.index.hour >= 10) & (df.index.hour <= 20)`. `normalize()` обнуляет время, оставляя дату.

### hint
Часы акции в тесте — та же маска для 24 июля; прогнозы обеих моделей сравнивайте на этих часах.

### solution
```python
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
promo_days = pd.to_datetime(["2026-04-17", "2026-05-22", "2026-06-19", "2026-07-24", "2026-08-21"])

def make_promo(index):
    flags = index.normalize().isin(promo_days) & (index.hour >= 10) & (index.hour <= 20)
    return pd.Series(flags.astype(int), index=index)

df = make_features(s)
df["promo"] = make_promo(df.index)
train = df.index < "2026-07-01"
y = df["y"]
base_cols = [c for c in df.columns if c not in ("y", "promo")]

def rmse(a, b):
    return float(np.sqrt(((a - b) ** 2).mean()))

p_without = HistGradientBoostingRegressor(random_state=0).fit(df.loc[train, base_cols], y[train]).predict(df.loc[~train, base_cols])
p_with = HistGradientBoostingRegressor(random_state=0).fit(df.loc[train, base_cols + ["promo"]], y[train]).predict(df.loc[~train, base_cols + ["promo"]])
y_test = y[~train].values
test_idx = df.index[~train]
promo_mask = (test_idx.normalize() == pd.Timestamp("2026-07-24")) & (test_idx.hour >= 10) & (test_idx.hour <= 20)
rmse_without = round(rmse(y_test, p_without), 3)
rmse_with = round(rmse(y_test, p_with), 3)
promo_without = round(rmse(y_test[promo_mask], p_without[promo_mask]), 3)
promo_with = round(rmse(y_test[promo_mask], p_with[promo_mask]), 3)
```

### explain
Сравните две пары ошибок на июле. Первая относится ко всем часам, вторая — только к часам акции 24 июля. В эти часы заранее известный календарь меняет прогноз ещё до первого всплеска заказов.
