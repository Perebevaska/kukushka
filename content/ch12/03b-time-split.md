---
title: "Проверка по времени: хвост ряда и TimeSeriesSplit"
lead: "Оценка прогноза должна воспроизводить работу во времени: обучаем модель на доступном прошлом, проверяем на следующих часах. Сравним маску по дате, `train_test_split(shuffle=False)` и `TimeSeriesSplit`, затем посчитаем ошибки перемешанного и временного разбиений на одних часах."
files: [app_orders.csv]
recap:
  - "Проверка — только по времени: обучение на прошлом, тест на будущем. Для кросс-валидации — `TimeSeriesSplit`."
  - "Отложенная часть для ряда — хвост: `train_test_split(X, y, test_size=0.2, shuffle=False)` на таблице, отсортированной по времени. `stratify` с `shuffle=False` не работает."
  - "Маска по дате и `shuffle=False` оставляют хвост ряда для теста, но могут выбрать разные часы."
  - "Проверьте порядок через `X_tr.index.max() < X_te.index.min()`, затем отдельно проверьте, когда опубликованы обучающие ответы."
  - "`TimeSeriesSplit(gap=...)` пропускает строки между обучением и тестом. На полной сетке `gap=2` даёт три часа между крайними метками."
---

Признаки без утечек мы построили в уроке «Признаки для прогноза ряда». Здесь та же таблица признаков — функция `make_features(s)`: календарь, лаги 1, 24, 168 и среднее за предыдущие сутки. Вопрос теперь другой: как поделить её на обучение и тест, чтобы оценка совпала с тем, что будет в работе.

## Отложенная выборка по времени: маска по дате и `shuffle=False`

Правило одно: модель обучается на прошлом и проверяется на будущем — как будет в работе. Самый простой способ — маска по дате, как в уроке «Признаки для прогноза ряда»: `train = df.index < "2026-07-01"`, всё до июля — обучение, июль (`~train`) — тест. Тест здесь — **хвост** ряда.

Тот же хвост можно отрезать привычной `train_test_split`, если задать долю, а не дату. Но по привычке из глав 6–7 тут легко ошибиться: `train_test_split` по умолчанию **перемешивает** строки.

Игрушечный пример: 10 часов с номерами 0…9, в тест отправляем 30 %, то есть 3 часа.

- С перемешиванием (`random_state=0`) в тест попадают часы 2, 8 и 4. В обучении остаются 9, 1, 6, 7, 3, 0, 5 — и пять из них (3, 5, 6, 7, 9) идут **позже** первого тестового часа 2: модель учится на будущем относительно теста.
- С `shuffle=False` тест — последние три часа 7, 8, 9, обучение — 0…6. Всё обучение раньше теста, как в жизни.

::: figure ts-noshuffle
Десять часов, 30 % в тест. С перемешиванием тестовые часы 2, 8, 4 разбросаны по ряду, и пять обучающих часов идут позже начала теста. С `shuffle=False` тест — хвост ряда.
:::

```python
from sklearn.model_selection import train_test_split

hours = list(range(10))
print("перемешали:  ", train_test_split(hours, test_size=0.3, random_state=0))
print("по времени:  ", train_test_split(hours, test_size=0.3, shuffle=False))
```

Теперь на заказах. Строим те же признаки, что в `make_features(s)`, откладываем 20 % строк и сравниваем две оценки одной и той же модели:

```python
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import HistGradientBoostingRegressor

s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"].loc[:"2026-07-31"]
df = pd.DataFrame({"y": s})
df["hour"], df["dow"] = df.index.hour, df.index.dayofweek
df["weekend"] = (df["dow"] >= 5).astype(int)
for k in (1, 24, 168):
    df[f"lag_{k}"] = s.shift(k)
df["roll_24"] = s.shift(1).rolling(24).mean()
df = df.dropna().sort_index()                       # строки строго по времени
X, y = df.drop(columns="y"), df["y"]

for shuffle in (True, False):
    kw = {"random_state": 0} if shuffle else {}
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, shuffle=shuffle, **kw)
    p = HistGradientBoostingRegressor(random_state=0).fit(X_tr, y_tr).predict(X_te)
    rmse = np.sqrt(((y_te - p) ** 2).mean())
    later = (X_tr.index > X_te.index.min()).sum()   # обучающих часов позже начала теста
    print(f"shuffle={shuffle}: тест с {X_te.index.min():%d.%m %H:%M}, "
          f"обучающих часов из «будущего»: {later}, RMSE = {rmse:.2f}")
```

