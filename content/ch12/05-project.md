---
title: "Проект: сколько бариста поставить на смену"
files: [app_orders.csv]
lead: "В 20:00 менеджер кофейни составляет план на завтра. Выпустите 24 почасовых прогноза по доступной истории, проверьте точность за август и выберите план по стоимости."
recap:
  - "Запишите правила до просмотра факта. При выпуске в 20:00 последний завершённый час имеет метку 19:00."
  - "Выпуск содержит все 24 целевых часа. Сохраните прогнозы с пустым y и присоедините наблюдения позже по часовым меткам."
  - "На 744 часах проверяют RMSE прогноза заказов. На общих 496 рабочих часах сравнивают ошибки прогнозов и стоимость двух планов."
  - "Число недостающих и лишних бариста-часов умножают на разные ставки. Для пилота выбор может измениться при других ставках."
---

## Задача

> График смен на выдаче заказов из приложения составляем накануне к 20:00 на весь следующий день. Сейчас берём среднее за этот же час за четыре прошлые недели.
>
> Нужен прогноз с августовской RMSE не выше 4,3 заказа в час и ниже RMSE действующего правила. На выдаче один бариста успевает около шести заказов в час. Каждый час с 07:00 по 22:00 включительно должен дежурить хотя бы один человек.
>
> *Операционный менеджер*

Для самостоятельной работы скачайте [шаблон почасового плана](../notebooks/ch12-project-template.ipynb). Положите `app_orders.csv` в папку `data/` рядом с блокнотом. В браузере короткий маршрут состоит из четырёх обязательных карточек. В блокноте вы сможете отдельно запустить выпуск на 1 августа и продолжить с ним работу.

## Зафиксируйте правила до факта

Запишите дату выбора, прогнозы для сравнения, критерий менеджера, мощность бариста и рабочие часы. Возьмите две пары ставок. В первой за один недостающий бариста-час платим 3 условные единицы, за лишний — 1. Во второй оба стоят по 1. Примените обе пары к уже сохранённым планам.

Метка часа — его начало. В 20:00 час 19:00–20:00 завершился, а час 20:00–21:00 только начался. Поэтому для первой июльской модели, обученной 30 июня в 20:00, доступны ответы по 30 июня 19:00 включительно. В 20:00 31 июля доступны 740 июльских ответов, включая час с меткой 19:00. На них оценивают действующее правило и при желании выбирают семейство. На известных ответах марта–июля можно обучить модель для первого августовского выпуска. Августовские ответы пригодятся для итоговой проверки.

Для прогноза берём среднее за тот же час четырёх прошлых недель и модель на среднее. В главе 8 классификатор на бустинге прогнозировал вероятность покупки. Здесь обучите регрессор через `fit(X, y)`, а `predict(X)` вернёт прогноз числа заказов за каждый час. Для короткого маршрута параметры бустинга уже заданы в карточке финальной проверки.

{{practice: split, baseline}}

### Выбор модели по желанию

Сравните четыре модели на одних известных июльских ответах. Затем попробуйте сетку параметров бустинга на трёх ранних фолдах. Если проверка начинается в 12:00 и исключены часы 10:00 и 11:00, последняя обучающая метка — 09:00. Между границами три часа, пропущены две строки. Так же при `TimeSeriesSplit(n_splits=3, gap=28)` на регулярной сетке между границами 29 часов. Для фолдов проекта это достаточный разрыв, чтобы в обучение вошли только доступные к соответствующему выпуску ответы.

::: figure ts-project-split
Выбор семейства использует известный срез июля. Подбор параметров использует три временных фолда внутри доступной истории. Август отведён для итоговой оценки.
:::

{{practice: select, grid}}

## Выпустите прогноз на 24 часа

Для первого августовского плана отметьте три точки. Выпуск — 31 июля в 20:00. Последняя доступная метка — 31 июля в 19:00. Самая дальняя цель — 1 августа в 23:00. От последней известной метки до неё 28 часов. Лаг 24 для этой цели обращается к сегодняшним 23:00, поэтому в модели на весь день используем лаги 48 и 168. Скользящее среднее за 24 часа сдвигаем на 28 часов. У самой дальней цели конец окна приходится на 19:00 31 июля.

Календарные признаки известны заранее. Маркетинг передал учебный календарь акций на 17 апреля, 22 мая, 19 июня, 24 июля и 21 августа 2026 года. Акция действует каждый час с 10:00 по 20:00 включительно в эти даты. Для `mean4w` в начале ряда берём среднее из доступных сопоставимых часов, пока исторических недель меньше четырёх. На августовских данных у каждой целевой строки есть четыре таких часа.

1. В блокноте запустите ячейки до сохранения первого выпуска. Продлите регулярную часовую сетку до 1 августа 23:00. Оставьте `y` пустым от момента выпуска, включая четыре промежуточные строки до полуночи.
2. Постройте признаки и выберите по меткам 24 строки на завтра. Проверьте заполненность признаков отдельно от `y`. Например, при соединении по часовым меткам известный ноль остаётся нулём, а отсутствие записи оставляет пропуск. У `y` всех 24 строк значения пока пустые.
3. Сохраните 24 прогноза с временем выпуска и целевым часом. Попробуйте выпуск на следующие сутки в то же время и проверьте, что появились ровно 24 новые целевые метки.
4. Для проверки августа повторите выпуск каждый день с обновлённым срезом истории. Оставляйте модель, календарь и ставки, зафиксированные к первому выпуску.

## Проверьте прогнозы и стоимость

Объедините сохранённые выпуски. Проверьте, что есть ровно 744 разных целевых часа августа. Только после этого присоедините факт по целевой метке. Измерьте RMSE обоих прогнозов на всех 744 часах и проверьте обе части требования менеджера. В карточке уже подготовлена таблица с августовскими признаками, доступными к каждому выпуску. Вы обучите модель на известной к 31 июля 20:00 истории, используете её на всём тесте и проверите ошибку.

{{practice: final}}

Для сравнения штата используйте одну и ту же выборку из 496 рабочих часов. Снова покажите RMSE обоих прогнозов, теперь на этих часах. Затем переведите каждый прогноз и каждый факт в людей. В рабочий час разделите заказы на 6, округлите вверх и поставьте минимум одного бариста. Например, шесть заказов требуют одного человека, семь — двух. В расписании на остальное время поставьте ноль.