**Что здесь происходит:**

- `df.dropna().sort_index()` — убираем строки без истории и на всякий случай сортируем по времени: `shuffle=False` берёт **последние строки таблицы**, а не последние даты. Если таблица не отсортирована, «хвост» окажется случайным.
- `train_test_split(..., shuffle=False)` — первые 80 % строк в обучение, последние 20 % в тест. `random_state` тут не нужен: случайности нет.
- `later` — сколько обучающих часов идут позже первого тестового часа. Для честной проверки по времени должно быть 0.

Маска с границей 1 июля отложит весь июль, 744 часа. После расчёта лага 168 остаётся 3 504 строки. `shuffle=False` с `test_size=0.2` отложит 701 час, начиная со 2 июля, 19:00. Выберите способ по тому, какой период вам нужно проверить.

На своих тестовых наборах модель по времени даёт RMSE 4,176, а модель с перемешиванием — 3,656. У второй модели тест начинается 8 марта в 01:00, и 2 802 из 2 803 обучающих часов идут позже этой метки. Изменились и обучающие данные, и состав теста.

В `same-period` сравним прогнозы на 150 общих тестовых часах. В примере порядок меняется: у модели с перемешиванием RMSE 4,185, у временной — 4,178. Перемешивание может исказить оценку в обе стороны. Для оценки будущего выпуска используйте границу по времени и данные, доступные к выпуску.

::: predict
```python static
from sklearn.model_selection import train_test_split
a, b = train_test_split([10, 20, 30, 40, 50], test_size=0.4, shuffle=False)
print(a, b)
```

- [x] `[10, 20, 30] [40, 50]`
- `[40, 50] [10, 20, 30]`
- `[10, 30, 50] [20, 40]`

Почему: без перемешивания первые 60 % строк — обучение, последние 40 % — тест. Порядок внутри частей сохраняется.
:::

::: warn Типичные ошибки
- **`stratify=` вместе с `shuffle=False`.** Получите `ValueError: Stratified train/test split is not implemented for shuffle=False`: стратификация требует перемешивания. Для рядов она и не нужна — доли классов меняются во времени, и это часть задачи.
- **Таблица не по порядку.** После `concat` или `merge` строки могут перепутаться — тогда «хвост» будет случайным набором часов. Перед разбиением — `sort_index()` (или `sort_values("datetime")`) и проверка `X_tr.index.max() < X_te.index.min()`.
- **Лаги после разбиения.** Если считать `shift` отдельно в обучении и тесте, первые часы теста потеряют историю. Для почасовых выпусков можно построить признаки до разделения, если каждая строка использует только доступные ей сведения. Для общего выпуска на сутки у всех его строк одна граница истории.
:::

{{practice: noshuffle, check-order, same-period}}

## Кросс-валидация по времени: TimeSeriesSplit

Одна отложенная часть — один экзамен: на последнем месяце разработки модели могло повезти или не повезти. Когда сравнивают модели или подбирают параметры, нужна кросс-валидация. Обычный KFold для ряда не годится по той же причине, что и перемешивание: в обучение попадут часы после теста. Для рядов есть `TimeSeriesSplit`: каждый фолд обучается на прошлом и проверяется на следующем куске.

::: figure ts-split
`TimeSeriesSplit(n_splits=4)` на часовом ряду марта — июля: обучение растёт, тест всегда идёт после него.
:::

```python
import pandas as pd
from sklearn.model_selection import TimeSeriesSplit

s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"].loc[:"2026-07-31"]
for i, (tr, te) in enumerate(TimeSeriesSplit(n_splits=4).split(s)):
    print(f"фолд {i}: обучение до {s.index[tr[-1]]:%d.%m %H:%M}, тест {s.index[te[0]]:%d.%m %H:%M} — {s.index[te[-1]]:%d.%m %H:%M}")
```

**Что здесь происходит:**

- `TimeSeriesSplit(n_splits=4).split(s)` выдаёт пары массивов номеров строк: `tr` — обучение, `te` — тест.
- `s.index[tr[-1]]` — последний обучающий час, `s.index[te[0]]` и `s.index[te[-1]]` — границы теста. Печатаем с часом (`%d.%m %H:%M`): тест начинается в следующий час после обучения, например обучение до 31.03 15:00, тест с 31.03 16:00. Без часа даты совпали бы, и казалось бы, что фолды перекрываются.

Схема для 4 фолдов (каждый символ — кусок ряда, О — обучение, Т — тест, · — не используется):