Вычислите для каждого плана число часов с нехваткой и отдельно объём нехватки. Если на час нужны четверо и назначены двое, это один час с нехваткой и два недостающих бариста-часа. Посчитайте также суммарные лишние бариста-часы. Для каждой пары ставок умножьте нехватку и избыток на их цены и сложите. RMSE измеряет ошибку прогноза в заказах за час. Стоимость измеряет последствия решения о штате в условных единицах.

{{practice: staffing}}

### Письмо менеджеру

В трёх коротких предложениях сообщите, выполняет ли прогноз на среднее условия менеджера на 744 часах, какой из двух планов вы предложите для пилота и что изменилось при равных ставках. Приведите период, рабочие часы, норматив, нехватку и избыток обоих планов и стоимость. Назовите ограничения расчёта. Для назначения конкретных смен потребуются данные о доступности сотрудников, длительности смен и перерывах. Производительность и стоимость нехватки и избытка заказчик сможет оценить в пилоте.

## После проекта

### Перенос на колл-центр

Смену с 09:00 до 13:00 сократили на час, начало прежнее. Диспетчер назначает на всю смену двух или трёх операторов. Один оператор принимает 6 звонков в час. Даже при нулевом спросе нужен один дежурный. В сопоставимый день с 08:00 по 13:00 включительно поступило по часам 17, 13, 0, 10, 17 и 24 звонка. Метка часа — его начало. Звонки между часами не переносятся.

Дефицит операторо-часа стоит 300 условных единиц, избыток — 100. Какие часы войдут в расчёт? Выберите состав и найдите цену дефицита, при которой оба плана стоят одинаково. Какие данные диспетчер сможет использовать для выпуска завтрашнего плана?

### Ещё один план по квантилю 0,8

Если нехватка сотрудника обходится дорого, добавьте прогноз верхнего квантиля. Регрессор с `loss="quantile", quantile=0.8` оценивает условный 80-й процентиль спроса по тем же признакам. В примере с десятью прошлыми пятницами спрос составил 12, 14, 15, 15, 16, 17, 18, 19, 21 и 24 заказа. Среднее 17,1 даёт план на трёх бариста, эмпирический квантиль 19,4 — на четырёх. По тем же наблюдениям можно отдельно сосчитать покрытие прогноза заказов и обеспеченность людьми после округления.

Проверьте фактическое покрытие и стоимость нового плана на тех же часах. Сохраните вывод для прогноза на среднее по критерию RMSE и отдельный вывод для плана по квантилю по обеим парам ставок.

::: quiz
Как проверить, подходит ли план по квантилю 0,8 для пилота?

- [x] Сравнить стоимость планов на одних рабочих часах
  > Умножьте нехватку и избыток на заранее заданные ставки. Более дорогая нехватка сама по себе не гарантирует выбор плана по этому квантилю.
- [ ] Выбрать прогноз с меньшей RMSE на рабочих часах
  > RMSE оценивает ошибку в заказах за час. Стоимость зависит от нехватки и избытка бариста-часов.
- [ ] Взять план, если квантиль в настройках модели равен 0,8
  > Проверьте фактическое покрытие и результат после округления. Уровень квантиля задан при обучении.
- [ ] Сравнить долю рабочих часов с нехваткой у каждого плана
  > Доля считает часы с нехваткой. Для стоимости нужны объём нехватки в этих часах и объём избытка.
:::

{{practice: quantile}}

## task: split | Шаг 1. Разбиение по времени | base

Функция `make(s)` из подготовки строит признаки, а заготовка читает почасовой ряд `s`. Постройте `df = make(s)`, выделите признаки `X` и фактический спрос `y`. Сохраните три логические маски по календарю: `train` (до 1 июля), `valid` (весь июль), `test` (весь август) и словарь `sizes` с числом строк в каждой части. Ключи словаря — `"train"`, `"valid"` и `"test"`.

Для Series в масках сохраняйте часовые метки. Для списка или массива порядок должен совпадать с `y`. Это деление по месяцам. В следующих карточках дополнительно ограничьте обучение и оценку известными к выпуску ответами.

### setup
```python
import pandas as pd
_promo_days = pd.to_datetime(["2026-04-17", "2026-05-22", "2026-06-19", "2026-07-24", "2026-08-21"])
def make(s):
    s = s.asfreq("h")
    df = pd.DataFrame({"y": s})
    df["hour"] = df.index.hour
    df["dow"] = df.index.dayofweek
    df["weekend"] = (df["dow"] >= 5).astype(int)
    df["promo"] = (df.index.normalize().isin(_promo_days) & (df.index.hour >= 10) & (df.index.hour <= 20)).astype(int)
    for k in (48, 168):
        df[f"lag_{k}"] = s.shift(k)
    df["roll"] = s.shift(28).rolling(24).mean()
    df["mean4w"] = pd.concat([s.shift(168 * k) for k in range(1, 5)], axis=1).mean(axis=1)
    return df.dropna(subset=df.columns.drop("y"))
```

### starter
```python
# уже есть: make(s) — таблица признаков для прогноза на завтра
import pandas as pd
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]

```

### check
```python
import pandas as _pd
s0 = _pd.read_csv('app_orders.csv', parse_dates=['datetime'], index_col='datetime')['orders']
d = make(s0)
w = {'train': int((d.index < '2026-07-01').sum()), 'valid': int(((d.index >= '2026-07-01') & (d.index < '2026-08-01')).sum()), 'test': int((d.index >= '2026-08-01').sum())}
assert dict(need('sizes')) == w, f'sizes = {need("sizes")}, а нужно {w}.'
_X = need('X'); _y = need('y')
_features = d.drop(columns='y')
assert isinstance(_X, _pd.DataFrame) and _X.index.equals(d.index), 'У X сохраните часовой индекс исходной таблицы.'
assert _X.columns.is_unique and set(_X.columns) == set(_features.columns), 'Сверьте имена признаков X. Целевой столбец y хранится отдельно.'
import numpy as _np
assert isinstance(_y, _pd.Series) and _y.index.equals(d.index), 'Сохраните часовые метки исходных ответов y.'
assert all(_pd.api.types.is_numeric_dtype(t) for t in _X.dtypes) and _pd.api.types.is_numeric_dtype(_y.dtype), 'Признаки и спрос должны быть числовыми.'
assert _np.allclose(_X.loc[:, _features.columns], _features, rtol=0, atol=1e-8) and _np.allclose(_y, d['y'], rtol=0, atol=1e-8), 'Сверьте все значения признаков и меток по каждому часу.'
for _name, _mask in [('train',d.index<'2026-07-01'),('valid',(d.index>='2026-07-01')&(d.index<'2026-08-01')),('test',d.index>='2026-08-01')]:
    _submitted = need(_name)
    if isinstance(_submitted, _pd.Series):
        assert _submitted.index.is_unique and _submitted.index.sort_values().equals(d.index), f'{_name}: привяжите по одному значению к каждой часовой метке.'
        _submitted = _submitted.reindex(d.index)
    _submitted = _pd.Series(_submitted)
    assert _pd.api.types.is_bool_dtype(_submitted.dtype) and not _submitted.isna().any(), f'{_name}: для каждого часа нужна логическая маска без пропусков.'
    assert _submitted.tolist() == _mask.tolist(), f'{_name}: проверьте значение маски напротив даты каждого часа.'
_hidden=s0.copy(); _hidden.loc[_hidden.index>='2026-07-31 20:00']=float('nan')
_future=make(_hidden).loc['2026-08-01':'2026-08-01 23:00']
assert len(_future)==24 and _future.drop(columns='y').notna().all().all(), 'make должен строить 24 будущие строки без y на 1 августа.'
import numpy as _np, pandas as _pd
def _same_frame(got, expected):
    assert isinstance(got, _pd.DataFrame), 'Сохраните DataFrame.'
    assert set(expected.columns)<=set(got.columns), 'Не хватает заявленных столбцов.'
    assert got.index.is_unique and len(got)==len(expected), 'Проверьте число строк и уникальность дат.'
    assert got.index.sort_values().equals(expected.index.sort_values()), 'Даты результата не совпадают.'
    assert _np.allclose(got.reindex(expected.index)[expected.columns].to_numpy(), expected.to_numpy(), atol=1e-8, rtol=0, equal_nan=True), 'Сверьте все значения по временным ключам.'

_same_frame(need('df'),d)
```

### hint
Таблица признаков — `df = make(s)`, ответ — `y = df["y"]`, признаки — `X = df.drop(columns="y")`.

### hint
Маски — сравнения индекса со строками-датами: `df.index < "2026-07-01"`. Июль: `(df.index >= "2026-07-01") & (df.index < "2026-08-01")`.

### hint
Размеры — `int(train.sum())` и т. д.: сумма `True` в маске — число строк.

### solution
```python
import pandas as pd
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]

df = make(s)
X, y = df.drop(columns="y"), df["y"]
train = df.index < "2026-07-01"
valid = (df.index >= "2026-07-01") & (df.index < "2026-08-01")
test = df.index >= "2026-08-01"
sizes = {"train": int(train.sum()), "valid": int(valid.sum()), "test": int(test.sum())}
```

### explain
Для временного ряда части берутся по времени, а не случайно: обучение — март–июнь (2760 часов), валидация — июль (744 часа = 31 × 24), тест — август (744 часа). Случайное разбиение позволило бы модели «подсмотреть» соседние часы из будущего, и оценка вышла бы завышенной. Обучение начинается с 8 марта, а не с 1-го: первую неделю съедают лаги. Валидация нужна для выбора модели и параметров, тест — только для финальной проверки один раз.

## task: baseline | Шаг 2. Ориентир на июле | base

В `df` и `y` есть весь июль. К 20:00 31 июля завершились только 740 июльских часов, последний помечен 19:00. На этих часах посчитайте RMSE действующего правила `mean4w`. Сохраните `rmse_base` с тремя знаками после запятой и логическое значение `base_meets`, которое показывает, укладывается ли июльская ошибка в 4,3 заказа в час.

В заготовке есть маска `valid_score`. Можно выбрать те же часы срезом по меткам. Проверка оценивает два результата и пересчитывает их с другими значениями заказов. Требование менеджера относится к августу, его проверим в шаге 4.

### setup
```python
import pandas as pd
_promo_days = pd.to_datetime(["2026-04-17", "2026-05-22", "2026-06-19", "2026-07-24", "2026-08-21"])
def make(s):
    s = s.asfreq("h")
    df = pd.DataFrame({"y": s})
    df["hour"] = df.index.hour
    df["dow"] = df.index.dayofweek
    df["weekend"] = (df["dow"] >= 5).astype(int)
    df["promo"] = (df.index.normalize().isin(_promo_days) & (df.index.hour >= 10) & (df.index.hour <= 20)).astype(int)
    for k in (48, 168):
        df[f"lag_{k}"] = s.shift(k)
    df["roll"] = s.shift(28).rolling(24).mean()
    df["mean4w"] = pd.concat([s.shift(168 * k) for k in range(1, 5)], axis=1).mean(axis=1)
    return df.dropna(subset=df.columns.drop("y"))
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
df = make(s)
X, y = df.drop(columns="y"), df["y"]
train = df.index < "2026-07-01"
valid = (df.index >= "2026-07-01") & (df.index < "2026-08-01")
test = df.index >= "2026-08-01"
```

### starter
```python
# уже есть: df, X, y и маски train, valid, test
import numpy as np
valid_score = (valid & (y.index < "2026-07-31 20:00") & y.notna())
# rmse_base — 740 известных июльских часов; base_meets не является приёмкой августа.
```

### check
```python
import numpy as _np
import pandas as _pd
_source = _pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]

def _baseline_score(frame):
    july = frame.loc["2026-07-01":"2026-07-31 19:00"]
    return float(_np.sqrt(((july["y"] - july["mean4w"]) ** 2).mean()))

_expected = _baseline_score(make(_source))
assert close(need("rmse_base"), round(_expected, 3), 0.0005), "Посчитайте RMSE для mean4w только по известным июльским часам. Последняя доступная метка — 31 июля 19:00."
assert need("base_meets") == (_expected <= 4.3), "Сравните июльскую RMSE с порогом 4,3."

for _hours, _increase, _message in [
    (slice("2026-07-31 20:00", "2026-07-31 23:00"), 1000,
     "Расчёт использовал неизвестные заказы. Ограничьте прогнозы и факты июлем по 31 июля 19:00 включительно."),
    (slice("2026-07-31 19:00", "2026-07-31 19:00"), 50,
     "Пересчитайте ошибку и base_meets по доступным фактам, включая час 31 июля 19:00."),
]:
    _series = _source.copy()
    _series.loc[_hours] += _increase
    _frame = make(_series)
    _valid = (_frame.index >= "2026-07-01") & (_frame.index < "2026-08-01")
    _trial = dict(__name__="__main__", pd=_pd, make=make, s=_series, df=_frame,
                  X=_frame.drop(columns="y"), y=_frame["y"], train=_frame.index < "2026-07-01",
                  valid=_valid, test=_frame.index >= "2026-08-01")
    _reference = _baseline_score(_frame)
    exec(_code, _trial)
    assert close(_trial.get("rmse_base"), round(_reference, 3), 0.0005), _message
    assert _trial.get("base_meets") == (_reference <= 4.3), _message
```