```text
фолд 0:  О Т · · ·
фолд 1:  О О Т · ·
фолд 2:  О О О Т ·
фолд 3:  О О О О Т
```

Обучающая часть растёт от фолда к фолду. При обычном разбиении тест идёт сразу после неё. В `cross_val_score` разбиение передают как `cv=TimeSeriesSplit(5)`.

Параметр `gap` задаёт число исключённых строк между обучением и тестом. Допустим, тест и выпуск начинаются в 12:00, а `gap=2` исключает 10:00 и 11:00. На полной часовой сетке последняя обучающая метка — 09:00, расстояние до первой тестовой — три часа. Заказы с меткой 09:00 относятся к интервалу до 10:00. При публикации сразу после закрытия они уже доступны к выпуску в 12:00. При задержке в три часа они поступят в 13:00, поэтому обучающую границу нужно отодвинуть. В `noshuffle` переменная `gap` измеряет разность двух ошибок в заказах за час, а `TimeSeriesSplit(gap=...)` принимает число строк.

::: quiz
Почему для часового ряда нельзя взять обычный `KFold` с перемешиванием?

- [x] В обучении могут оказаться часы позже тестовых
  > Временная оценка воспроизводит выпуск: для обучения используются ответы, которые успели поступить к этому моменту.
- [ ] `KFold` потеряет час при преобразовании индекса в дату
  > `KFold` делит позиции строк. Часовые метки остаются в таблице.
- [ ] У тестовой строки поменяется значение `lag_1`
  > Готовый столбец `lag_1` перемещается вместе с остальными данными своей строки.
- [ ] `KFold` оставит последний фолд без обучающих строк
  > Каждый фолд обучается на остальных частях. Даже без перемешивания это допускает обучение на будущем для ранних фолдов.
:::

{{practice: folds, tscv, month-folds}}

## Практика

## task: noshuffle | Хвост ряда в тест | base

Функция `make_features(s)` уже доступна. Сохраните начало заготовки: оно загружает ряд, создаёт таблицу признаков и определяет `X` и `y`. Допишите решение ниже. Отложите последние 20 % строк функцией `train_test_split(X, y, test_size=0.2, shuffle=False)`, обучите `HistGradientBoostingRegressor(random_state=0)` и сохраните `test_start` — время первой тестовой строки (`Timestamp`) и `rmse_time` — RMSE на тесте (3 знака). Затем повторите с перемешиванием (`random_state=0` вместо `shuffle=False`) — `rmse_shuffled` (3 знака). Для `gap` вычтите RMSE перемешанного теста из RMSE на хвосте, пока обе ошибки ещё имеют полную точность. Затем округлите обе ошибки и их разность до трёх знаков.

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
# Функция make_features(s) уже доступна; следующие строки готовят X и y.
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import HistGradientBoostingRegressor
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"].loc[:"2026-07-31"]
df = make_features(s)
X, y = df.drop(columns="y"), df["y"]

```

### check
```python
import numpy as _np, pandas as _pd
from sklearn.model_selection import train_test_split as _tts
from sklearn.ensemble import HistGradientBoostingRegressor as _H
s0 = _pd.read_csv('app_orders.csv', parse_dates=['datetime'], index_col='datetime')['orders'].loc[:"2026-07-31"]
d = make_features(s0); X0, y0 = d.drop(columns='y'), d['y']
def _r(**kw):
    a, b, c, e = _tts(X0, y0, test_size=0.2, **kw)
    return b.index.min(), float(_np.sqrt(((e - _H(random_state=0).fit(a, c).predict(b)) ** 2).mean()))
t0, rt = _r(shuffle=False)
_, rs = _r(random_state=0)
assert isinstance(need('test_start'), _pd.Timestamp) and need('test_start') == t0, f'test_start = {need("test_start")}. Без перемешивания тест — последние 20 % строк; сохраните метку первой строки как Timestamp: X_test.index.min().'
assert close(need('rmse_time'), rt, 0.002), f'rmse_time = {need("rmse_time")}, а нужно {rt:.3f}. Модель — HistGradientBoostingRegressor(random_state=0), обучение на первых 80 %.'
assert close(need('rmse_shuffled'), rs, 0.002), f'rmse_shuffled = {need("rmse_shuffled")}, а нужно {rs:.3f}. Перемешанное разбиение — random_state=0 без shuffle=False.'
assert close(need('gap'), round(rt - rs, 3), 0.003), f'gap = {need("gap")}: разность rmse_time − rmse_shuffled.'
```

### hint
Два разбиения отличаются одним аргументом: `shuffle=False` в первом и `random_state=0` во втором. Всё остальное — одинаково.

### hint
`X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, shuffle=False)`; первая тестовая строка — `X_te.index.min()`; RMSE — `np.sqrt(((y_te - p) ** 2).mean())`.

### hint
Удобно завернуть обучение и оценку в функцию:

```python
def rmse_for(**kw):
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, **kw)
    p = HistGradientBoostingRegressor(random_state=0).fit(X_tr, y_tr).predict(X_te)
    return X_te.index.min(), float(np.sqrt(((y_te - p) ** 2).mean()))