### hint
Ориентир уже лежит среди признаков: столбец `mean4w` — это и есть прогноз «среднее за 4 недели».

### hint
`np.sqrt(((y[valid_score] - X.loc[valid_score, "mean4w"]) ** 2).mean())`.

### solution
```python
valid_score = (valid & (y.index < "2026-07-31 20:00") & y.notna())
import numpy as np
rmse_base = round(float(np.sqrt(((y[valid_score] - X.loc[valid_score, "mean4w"]) ** 2).mean())), 3)
base_meets = rmse_base <= 4.3
```

### explain
На доступных 740 июльских часах RMSE действующего правила равна 4,240 заказа в час, у окна из восьми недель — 4,091. В предыдущем уроке в ретроспективе по полному июлю получались 4,239 и 4,089. Сохраните оба результата и зафиксируйте, что требование заказчика сравнивает модель именно с действующим четырёхнедельным правилом.

## task: select | Шаг 3. Выбор на валидации | star

Для первого июльского выпуска в 20:00 30 июня обучите модели на известных ответах: `train & (y.index < "2026-06-30 20:00") & y.notna()`. Сохраните эту маску как `fit_mask`. В 20:00 31 июля выберите семейство по 740 доступным ответам: сохраните `valid_score = valid & (y.index < "2026-07-31 20:00") & y.notna()`. С этими одинаковыми срезами сравните четыре модели: `LinearRegression()`, `HistGradientBoostingRegressor(random_state=0)`, `HistGradientBoostingRegressor(max_depth=3, random_state=0)`, `HistGradientBoostingRegressor(l2_regularization=1.0, random_state=0)`. Сохраните словарь `valid_rmse` с ключами `"linear"`, `"hgb"`, `"hgb_depth3"`, `"hgb_l2"` (3 знака) и `best` — ключ лучшей.

Обе маски должны состоять из логических значений без пропусков. Для Series сохраните часовые метки, для списка или массива — порядок строк в `y`.

### setup
```python
import pandas as pd
_promo_days = pd.to_datetime(["2026-04-17", "2026-05-22", "2026-06-19", "2026-07-24", "2026-08-21"])
def make(s):
    s = s.asfreq("h")
    df = pd.DataFrame({"y": s})
    df["hour"] = df.index.hour
    df["dow"] = df.index.dayofweek
    df["weekend"] = (df["dow"] >= 5).astype(int)
    df["promo"] = (df.index.normalize().isin(_promo_days) & (df.index.hour >= 10) & (df.index.hour <= 20)).astype(int)
    for k in (48, 168):
        df[f"lag_{k}"] = s.shift(k)
    df["roll"] = s.shift(28).rolling(24).mean()
    df["mean4w"] = pd.concat([s.shift(168 * k) for k in range(1, 5)], axis=1).mean(axis=1)
    return df.dropna(subset=df.columns.drop("y"))
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
df = make(s)
X, y = df.drop(columns="y"), df["y"]
train = df.index < "2026-07-01"
valid = (df.index >= "2026-07-01") & (df.index < "2026-08-01")
test = df.index >= "2026-08-01"
```

### starter
```python
# уже есть: df, X, y и маски train, valid, test
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import HistGradientBoostingRegressor
fit_mask = (train & (y.index < "2026-06-30 20:00") & y.notna())
valid_score = (valid & (y.index < "2026-07-31 20:00") & y.notna())
```

### check
```python
import numpy as _np
import pandas as _pd
from sklearn.linear_model import LinearRegression as _LR
from sklearn.ensemble import HistGradientBoostingRegressor as _H
ms = {'linear': _LR(), 'hgb': _H(random_state=0), 'hgb_depth3': _H(max_depth=3, random_state=0), 'hgb_l2': _H(l2_regularization=1.0, random_state=0)}
fm = (train & (y.index < '2026-06-30 20:00') & y.notna())
vm = (valid & (y.index < '2026-07-31 20:00') & y.notna())
for _name, _expected, _message in [
    ('fit_mask', fm, 'Для fit_mask последняя доступная метка — 30 июня 19:00.'),
    ('valid_score', vm, 'Для valid_score нужны 740 июльских часов по 31 июля 19:00 включительно.'),
]:
    _mask = need(_name)
    if isinstance(_mask, _pd.Series):
        assert _mask.index.is_unique and _mask.index.sort_values().equals(y.index), f'{_name}: привяжите по одному флагу к каждой часовой метке из y.'
        _mask = _mask.reindex(y.index)
    _mask = _pd.Series(_mask)
    assert _pd.api.types.is_bool_dtype(_mask.dtype) and not _mask.isna().any(), f'{_name}: используйте логические значения без пропусков.'
    assert _mask.tolist() == _expected.tolist(), _message
w = {k: round(float(_np.sqrt(((y[vm] - m.fit(X[fm], y[fm]).predict(X[vm])) ** 2).mean())), 3) for k, m in ms.items()}
got = need('valid_rmse', dict)
assert all(k in got and close(got[k], v, 0.002) for k, v in w.items()), f'valid_rmse = {got}, а нужно {w}.'
assert need('best') == min(w, key=w.get), f'best = {need("best")!r}.'
# Признаки фиксированы. Меняем только ответы, недоступные к выбранной отсечке.
for _start,_end in [('2026-06-30 20:00','2026-07-01'),('2026-07-31 20:00','2026-08-01')]:
    for _sign in (1,-1):
        _probe=dict(globals())
        _probe['X']=X.copy(); _probe['y']=y.copy()
        _unknown=(_probe['y'].index>=_start)&(_probe['y'].index<_end)
        _probe['y'].loc[_unknown]+=_sign*1000
        _probe['df']=df.assign(y=_probe['y'])
        exec(_code,_probe)
        assert all(close(_probe['valid_rmse'][k],got[k],0.002) for k in w), 'Выбор модели зависит от ответов, неизвестных к моменту выпуска: исключите последние четыре часа из fit и из оценки июля.'
```

### hint
Календарная маска train включает 30 июня целиком. Последний закрытый час для этого выпуска помечен 19:00. Примените к каждой модели один и тот же срез обучения. Для июльской оценки отсеките всё начиная с 31 июля 20:00.

### hint
Словарь моделей и цикл; лучшая — `min(valid_rmse, key=valid_rmse.get)`.

### solution
```python
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import HistGradientBoostingRegressor

models = {
    "linear": LinearRegression(),
    "hgb": HistGradientBoostingRegressor(random_state=0),
    "hgb_depth3": HistGradientBoostingRegressor(max_depth=3, random_state=0),
    "hgb_l2": HistGradientBoostingRegressor(l2_regularization=1.0, random_state=0),
}
fit_mask = (train & (y.index < "2026-06-30 20:00") & y.notna())
valid_score = (valid & (y.index < "2026-07-31 20:00") & y.notna())
valid_rmse = {}
for name, m in models.items():
    p = m.fit(X[fit_mask], y[fit_mask]).predict(X[valid_score])
    valid_rmse[name] = round(float(np.sqrt(((y[valid_score] - p) ** 2).mean())), 3)
best = min(valid_rmse, key=valid_rmse.get)
```

### explain
На доступных 740 июльских часах RMSE линейной регрессии — 4,086, HGB по умолчанию — 4,303, HGB с глубиной 3 — 4,063, HGB с L2=1 — 4,350. Неглубокий бустинг выигрывает на этой валидации на 0,023 заказа в час у линейной регрессии. Проверьте, переносится ли выбранная настройка на ранние временные фолды.

## task: grid | Шаг 3 б. Подбор параметров по времени | star

В шаге 3 семейства сравниваются на июле. Здесь проверим параметры бустинга на нескольких отрезках прошлого кросс-валидацией по времени. Подберите параметры по известным к 31 июля 20:00 ответам, используя `fit_mask` из заготовки. В шаге 4 используется готовый словарь из такого подбора.

```python static
GridSearchCV(HistGradientBoostingRegressor(random_state=0),
             {"max_depth": [2, 3, None], "learning_rate": [0.05, 0.1]},
             cv=TimeSeriesSplit(n_splits=3, gap=28), scoring="neg_root_mean_squared_error")
```

Сохраните обученный объект в `gs`, лучшие параметры — в `best_params`, положительное среднее RMSE трёх проверочных блоков — в `cv_rmse` (3 знака). Между концом обучения и началом проверки исключите ровно 28 строк. В часовой таблице это консервативный разрыв для выпуска всего завтрашнего дня. Например, первый проверочный час — 13 апреля 11:00: решение принято 12 апреля в 20:00, последняя метка обучения при таком разрыве — 12 апреля 06:00. Для этого шага используются только март–июль.

### setup
```python
import pandas as pd
_promo_days = pd.to_datetime(["2026-04-17", "2026-05-22", "2026-06-19", "2026-07-24", "2026-08-21"])
def make(s):
    s = s.asfreq("h")
    df = pd.DataFrame({"y": s})
    df["hour"] = df.index.hour
    df["dow"] = df.index.dayofweek
    df["weekend"] = (df["dow"] >= 5).astype(int)
    df["promo"] = (df.index.normalize().isin(_promo_days) & (df.index.hour >= 10) & (df.index.hour <= 20)).astype(int)
    for k in (48, 168):
        df[f"lag_{k}"] = s.shift(k)
    df["roll"] = s.shift(28).rolling(24).mean()
    df["mean4w"] = pd.concat([s.shift(168 * k) for k in range(1, 5)], axis=1).mean(axis=1)
    return df.dropna(subset=df.columns.drop("y"))
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
s = s[s.index < '2026-08-01']
df = make(s)
X, y = df.drop(columns="y"), df["y"]
train = df.index < "2026-07-01"
valid = (df.index >= "2026-07-01") & (df.index < "2026-08-01")
test = df.index >= "2026-08-01"
```

### starter
```python
# уже есть: df, X, y и маски train, valid, test
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit

fit_mask = ((train | valid) & (y.index < "2026-07-31 20:00") & y.notna())
# cv=TimeSeriesSplit(n_splits=3, gap=28); август здесь не оцениваем.
```

### check
```python
import numpy as _np
from sklearn.model_selection import GridSearchCV as _GS, TimeSeriesSplit as _TS, cross_val_score as _cvs
from sklearn.ensemble import HistGradientBoostingRegressor as _H
g = need('gs', _GS)
assert hasattr(g, 'best_params_'), 'gs ещё не обучен: вызовите gs.fit(X[fit_mask], y[fit_mask]).'
assert isinstance(g.cv, _TS) and g.cv.n_splits == 3 and g.cv.gap == 28, f'cv = {g.cv!r}. Для ряда нужен TimeSeriesSplit(n_splits=3, gap=28), а не число фолдов: cv=3 означает обычный KFold без учёта времени.'
assert g.scoring == 'neg_root_mean_squared_error', f'scoring = {g.scoring!r}; нужен "neg_root_mean_squared_error".'
from sklearn.model_selection import ParameterGrid as _ParameterGrid
_combinations = list(_ParameterGrid(g.param_grid))
_expected_grid = {(depth, rate) for depth in (2, 3, None) for rate in (0.05, 0.1)}
assert all(set(params) == {'max_depth', 'learning_rate'} for params in _combinations), 'В сетке подбирайте max_depth и learning_rate.'
assert len(_combinations) == 6 and {(params['max_depth'], params['learning_rate']) for params in _combinations} == _expected_grid, 'Проверьте все шесть разных сочетаний глубины и скорости обучения.'
fm = ((train | valid) & (y.index < "2026-07-31 20:00") & y.notna())
assert g.n_features_in_ == X.shape[1] and len(g.cv_results_['split0_test_score']) == 6, 'Обучайте gs на X[fit_mask], y[fit_mask].'
bp = dict(g.best_params_)
ref = -_cvs(_H(random_state=0, **bp), X[fm], y[fm], cv=_TS(n_splits=3,gap=28), scoring='neg_root_mean_squared_error').mean()
assert close(-g.best_score_, ref, 1e-6), 'gs обучен не на ((train | valid) & (y.index < "2026-07-31 20:00") & y.notna()): лучший результат не совпадает с пересчётом на марте–июле.'
assert dict(need('best_params', dict)) == bp, f'best_params = {need("best_params")}, а у gs — {bp}.'
assert close(need('cv_rmse'), round(float(ref), 3), 0.002), f'cv_rmse = {need("cv_rmse")}, а нужно {ref:.3f}. best_score_ отрицательный — поменяйте знак.'
```