test_start, time_error = rmse_for(shuffle=False)
...
```

### solution
```python
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import HistGradientBoostingRegressor
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"].loc[:"2026-07-31"]
df = make_features(s)
X, y = df.drop(columns="y"), df["y"]

def rmse_for(**kw):
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, **kw)
    p = HistGradientBoostingRegressor(random_state=0).fit(X_tr, y_tr).predict(X_te)
    return X_te.index.min(), float(np.sqrt(((y_te - p) ** 2).mean()))

test_start, time_error = rmse_for(shuffle=False)
_, shuffled_error = rmse_for(random_state=0)
gap = round(time_error - shuffled_error, 3)
rmse_time, rmse_shuffled = round(time_error, 3), round(shuffled_error, 3)
print(test_start, rmse_time, rmse_shuffled, gap)
```

### explain
Проверьте даты в начале и конце временной выборки. После перемешивания между проверяемыми моментами появляются обучающие строки, недоступные в реальном прогнозе.

## task: check-order | Проверка честности разбиения | warmup

Сохраните начало заготовки: эти строки создают таблицу `X` с индексом-временем. Допишите функцию `is_time_split(X_tr, X_te)`: она возвращает `True`, если все обучающие строки раньше всех тестовых (по индексу-времени), иначе `False`. Примените её к двум разбиениям таблицы `X` с `test_size=0.2`: по времени (`shuffle=False`) — результат в `honest_ok`, с перемешиванием (`random_state=0`) — в `shuffled_ok`. В `n_later` сохраните, сколько обучающих строк перемешанного разбиения имеют метку времени строго позже **самого раннего тестового часа**. Найдите этот час по индексу всего теста независимо от порядка строк.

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
import pandas as pd
from sklearn.model_selection import train_test_split
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"].loc[:"2026-07-31"]
df = make_features(s)
X, y = df.drop(columns="y"), df["y"]

def is_time_split(X_tr, X_te):
    ...

```

### check
```python
import pandas as _pd
from sklearn.model_selection import train_test_split as _tts
f = need('is_time_split')
_i = _pd.date_range('2026-01-01', periods=6, freq='h')
_a = _pd.DataFrame({'v': range(6)}, index=_i)
assert f(_a.iloc[:4], _a.iloc[4:]) is not None, 'is_time_split ничего не возвращает: нужен return.'
assert bool(f(_a.iloc[:4], _a.iloc[4:])) is True, 'Обучение — первые 4 часа, тест — последние 2: функция должна вернуть True.'
assert bool(f(_a.iloc[[0, 1, 5]], _a.iloc[[2, 3, 4]])) is False, 'Час 05:00 в обучении позже тестовых 02:00–04:00: функция должна вернуть False.'
assert bool(f(_a.iloc[[3, 1, 0]], _a.iloc[[5, 4]])) is True, 'Порядок строк внутри частей не важен — сравнивайте максимум обучения и минимум теста.'
_raw = _pd.read_csv('app_orders.csv', parse_dates=['datetime'], index_col='datetime')['orders']
d = make_features(_raw.loc[:'2026-07-31']); X0 = d.drop(columns='y')
a, b = _tts(X0, test_size=0.2, random_state=0)
nl = int((a.index > b.index.min()).sum())
assert need('honest_ok') == True, f'honest_ok = {need("honest_ok")}: разбиение с shuffle=False честное.'
assert need('shuffled_ok') == False, f'shuffled_ok = {need("shuffled_ok")}: перемешанное разбиение кладёт будущее в обучение.'
assert need('n_later') == nl, f'n_later = {need("n_later")}, а нужно {nl}: (X_tr.index > X_te.index.min()).sum() для перемешанного разбиения.'
assert bool(f(_a.iloc[[5,0]],_a.iloc[[4,3]])) is False, 'Порядок внутри частей не важен: max(train)=05:00 позже min(test)=03:00.'
assert bool(f(_a.iloc[[0,1]],_a.iloc[[1,2]])) is False, 'Одинаковая временная метка в train и test не удовлетворяет условию «раньше».'
```

### hint
Все обучающие строки раньше всех тестовых — значит, самая поздняя обучающая раньше самой ранней тестовой: `X_tr.index.max() < X_te.index.min()`.

### hint
Два разбиения: `train_test_split(X, test_size=0.2, shuffle=False)` и `train_test_split(X, test_size=0.2, random_state=0)` — каждое возвращает пару `X_tr, X_te`. Сравнение даёт `numpy.bool_`; для печати и проверки удобно обернуть в `bool(...)`.

### solution
```python
import pandas as pd
from sklearn.model_selection import train_test_split
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"].loc[:"2026-07-31"]
df = make_features(s)
X, y = df.drop(columns="y"), df["y"]

def is_time_split(X_tr, X_te):
    return bool(X_tr.index.max() < X_te.index.min())

X_tr, X_te = train_test_split(X, test_size=0.2, shuffle=False)
honest_ok = is_time_split(X_tr, X_te)
X_tr_s, X_te_s = train_test_split(X, test_size=0.2, random_state=0)
shuffled_ok = is_time_split(X_tr_s, X_te_s)
n_later = int((X_tr_s.index > X_te_s.index.min()).sum())
print(honest_ok, shuffled_ok, n_later, len(X_tr_s))
```

### explain
В последовательном разбиении все метки обучения раньше первой тестовой. После перемешивания самый ранний час в тесте — 8 марта 01:00, позже неё 2 802 из 2 803 обучающих строк. Сравнение максимума обучающих дат с минимумом тестовых проверяет границу частей. Порядок внутри каждой части проверьте отдельно.

## task: same-period | Тот же период — другая оценка | plus

Используйте часовые записи по 31 июля включительно. Обучите `HistGradientBoostingRegressor(random_state=0)` на двух разбиениях `test_size=0.2`, по времени (`shuffle=False`) и с перемешиванием (`random_state=0`). Сохраните `rmse_time` и `rmse_shuffled` (3 знака). У перемешанной модели отберите тестовые строки с метками от начала временного теста. Сохраните `n_tail` — их число и `rmse_shuffled_tail` — RMSE на них (3 знака). Вычислите две разности до округления: `part_period = rmse_shuffled_tail - rmse_shuffled` и `part_shuffle = rmse_time - rmse_shuffled_tail`. Сохраните обе с точностью до трёх знаков.

Теперь сравните обе модели на одних часах. Соберите `paired` — DataFrame с часовыми метками пересечения в индексе и двумя столбцами прогнозов, `time` и `shuffled`. В `paired_rmse` запишите словарь с теми же двумя ключами и RMSE в заказах за час, округлённой до трёх знаков. Используйте факты для тех же меток.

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
from sklearn.model_selection import train_test_split
from sklearn.ensemble import HistGradientBoostingRegressor
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"].loc[:"2026-07-31"]
df = make_features(s)
X, y = df.drop(columns="y"), df["y"]