### hint
Объект `GridSearchCV` из условия создаётся как есть, потом `gs.fit(X[fit_mask], y[fit_mask])`. Он сам переберёт 6 сочетаний на 3 фолдах по времени и переобучит лучшее на всех данных `fit_mask` (`refit=True` по умолчанию).

### hint
Словарь параметров находится в `gs.best_params_`. Для `cv_rmse` поменяйте знак у `gs.best_score_` и округлите результат до трёх знаков.

### hint
```python
gs = GridSearchCV(..., cv=TimeSeriesSplit(n_splits=3, gap=28), scoring="neg_root_mean_squared_error")
gs.fit(X[fit_mask], y[fit_mask])
best_params = gs.best_params_
cv_rmse = round(-gs.best_score_, 3)
```

### solution
```python
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit

fit_mask = ((train | valid) & (y.index < "2026-07-31 20:00") & y.notna())
gs = GridSearchCV(
    HistGradientBoostingRegressor(random_state=0),
    {"max_depth": [2, 3, None], "learning_rate": [0.05, 0.1]},
    cv=TimeSeriesSplit(n_splits=3, gap=28),
    scoring="neg_root_mean_squared_error",
)
gs.fit(X[fit_mask], y[fit_mask])
best_params = gs.best_params_
cv_rmse = round(float(-gs.best_score_), 3)
print(best_params, cv_rmse)
```

### explain
Три тестовых блока содержат по 875 часов. Первый — с 13 апреля 11:00 по 19 мая 21:00, второй — с 19 мая 22:00 по 25 июня 08:00, третий — с 25 июня 09:00 по 31 июля 19:00. Обучающая метка в каждом фолде отстоит от первого тестового часа на 29 часов. Параметры победителя — глубина 3 и шаг 0,05, CV RMSE 3,878 заказа в час.

При нулевом зазоре на тех же 3 500 строках выбраны глубина 2 и шаг 0,1, CV RMSE 3,882. До вечера выпуска в обучение такой модели попадают ещё неизвестные ответы. Направление разницы в RMSE само по себе не говорит, допустим ли способ оценки.

## task: final | Шаг 4. Финальная проверка | base

Возьмите параметры бустинга из готового словаря `best_params`. Создайте `HistGradientBoostingRegressor(random_state=0, **best_params)` и обучите его на известных метках марта–июля по 31 июля 19:00 включительно. Сначала сохраните в `pred_test` прогноз на 744 часа августа по готовой таблице `X[test]`. Обрежьте его снизу нулём через `np.clip(p, 0, None)`. Затем посчитайте `rmse_final` (3 знака) и `meets`. Требование выполнено, если полная RMSE не выше 4,3 и строго ниже RMSE четырёхнедельного ориентира на тех же часах. Августовская RMSE ориентира лежит в `rmse_base`.

Для массива или списка прогнозов сохраните порядок часов в `X[test]`. Если возвращаете Series, подпишите каждое значение часовой меткой августа.

### setup
```python
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
_promo_days = pd.to_datetime(["2026-04-17", "2026-05-22", "2026-06-19", "2026-07-24", "2026-08-21"])
def make(s):
    s = s.asfreq("h")
    df = pd.DataFrame({"y": s})
    df["hour"] = df.index.hour
    df["dow"] = df.index.dayofweek
    df["weekend"] = (df["dow"] >= 5).astype(int)
    df["promo"] = (df.index.normalize().isin(_promo_days) & (df.index.hour >= 10) & (df.index.hour <= 20)).astype(int)
    for k in (48, 168):
        df[f"lag_{k}"] = s.shift(k)
    df["roll"] = s.shift(28).rolling(24).mean()
    df["mean4w"] = pd.concat([s.shift(168 * k) for k in range(1, 5)], axis=1).mean(axis=1)
    return df.dropna(subset=df.columns.drop("y"))
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
df = make(s)
X, y = df.drop(columns="y"), df["y"]
train = df.index < "2026-07-01"
valid = (df.index >= "2026-07-01") & (df.index < "2026-08-01")
test = df.index >= "2026-08-01"
rmse_base = float(np.sqrt(((y[test] - X.loc[test, "mean4w"]) ** 2).mean()))
best_params = {"learning_rate": 0.05, "max_depth": 3}   # результат шага 3б
_ref_model = HistGradientBoostingRegressor(random_state=0, learning_rate=0.05, max_depth=3)
```

### starter
```python
# Уже есть X, y, календарные маски train/valid/test, rmse_base и best_params.
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
# Создайте fit_mask с известными на момент первого выпуска метками.
```

### check
```python
import numpy as _np
fit = ((train | valid) & (y.index < "2026-07-31 20:00") & y.notna())
p = _np.clip(_ref_model.fit(X[fit], y[fit]).predict(X[test]), 0, None)
r = float(_np.sqrt(((y[test] - p) ** 2).mean()))
_forecast = need('pred_test')
if isinstance(_forecast, pd.Series):
    _hours = X[test].index
    assert _forecast.index.is_unique and _forecast.index.sort_values().equals(_hours.sort_values()), 'pred_test: каждой часовой метке августа должен соответствовать один прогноз.'
    _forecast = _forecast.reindex(_hours)
_forecast = _np.asarray(_forecast)
assert _forecast.shape == p.shape and _np.isfinite(_forecast).all(), 'pred_test: нужен один конечный прогноз на каждый час августа.'
assert _np.allclose(_forecast, p, atol=1e-6), 'pred_test — прогноз HistGradientBoostingRegressor(random_state=0, **best_params), обученного на ((train | valid) & (y.index < "2026-07-31 20:00") & y.notna()), обрезанный нулём.'
assert close(need('rmse_final'), round(r, 3), 0.0005), 'Сравните прогноз и факт на всех 744 часах и округлите RMSE до трёх знаков.'
assert need('meets') == (r <= 4.3 and r < rmse_base), f'meets = {need("meets")}.'
```

### hint
Последний закрытый час для финального fit — 31 июля 19:00. Ограничьте этим моментом строки марта–июля, у которых известен ответ.

### hint
`fit_mask = (train | valid) & (y.index < "2026-07-31 20:00") & y.notna()`. Обучите модель с `**best_params` на этих строках, затем получите прогнозы августа и обрежьте их снизу нулём.

### solution
```python
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
fit_mask = ((train | valid) & (y.index < "2026-07-31 20:00") & y.notna())
model = HistGradientBoostingRegressor(random_state=0, **best_params)
pred_test = np.clip(model.fit(X[fit_mask], y[fit_mask]).predict(X[test]), 0, None)
error = float(np.sqrt(((y[test] - pred_test) ** 2).mean()))
rmse_final = round(error, 3)
meets = (error <= 4.3) and (error < rmse_base)
```