```

### check
```python
import numpy as _np, pandas as _pd
from sklearn.model_selection import train_test_split as _tts
from sklearn.ensemble import HistGradientBoostingRegressor as _H
_raw = _pd.read_csv('app_orders.csv', parse_dates=['datetime'], index_col='datetime')['orders']
d = make_features(_raw.loc[:'2026-07-31'])
X0, y0 = d.drop(columns='y'), d['y']
_r = lambda a, b: float(_np.sqrt(((a - b) ** 2).mean()))
a, b, c, e = _tts(X0, y0, test_size=0.2, shuffle=False)
_time_pred = _pd.Series(_H(random_state=0).fit(a, c).predict(b), index=b.index)
rt = _r(e, _time_pred)
t0 = b.index.min()
a, b, c, e = _tts(X0, y0, test_size=0.2, random_state=0); pb = _H(random_state=0).fit(a, c).predict(b); rs = _r(e, pb)
m = b.index >= t0; rtail = _r(e[m], pb[m])
assert close(need('rmse_time'), round(rt, 3), 0.002) and close(need('rmse_shuffled'), round(rs, 3), 0.002), f'rmse_time, rmse_shuffled = {need("rmse_time")}, {need("rmse_shuffled")}, а нужно {round(rt, 3)}, {round(rs, 3)}.'
_n_tail = need('n_tail')
assert isinstance(_n_tail, (int, float, _np.integer, _np.floating)) and _n_tail == m.sum(), f'n_tail = {_n_tail}, а нужно {int(m.sum())}: посчитайте тестовые строки перемешанного разбиения с меткой от начала временного теста.'
assert close(need('rmse_shuffled_tail'), round(rtail, 3), 0.002), f'rmse_shuffled_tail = {need("rmse_shuffled_tail")}, а нужно {round(rtail, 3)}.'
assert close(need('part_period'), round(rtail - rs, 3), 0.004) and close(need('part_shuffle'), round(rt - rtail, 3), 0.004), f'part_period, part_shuffle = {need("part_period")}, {need("part_shuffle")}, а нужно {round(rtail - rs, 3)}, {round(rt - rtail, 3)}.'
_common = b.index[m]
_expected = _pd.DataFrame({'time': _time_pred.loc[_common], 'shuffled': pb[m]}, index=_common)
_pair = need('paired')
assert isinstance(_pair, _pd.DataFrame) and _pair.columns.is_unique and set(_expected) == set(_pair), 'paired: дайте по одному столбцу прогнозов time и shuffled.'
assert _pair.index.is_unique and _pair.index.sort_values().equals(_common.sort_values()), 'paired: оставьте часы, которые попали в обе тестовые выборки, по одной строке на час.'
_metrics = need('paired_rmse', dict)
for _column in _expected:
    assert _np.allclose(_pair.loc[_common, _column], _expected[_column], rtol=1e-6, atol=1e-6), f'paired/{_column}: свяжите прогноз каждого часа с его исходной меткой.'
    assert _column in _metrics and close(_metrics[_column], round(_r(y0.loc[_common], _expected[_column]), 3), .00051), f'paired_rmse/{_column}: посчитайте RMSE на одних и тех же часах для обеих моделей.'
```

### hint
Предсказания перемешанной модели сохраните в переменную, а не только RMSE: понадобятся строки по маске. Маска периода — `X_te_s.index >= test_start`, где `test_start = X_te.index.min()` у честного разбиения.

### hint
RMSE на части строк: `np.sqrt(((y_te_s[mask] - p_s[mask]) ** 2).mean())`. Маска — массив `True/False`, им можно отбирать и Series, и массив предсказаний.

### solution
```python
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import HistGradientBoostingRegressor
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"].loc[:"2026-07-31"]
df = make_features(s)
X, y = df.drop(columns="y"), df["y"]

def rmse(a, b):
    return float(np.sqrt(((a - b) ** 2).mean()))

X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, shuffle=False)
p = HistGradientBoostingRegressor(random_state=0).fit(X_tr, y_tr).predict(X_te)
time_error = rmse(y_te, p)
test_start = X_te.index.min()

X_tr_s, X_te_s, y_tr_s, y_te_s = train_test_split(X, y, test_size=0.2, random_state=0)
p_s = HistGradientBoostingRegressor(random_state=0).fit(X_tr_s, y_tr_s).predict(X_te_s)
shuffled_error = rmse(y_te_s, p_s)

tail = X_te_s.index >= test_start
n_tail = int(tail.sum())
tail_error = rmse(y_te_s[tail], p_s[tail])
part_period = round(tail_error - shuffled_error, 3)
part_shuffle = round(time_error - tail_error, 3)
rmse_time = round(time_error, 3)
rmse_shuffled = round(shuffled_error, 3)
rmse_shuffled_tail = round(tail_error, 3)
paired = pd.concat([
    pd.Series(p, index=X_te.index, name="time"),
    pd.Series(p_s, index=X_te_s.index, name="shuffled"),
], axis=1, join="inner")
paired_rmse = {name: round(rmse(y.loc[paired.index], paired[name]), 3) for name in paired}
print(rmse_time, rmse_shuffled, n_tail, rmse_shuffled_tail, part_period, part_shuffle)
print(paired_rmse)
```

### explain
У последовательной модели `rmse_time` рассчитана на всём хвосте, а у перемешанной `rmse_shuffled_tail` только на части этих часов. Поэтому разность этих двух чисел не измеряет изолированный эффект перемешивания. На 150 общих часах состав строк одинаков. Сравните две ошибки из paired_rmse. Обучающие наборы различались, и вывод относится к этим 150 часам.

## task: folds | Границы фолдов | warmup

Разбейте часовой ряд `s` с помощью `TimeSeriesSplit(n_splits=4)`. Сохраните `train_sizes` — список длин обучающей части в каждом фолде и `test_starts` — список первых тестовых часов (значения индекса `s`). Проверьте себя: каждый тест должен начинаться ровно через час после конца своего обучения.

### starter
```python
import pandas as pd
from sklearn.model_selection import TimeSeriesSplit
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"].loc[:"2026-07-31"]

```

### check
```python
import pandas as _pd
from sklearn.model_selection import TimeSeriesSplit as _TS
s0 = _pd.read_csv('app_orders.csv', parse_dates=['datetime'], index_col='datetime')['orders'].loc[:"2026-07-31"]
sp = list(_TS(n_splits=4).split(s0))
ws = [int(len(a)) for a, b in sp]; wt = [s0.index[b[0]] for a, b in sp]
gs = [int(v) for v in need('train_sizes')]
assert gs == ws, f'train_sizes = {gs}, а нужно {ws}: длина tr в каждом фолде.'
gt = [_pd.Timestamp(v) for v in need('test_starts')]
assert gt == wt, f'test_starts = {[str(v) for v in gt]}, а нужно {[str(v) for v in wt]}: s.index[te[0]].'
```

### hint
Цикл `for tr, te in TimeSeriesSplit(n_splits=4).split(s):` — `tr` и `te` здесь номера строк.

### hint
Длина обучения — `len(tr)`, первый тестовый час — `s.index[te[0]]`.

### solution
```python
import pandas as pd
from sklearn.model_selection import TimeSeriesSplit
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"].loc[:"2026-07-31"]

train_sizes, test_starts = [], []
for tr, te in TimeSeriesSplit(n_splits=4).split(s):
    train_sizes.append(len(tr))
    test_starts.append(s.index[te[0]])
print(train_sizes, test_starts)
```

### explain
На сыром ряду марта–июля в обучении 736, 1 470, 2 204 и 2 938 часов. Четыре теста по 734 часа начинаются 31 марта в 16:00, 1 мая в 06:00, 31 мая в 20:00 и 1 июля в 10:00. Последняя метка — 31 июля 23:00. Разбиение по номерам строк может разрезать день. Для целых календарных месяцев удобно задавать границы по дате.

## task: tscv | Кросс-валидация по времени | plus

Оцените бустинг на всех признаках `make_features(s)` кросс-валидацией `TimeSeriesSplit(n_splits=5)` по RMSE (`scoring="neg_root_mean_squared_error"`). Сохраните `scores` — RMSE на фолдах (положительные числа, 2 знака) и `mean_rmse` (3 знака). Затем посчитайте то же с обычным `KFold(5, shuffle=True, random_state=0)` — `mean_rmse_kfold` (3 знака).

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
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import TimeSeriesSplit, KFold, cross_val_score
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"].loc[:"2026-07-31"]
df = make_features(s)
X, y = df.drop(columns="y"), df["y"]

```

### check
```python
import pandas as _pd
from sklearn.ensemble import HistGradientBoostingRegressor as _H
from sklearn.model_selection import TimeSeriesSplit as _TS, KFold as _KF, cross_val_score as _cvs
s0 = _pd.read_csv('app_orders.csv', parse_dates=['datetime'], index_col='datetime')['orders'].loc[:"2026-07-31"]
d = make_features(s0); X0, y0 = d.drop(columns='y'), d['y']
a = -_cvs(_H(random_state=0), X0, y0, cv=_TS(n_splits=5), scoring='neg_root_mean_squared_error')
b = -_cvs(_H(random_state=0), X0, y0, cv=_KF(5, shuffle=True, random_state=0), scoring='neg_root_mean_squared_error')
assert [round(float(v), 2) for v in need('scores')] == [round(float(v), 2) for v in a], f'scores = {need("scores")}, а нужно {a.round(2)}.'
assert close(need('mean_rmse'), round(a.mean(), 3), 0.002), f'mean_rmse = {need("mean_rmse")}.'
assert close(need('mean_rmse_kfold'), round(b.mean(), 3), 0.002), f'mean_rmse_kfold = {need("mean_rmse_kfold")}.'
```

### hint
Разбиение задаётся объектом: `cv=TimeSeriesSplit(n_splits=5)`.

### hint
`cross_val_score` возвращает отрицательные значения для `neg_...` — поменяйте знак.

### solution
```python
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import TimeSeriesSplit, KFold, cross_val_score
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"].loc[:"2026-07-31"]
df = make_features(s)
X, y = df.drop(columns="y"), df["y"]

raw = -cross_val_score(HistGradientBoostingRegressor(random_state=0), X, y,
                       cv=TimeSeriesSplit(n_splits=5), scoring="neg_root_mean_squared_error")
scores = [round(float(v), 2) for v in raw]
mean_rmse = round(raw.mean(), 3)
kf = -cross_val_score(HistGradientBoostingRegressor(random_state=0), X, y,
                      cv=KFold(5, shuffle=True, random_state=0), scoring="neg_root_mean_squared_error")
mean_rmse_kfold = round(kf.mean(), 3)
```