### explain
На августе RMSE зафиксированной модели — 4,216 заказа в час, у среднего четырёх прошлых недель — 4,353. Разница около 0,14 заказа в час. Для решения по сменам ещё предстоит сравнить нехватку людей и лишние бариста-часы.

## task: staffing | Шаг 5. Прогноз в людях | base

Одна строка — час работы. Мощность одного бариста — шесть заказов в час. Если в 10:00 прогноз равен 7, а спрос — 11 заказам, план предусматривает двух бариста, и фактически нужны двое. В 10:00 двух бариста хватило, хотя прогноз был ниже спроса. Что произойдёт при прогнозе 6 и спросе 7?

Переведите прогноз в бариста: нужно `max(1, ceil(заказы / 6))` человек в час (с 7 до 22 включительно; ночью выдачу не планируем). Посчитайте для теста:

- `needed` — сколько бариста нужно было по факту;
- план по модели (`pred_test` в заготовке) и план по ориентиру (`mean4w`).

Для каждого плана сохраните в словарь `plans` (`{"модель": {...}, "ориентир": {...}}`) долю часов с нехваткой людей `short` (план < нужного, 3 знака) и число лишних бариста-часов `extra` (сумма положительных `план − нужно`). Добавьте `deficit` — суммарное число недостающих бариста-часов и `coverage_work` — долю рабочих часов, когда прогноз заказов покрыл наблюдаемый спрос (3 знака). Сохраните `needed` для каждого часа теста по порядку; при подсчёте четырёх показателей применяйте маску рабочих часов.

В этой карточке `needed` — вспомогательный вектор для всех 744 часов. Для Series сохраните часовые метки. Для массива или списка используйте исходный порядок часов. Примените `max(1, ceil(заказы / 6))` к каждому значению, в том числе вне рабочих часов. Для выдаваемого расписания оставьте часы 07:00–22:00 включительно, а за их пределами поставьте 0. Все четыре показателя сравнивайте только по 496 рабочим часам. Значения вспомогательного вектора за пределами этого окна в показатели не входят.

Используйте `deficit` и `extra` в письме. Стоимость для обоих вариантов посчитайте с ценами 3 и 1, затем с ценами 1 и 1.

### setup
```python
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
_promo_days = pd.to_datetime(["2026-04-17", "2026-05-22", "2026-06-19", "2026-07-24", "2026-08-21"])
def make(s):
    s = s.asfreq("h")
    df = pd.DataFrame({"y": s})
    df["hour"] = df.index.hour
    df["dow"] = df.index.dayofweek
    df["weekend"] = (df["dow"] >= 5).astype(int)
    df["promo"] = (df.index.normalize().isin(_promo_days) & (df.index.hour >= 10) & (df.index.hour <= 20)).astype(int)
    for k in (48, 168):
        df[f"lag_{k}"] = s.shift(k)
    df["roll"] = s.shift(28).rolling(24).mean()
    df["mean4w"] = pd.concat([s.shift(168 * k) for k in range(1, 5)], axis=1).mean(axis=1)
    return df.dropna(subset=df.columns.drop("y"))
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
df = make(s)
X, y = df.drop(columns="y"), df["y"]
train = df.index < "2026-07-01"
valid = (df.index >= "2026-07-01") & (df.index < "2026-08-01")
test = df.index >= "2026-08-01"
best_params = {"learning_rate": 0.05, "max_depth": 3}   # результат шага 3б
pred_test = np.clip(HistGradientBoostingRegressor(random_state=0, **best_params).fit(X[((train | valid) & (y.index < "2026-07-31 20:00") & y.notna())], y[((train | valid) & (y.index < "2026-07-31 20:00") & y.notna())]).predict(X[test]), 0, None)
_ref_pred = pred_test.copy()
```

### starter
```python
# уже есть: X, y, маски и pred_test — прогноз модели на август
import numpy as np

y_test = y[test]
open_hours = (y_test.index.hour >= 7) & (y_test.index.hour <= 22)

```

### check
```python
import numpy as _np
yt = y[test]; oh = (yt.index.hour >= 7) & (yt.index.hour <= 22)
nd = _np.maximum(1, _np.ceil(yt.values / 6))
_needed = need('needed')
if isinstance(_needed, pd.Series):
    assert _needed.index.is_unique and _needed.index.sort_values().equals(yt.index), 'needed: укажите по одному значению для каждой часовой метки теста.'
    _needed = _needed.reindex(yt.index)
assert _np.array_equal(_needed, nd), 'Проверьте needed для каждого часа теста по порядку: фактические заказы делим на шесть, округляем вверх и берём не меньше одного.'
w = {}
for k, p in [('модель', _ref_pred), ('ориентир', X.loc[test, 'mean4w'].values)]:
    pl = _np.maximum(1, _np.ceil(p / 6))
    w[k] = (round(float(((pl < nd) & oh).sum() / oh.sum()), 3), float(_np.clip(pl - nd, 0, None)[oh].sum()))
got = need('plans', dict)
for k, (sh, ex) in w.items():
    assert k in got, f'Нет ключа {k!r} в plans.'
    assert close(got[k]['short'], sh, 0.002) and close(got[k]['extra'], ex, 0.5), f'{k}: short, extra = {got[k]["short"]}, {got[k]["extra"]}, а нужно {sh}, {ex}.'
for _name,_p in [('модель',_ref_pred),('ориентир',X.loc[test,'mean4w'].values)]:
    _plan=_np.maximum(1,_np.ceil(_p/6))
    assert close(got[_name]['deficit'],float(_np.clip(nd-_plan,0,None)[oh].sum())), 'deficit: нехватка человеко-часов в рабочее время.'
    assert close(got[_name]['coverage_work'],round(float((yt.values[oh]<=_p[oh]).mean()),3)), 'coverage_work: покрытие спроса прогнозом в рабочие часы.'

```

### hint
Бариста нужно столько, чтобы обслужить все заказы часа: заказы / 6, округлённые вверх; в часы работы — не меньше одного.

### hint
Нужно по факту: `needed = np.maximum(1, np.ceil(y_test.values / 6))`. План — та же формула от прогноза. Считайте только по маске `open_hours`.