### explain
Сопоставьте ошибки KFold и TimeSeriesSplit. Для каждого фолда проверьте, имелись ли обучающие строки позже момента выпуска. Разрыв оценок зависит и от того, какие части ряда попали в проверку.

## task: month-folds | Тесты по месяцам | plus

`TimeSeriesSplit` режет ряд по номерам строк, а отчитываться удобнее по месяцам. Сделайте проверку «по месяцам» вручную: для каждого из месяцев май, июнь, июль обучите `HistGradientBoostingRegressor(random_state=0)` на всех строках таблицы до начала месяца и проверьте на строках этого месяца. Сохраните словари с ключами `"05"`, `"06"`, `"07"`: `month_rmse` — RMSE (3 знака), `month_mean` — среднее число заказов в час в тесте (2 знака) и `rel_error` — отношение RMSE к среднему (3 знака).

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
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"].loc[:"2026-07-31"]
df = make_features(s)
X, y = df.drop(columns="y"), df["y"]

```

### check
```python
import numpy as _np, pandas as _pd
from sklearn.ensemble import HistGradientBoostingRegressor as _H
_raw = _pd.read_csv('app_orders.csv', parse_dates=['datetime'], index_col='datetime')['orders']
d = make_features(_raw.loc[:'2026-07-31']); X0, y0 = d.drop(columns='y'), d['y']
w_r, w_m, w_e = {}, {}, {}
for k in ('05', '06', '07'):
    st = _pd.Timestamp(f'2026-{k}-01'); en = st + _pd.offsets.MonthBegin(1)
    tr = X0.index < st; te = (X0.index >= st) & (X0.index < en)
    p = _H(random_state=0).fit(X0[tr], y0[tr]).predict(X0[te]); r = float(_np.sqrt(((y0[te] - p) ** 2).mean()))
    w_r[k], w_m[k], w_e[k] = round(r, 3), round(float(y0[te].mean()), 2), round(r / float(y0[te].mean()), 3)
g_r, g_m, g_e = need('month_rmse', dict), need('month_mean', dict), need('rel_error', dict)
assert sorted(g_r) == ['05', '06', '07'], f'Ключи month_rmse: {sorted(g_r)}, а нужны "05", "06", "07".'
assert all(close(g_m[k], w_m[k], 0.006) for k in w_m), f'month_mean = {g_m}, а нужно {w_m}: среднее y в строках месяца.'
assert all(close(g_r[k], w_r[k], 0.002) for k in w_r), f'month_rmse = {g_r}, а нужно {w_r}: обучение — все строки до 1-го числа месяца, тест — строки месяца.'
assert all(close(g_e[k], w_e[k], 0.002) for k in w_e), f'rel_error = {g_e}, а нужно {w_e}.'
```

### hint
Границы месяца: `start = pd.Timestamp("2026-06-01")`, конец — `start + pd.offsets.MonthBegin(1)` (1 июля). Маски: `train = X.index < start`, `test = (X.index >= start) & (X.index < end)`.

### hint
Цикл по `["05", "06", "07"]`, внутри — `pd.Timestamp(f"2026-{m}-01")`, обучение на `X[train]`, предсказание на `X[test]` и три числа в три словаря.

### solution
```python
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"].loc[:"2026-07-31"]
df = make_features(s)
X, y = df.drop(columns="y"), df["y"]

month_rmse, month_mean, rel_error = {}, {}, {}
for m in ["05", "06", "07"]:
    start = pd.Timestamp(f"2026-{m}-01")
    end = start + pd.offsets.MonthBegin(1)
    train = X.index < start
    test = (X.index >= start) & (X.index < end)
    p = HistGradientBoostingRegressor(random_state=0).fit(X[train], y[train]).predict(X[test])
    r = float(np.sqrt(((y[test] - p) ** 2).mean()))
    month_rmse[m] = round(r, 3)
    month_mean[m] = round(float(y[test].mean()), 2)
    rel_error[m] = round(r / float(y[test].mean()), 3)
print(month_rmse, month_mean, rel_error)
```

### explain
Сравните абсолютную и относительную ошибки мая, июня и июля. Укажите месяц с наибольшей ошибкой в заказах и проверьте, сохранится ли ранжирование после деления на средний спрос.