### solution
```python
import numpy as np

y_test = y[test]
open_hours = (y_test.index.hour >= 7) & (y_test.index.hour <= 22)
needed = np.maximum(1, np.ceil(y_test.values / 6))
plans = {}
for name, p in [("модель", pred_test), ("ориентир", X.loc[test, "mean4w"].values)]:
    plan = np.maximum(1, np.ceil(p / 6))
    short = round(float(((plan < needed) & open_hours).sum() / open_hours.sum()), 3)
    extra = float(np.clip(plan - needed, 0, None)[open_hours].sum())
    plans[name] = {"short": short, "extra": extra, "deficit": float(np.clip(needed-plan,0,None)[open_hours].sum()), "coverage_work": round(float((y_test.values[open_hours]<=p[open_hours]).mean()),3)}
```

### explain
Модель оставила 192 недостающих и 118 лишних бариста-часов. У ориентира получилось 185 и 142. При ставках 3 и 1 стоимость составляет 694 против 697 условных единиц. При равных ставках — 310 против 327. На тех же рабочих часах RMSE равна 5,073 и 5,239 заказа в час соответственно. Для пилота оцените, насколько разница расходов чувствительна к цене дефицита.

## task: quantile | Шаг 6. План по верхнему квантилю | star

Обучите `HistGradientBoostingRegressor(loss="quantile", quantile=0.8, random_state=0, **best_params)` на завершённых метках марта–июля по 31 июля 19:00 включительно. Словарь `best_params` есть в заготовке. Обрежьте прогноз снизу нулём и постройте план как в шаге 5.

На всех 744 часах сохраните `coverage` — долю часов, в которых факт не выше прогноза. На 496 рабочих часах сохраните `coverage_work` (покрытие спроса), `short_q` (доля часов с нехваткой), `extra_q` (лишние бариста-часы) и `deficit_q` (недостающие бариста-часы). Доли округлите до трёх знаков. По всем прогнозам посчитайте стоимость плана при ставках 3 и 1 и при ставках 1 и 1. В письме сравните её с двумя прежними вариантами.

### setup
```python
import numpy as np
import pandas as pd
_promo_days = pd.to_datetime(["2026-04-17", "2026-05-22", "2026-06-19", "2026-07-24", "2026-08-21"])
def make(s):
    s = s.asfreq("h")
    df = pd.DataFrame({"y": s})
    df["hour"] = df.index.hour
    df["dow"] = df.index.dayofweek
    df["weekend"] = (df["dow"] >= 5).astype(int)
    df["promo"] = (df.index.normalize().isin(_promo_days) & (df.index.hour >= 10) & (df.index.hour <= 20)).astype(int)
    for k in (48, 168):
        df[f"lag_{k}"] = s.shift(k)
    df["roll"] = s.shift(28).rolling(24).mean()
    df["mean4w"] = pd.concat([s.shift(168 * k) for k in range(1, 5)], axis=1).mean(axis=1)
    return df.dropna(subset=df.columns.drop("y"))
s = pd.read_csv("app_orders.csv", parse_dates=["datetime"], index_col="datetime")["orders"]
df = make(s)
X, y = df.drop(columns="y"), df["y"]
train = df.index < "2026-07-01"
valid = (df.index >= "2026-07-01") & (df.index < "2026-08-01")
test = df.index >= "2026-08-01"
best_params = {"learning_rate": 0.05, "max_depth": 3}   # результат шага 3б
```

### starter
```python
# уже есть: X, y, маски train, valid, test и best_params
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor

```

### check
```python
import numpy as _np
from sklearn.ensemble import HistGradientBoostingRegressor as _H
fm = ((train | valid) & (y.index < "2026-07-31 20:00") & y.notna())
pq = _np.clip(_H(loss='quantile', quantile=0.8, learning_rate=0.05, max_depth=3, random_state=0).fit(X[fm], y[fm]).predict(X[test]), 0, None)
yt = y[test]; oh = (yt.index.hour >= 7) & (yt.index.hour <= 22)
nd = _np.maximum(1, _np.ceil(yt.values / 6)); pl = _np.maximum(1, _np.ceil(pq / 6))
assert close(need('coverage'), round(float((yt.values <= pq).mean()), 3), 0.002), f'coverage = {need("coverage")}.'
assert close(need('short_q'), round(float(((pl < nd) & oh).sum() / oh.sum()), 3), 0.002), f'short_q = {need("short_q")}.'
assert close(need('extra_q'), float(_np.clip(pl - nd, 0, None)[oh].sum()), 0.5), f'extra_q = {need("extra_q")}.'
assert close(need('deficit_q'),float(_np.clip(nd-pl,0,None)[oh].sum())), 'deficit_q — нехватка человеко-часов.'
assert close(need('coverage_work'),round(float((yt.values[oh]<=pq[oh]).mean()),3)), 'Считайте coverage_work на общих 496 рабочих часах.'

```

### hint
Квантильная модель — `HistGradientBoostingRegressor(loss="quantile", quantile=0.8, ...)`; обучение — на тех же данных, что финальная модель.

### hint
Покрытие: `(y_test.values <= p).mean()`. План и подсчёт — как в шаге 5.

### solution
```python
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor

fit_mask = ((train | valid) & (y.index < "2026-07-31 20:00") & y.notna())
q = HistGradientBoostingRegressor(loss="quantile", quantile=0.8, random_state=0, **best_params)
p = np.clip(q.fit(X[fit_mask], y[fit_mask]).predict(X[test]), 0, None)
y_test = y[test]
open_hours = (y_test.index.hour >= 7) & (y_test.index.hour <= 22)
coverage = round(float((y_test.values <= p).mean()), 3)
needed = np.maximum(1, np.ceil(y_test.values / 6))
plan = np.maximum(1, np.ceil(p / 6))
short_q = round(float(((plan < needed) & open_hours).sum() / open_hours.sum()), 3)
extra_q = float(np.clip(plan - needed, 0, None)[open_hours].sum())
deficit_q = float(np.clip(needed-plan,0,None)[open_hours].sum())
coverage_work = round(float((y_test.values[open_hours]<=p[open_hours]).mean()),3)

```

### explain
В августе квантильный прогноз покрывает спрос в 73,9 % всех часов и в 69,8 % рабочих. После округления плана нехватка осталась в 14,9 % рабочих часов. Получилось 90 недостающих и 296 лишних бариста-часов. При ставках 3 и 1 новый план стоит 566 условных единиц. При ставках 1 и 1 он стоит 386. Его RMSE за все часы составляет 4,448 заказа в час, выше порога менеджера для прогноза.
