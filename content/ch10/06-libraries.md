---
title: "CatBoost и LightGBM в своём Jupyter"
lead: "В работе бустинг чаще берут из специализированных библиотек — CatBoost и LightGBM. Внутри у них тот же бустинг, что мы собирали руками, а снаружи — интерфейс как у sklearn. Запускаем обе библиотеки в своём Jupyter на данных проекта о выручке кофеен и сравниваем модели таблицей «качество и время»."
files: [deliveries.csv]
recap:
  - "CatBoost, LightGBM и XGBoost — тот же градиентный бустинг, интерфейс как у sklearn (`fit`, `predict`). В поставке браузера нет CatBoost; LightGBM есть в версии 4.6, а показанный API 4.7+ запускаем в своём Jupyter. Браузерная карточка использует sklearn; шпаргалка по параметрам — в начале урока."
  - "Для ранней остановки нужна отдельная валидация — последний период обучающих данных, не тест: три части `fit`, `val`, `test`."
  - "Модели сравнивают одной таблицей «модель | RMSE | деревьев | подбор, с | финальный fit, с | predict, мс». Повторите замеры на одной машине при том же числе потоков."
  - "Сравнивайте библиотеки при одной дате выпуска и одной информации о погоде. Выигрыш в RMSE и затраты времени берите из одной таблицы собственного прогона."
---

Этот урок — после проекта «Прогноз дневной выручки»: данные, функция `prep` и разбиение по времени (`fit` — до апреля 2025, `val` — апрель–июнь, `test` — второе полугодие) взяты оттуда.

## CatBoost и LightGBM на своём компьютере

В работе бустинг чаще берут не из sklearn, а из специализированных библиотек: **CatBoost** (Яндекс) и **LightGBM** (Microsoft). Ещё одна известная — **XGBoost**. Внутри у всех тот же `boost` из урока «Бустинг: каждое дерево исправляет ошибки предыдущих»: деревья по очереди исправляют ошибки, шаг обучения, ранняя остановка. Сверху — годы инженерной работы: быстрее на миллионах строк, лучше с категориями, больше настроек. Для «Зерна» это значит, что прогноз по тысячам товаров и сотням кофеен можно переобучать каждую ночь.

Урок устроен иначе, чем остальные: это чтение и блокнот для своего Jupyter, а в браузере — только одна задача на sklearn. Почему не в браузере: код урока проверен в обычном Python с LightGBM 4.7 и новее (параметры `eval_X`/`eval_y` появились в 4.7) и с CatBoost. Для Python в браузере (Pyodide) собрана только часть таких библиотек и других версий — например, LightGBM 4.6, где этих параметров нет, — а CatBoost там нет. Поэтому код ниже — для своего Jupyter, а целиком всё собрано в блокноте [ch10-catboost-lightgbm.ipynb](../notebooks/extra/ch10-catboost-lightgbm.ipynb). Установка в окружение курса из главы 2: `uv add catboost lightgbm` (или `pip install catboost lightgbm`).

::: tip Аналогия
`HistGradientBoosting` из sklearn — хорошая кофемашина для дома, а CatBoost и LightGBM — профессиональные машины для сети. Устроены они одинаково: вода, давление, помол. Но у профессиональных больше настроек, и они рассчитаны на поток. При этом «профессиональная» библиотека не всегда точнее на маленьких данных: на четырёх тысячах строк разница часто сводится к настройкам по умолчанию.
:::

| | CatBoost | LightGBM |
|---|---|---|
| сильная сторона | категории, хорошие настройки «из коробки» | скорость на больших таблицах |
| категории | строками, список имён в `cat_features=` | столбцы типа `category` |
| ранняя остановка | `eval_set=(X_val, y_val)`, `early_stopping_rounds=` | `eval_X=`, `eval_y=` и `callbacks=[lgb.early_stopping(...)]` |
| сложность дерева | `depth=` — глубина | `num_leaves=` — число листьев |
| случайность | `random_seed=` | `random_state=` |

### CatBoost

Данные — из проекта: выручка кофеен по дням. Признаки те же, что в функции `prep` (шаг 2 проекта), только кофейня и формат остаются строками, без `get_dummies`. Разбиение по времени, как в шаге 6: `fit` — до апреля 2025, `val` — апрель–июнь для ранней остановки, `test` — второе полугодие.

На учебном примере посмотрим, как кодировать категорию, сохраняя порядок строк. Каждая строка получает среднюю выручку предыдущих строк той же кофейни. Для первой строки возьмём 50. В таблице пять дней по порядку.

| день | кофейня | выручка | предыдущие строки этой кофейни | число для модели |
|---|---|---|---|---|
| 1 | A | 60 | нет | 50 (заглушка) |
| 2 | B | 40 | нет | 50 (заглушка) |
| 3 | A | 70 | 60 | 60 |
| 4 | A | 50 | 60, 70 | 65 |
| 5 | B | 44 | 40 | 40 |

Почему не среднее по всем строкам кофейни? Тогда в число для дня 3 вошла бы его же выручка 70, и модель училась бы на подсказке из ответа. На редкой категории с одной строкой такое «среднее» просто равно ответу, и модель переобучается. Это утечка, от которой CatBoost защищается порядком строк.

::: figure ordered-te
Таблица из игрушки: число для модели в каждой строке — среднее выручки только предыдущих строк той же кофейни. Для дня 4 это дни 1 и 3, а его собственная выручка в расчёт не входит.
:::

```python
import pandas as pd
toy = pd.DataFrame({"shop": ["A", "B", "A", "A", "B"], "revenue": [60, 40, 70, 50, 44]})
g = toy.groupby("shop")["revenue"]
prev_sum = g.cumsum() - toy["revenue"]           # сумма предыдущих строк той же кофейни
prev_cnt = g.cumcount()                          # сколько их было
toy["shop_code"] = (prev_sum / prev_cnt).fillna(50)    # 0 / 0 даёт NaN → заглушка
print(toy)
```

**Что здесь происходит:**

- `g.cumsum()` — накопленная сумма внутри каждой кофейни. Вычитаем текущую выручку, чтобы осталась сумма только предыдущих строк.
- `g.cumcount()` — номер строки внутри кофейни, начиная с 0. Это и есть число предыдущих строк.
- Для первой строки кофейни получается 0 / 0, то есть `NaN`, и `fillna(50)` ставит заглушку.

Среднее по предшествующим строкам здесь иллюстрирует принцип. В CatBoost есть разные способы кодирования категорий, включая статистики на перестановках обучающих строк. Для вызова модели достаточно передать имена столбцов в `cat_features`.

```python static
from catboost import CatBoostRegressor

cb_params = dict(learning_rate=0.05, depth=6, random_seed=0, verbose=0,
                 thread_count=1, allow_writing_files=False)
cats = ["shop_id", "format"]
probe = CatBoostRegressor(iterations=3000, early_stopping_rounds=100, **cb_params)
probe.fit(X_dev[fit], y[fit], cat_features=cats,
          eval_set=(X_dev[val], y[val]), use_best_model=True)
chosen = probe.get_best_iteration() + 1
cb = CatBoostRegressor(iterations=chosen, **cb_params)
refit = fit | val
cb.fit(X[refit], y[refit], cat_features=cats)   # вся история до июля
pred = cb.predict(X[test])
```

**Что здесь происходит:**

- `iterations=3000` — верхняя граница числа деревьев. Реально их будет меньше: остановит ранняя остановка.
- `cat_features` — имена столбцов-категорий для CatBoost.
- `early_stopping_rounds=100` — если 100 деревьев подряд не улучшили ошибку на `eval_set`, обучение останавливается. `use_best_model=True` обрезает модель до лучшего числа деревьев.
- `verbose=0` — без отчёта на каждом дереве (по умолчанию CatBoost печатает много).

### LightGBM

```python static
import lightgbm as lgb

cat_types = {"shop_id": "category", "format": "category"}
dev_cat = X_dev.astype(cat_types)
X_c = X.astype(cat_types)
lg_params = dict(learning_rate=0.05, num_leaves=7, min_child_samples=10,
                 random_state=0, verbose=-1, n_jobs=1)
probe = lgb.LGBMRegressor(n_estimators=3000, **lg_params)
probe.fit(dev_cat[fit], y[fit], eval_X=dev_cat[val], eval_y=y[val],
          callbacks=[lgb.early_stopping(100, verbose=False)])
chosen = probe.best_iteration_
lg = lgb.LGBMRegressor(n_estimators=chosen, **lg_params)
refit = fit | val
lg.fit(X_c[refit], y[refit])                    # вся история до июля
pred = lg.predict(X_c[test])
```

**Что здесь происходит:**

- `astype({...: "category"})` — LightGBM сам находит категории по типу столбца, как HGB с `categorical_features="from_dtype"`.
- `num_leaves=7`, `min_child_samples=10` — LightGBM растит дерево не уровень за уровнем, а «по листьям»: каждый раз делит самый выгодный лист. Поэтому сложность задаёт число листьев, а не глубина. По умолчанию 31 лист и не меньше 20 строк в листе — это настройки для больших таблиц.

- `eval_X`, `eval_y` — валидация (так с версии 4.7; в старых версиях `eval_set=[(X_val, y_val)]`). `lgb.early_stopping(100)` — та же ранняя остановка.

::: figure leafwise
Условная схема: два дерева по 4 листа. Слева рост по уровням, как у `GradientBoosting` и CatBoost. Справа рост по листьям, как у LightGBM: дерево однобокое, а его сложность задаёт `num_leaves`.
:::

### Сравнение: качество и время

Подбирайте число деревьев на апреле–июне. Затем выполните финальный `fit` с этим числом на всех данных до июля. Засеките отдельно три операции.

| Замер | Что входит |
|---|---|
| Подбор, с | Обучение пробной модели и выбор числа деревьев по валидации |
| Финальный fit, с | Обучение на всей доступной истории с выбранным числом деревьев |
| Пакетный predict, мс | Один прогноз на всех строках июля–декабря из июльского выпуска |

Чтобы узнать стоимость обучения от подбора до готовой модели, сложите первые два интервала один раз. Например, подбор за 0,60 с и финальный fit за 0,04 с вместе занимают 0,64 с. При повторном обучении с уже выбранным числом деревьев измеряется только финальный fit.

Запустите локальный блокнот целиком дважды на одной машине. Сохраните обе таблицы, версии библиотек, число потоков, число строк пакета и настройки. Сравните отдельно лидеров по RMSE и времени обучения и отметьте, повторился ли порядок. Для прогнозов сравнивайте время на одном и том же пакете.

::: quiz
Для ранней остановки CatBoost нужен `eval_set`. Какие данные туда передать в прогнозе выручки по дням?

- [x] Последний период обучающих данных (апрель–июнь), который не входит в `fit`
  > Валидация повторяет будущее относительно обучения, а тест остаётся нетронутым до финальной оценки.
- [ ] Тест (второе полугодие): так модель остановится там, где лучше всего на нём
  > Тогда число деревьев подобрано по тесту, и оценка на нём получится оптимистичной. Тест смотрят один раз, в самом конце.
- [ ] Те же данные, что в `fit`
  > Те же строки не проверяют перенос на другой период. Для ранней остановки нужна отдельная валидация, которая не входит в fit.
- [ ] Случайные 20 % всех строк
  > Для данных во времени случайная валидация подглядывает в будущее: соседние дни попадают и в обучение, и в валидацию.
:::

::: warn Типичные ошибки
- **Тест вместо валидации в `eval_set`.** Симптом — подозрительно хорошее качество на тесте, которое не повторяется на новых данных. Нужно три части: `fit`, `val`, `test`.
- **Забыли `cat_features` у CatBoost.** Ошибка `CatBoostError: Bad value for num_feature[...]="KZN-1": Cannot convert 'KZN-1' to float`: CatBoost пытается прочитать название кофейни как число. Перечислите столбцы-категории в `cat_features`.
- **Строки вместо `category` в LightGBM.** Ошибка `ValueError: pandas dtypes must be int, float or bool. Fields with bad pandas dtypes: shop_id: str, format: str`. Переведите столбцы через `.astype("category")`.
- **Сравнили время с разных запусков.** Время зависит от компьютера, числа потоков и того, что ещё запущено: при повторных запусках на нашем компьютере секунды менялись в полтора-два раза, и устойчивыми оставались только крайние места. Сравнивайте модели в одном блокноте, подряд, на одном компьютере.
:::

{{practice: speed-table}}

В браузерной карточке на доставках используйте sklearn. Если локально библиотека недоступна, отметьте её в своём отчёте как пропущенную.

## Практика

## task: speed-table | Таблица «качество и время» | base

Соберите в браузере такую же таблицу, как в блокноте с CatBoost и LightGBM, для трёх моделей sklearn на доставках. Сохраните разбиение из заготовки (`random_state=42`). Для оценщиков можете выбрать своё зерно `random_state`. Для каждой модели вызовите `fit_s = timed_fit(name, model, X_tr, y_tr)`, затем `pred, predict_ms = timed_predict(name, model, X_te)`. Эти готовые функции сами вызывают fit/predict и измеряют интервал через `time.perf_counter()` непосредственно вокруг вызова: `fit_s` — секунды, `predict_ms` — миллисекунды. Сохраните возвращённые интервалы без округления; посчитайте RMSE на тесте (`rmse`, 3 знака). Сохраните DataFrame `table`: индекс — названия моделей из словаря `models`, столбцы `rmse`, `fit_s`, `predict_ms`, строки отсортированы по `rmse` от лучшей. Ещё сохраните `best` — название модели с наименьшей ошибкой и `fastest_fit` — название модели, которая обучилась быстрее всех.



Используйте три модели с настройками из заготовки. Если добавите свою обёртку, она должна внутри замера обучить нужную модель на этих строках и вернуть её пакетный прогноз. RMSE считайте по прогнозу из `timed_predict`.

### setup
```python
from time import perf_counter as _measurement_clock

import numpy as _np
import pandas as _pd
from sklearn.linear_model import LinearRegression as _LR
from sklearn.ensemble import GradientBoostingRegressor as _GB
from sklearn.ensemble import HistGradientBoostingRegressor as _H
from sklearn.ensemble import RandomForestRegressor as _RF

_measurements = {}

def _timed_estimator_call(method, operation):
    # Следим за вызовами sklearn и внутри делегирующих обёрток.
    classes = (_LR, _RF, _GB, _H)
    originals = [(cls, getattr(cls, method), method in cls.__dict__) for cls in classes]
    calls = []

    def observe(original):
        def wrapped(estimator, X, *args, **kwargs):
            result = original(estimator, X, *args, **kwargs)
            target = args[0] if method == 'fit' and args else kwargs.get('y')
            calls.append((estimator, X, target, result))
            return result
        return wrapped

    try:
        for cls, original, _owned in originals:
            setattr(cls, method, observe(original))
        start = _measurement_clock()
        result = operation()
        elapsed = _measurement_clock() - start
    finally:
        for cls, original, owned in originals:
            if owned:
                setattr(cls, method, original)
            else:
                delattr(cls, method)
    assert calls, (f'Внутри timed_{method} вызовите {method} оценщика из процедуры. '
                   'Возврат готового результата не измеряет эту операцию.')
    return result, elapsed, calls

def timed_fit(name, model, features, target):
    """Обучить модель и вернуть длительность fit в секундах."""
    train, actual = features.copy(), target.copy()
    _, elapsed, calls = _timed_estimator_call('fit', lambda: model.fit(features, target))
    _measurements[name] = dict(model=model, train=train, target=actual, fit_s=elapsed, fits=calls)
    return elapsed

def timed_predict(name, model, features):
    """Вернуть пакетный прогноз и длительность predict в миллисекундах."""
    record = _measurements.get(name)
    assert record is not None, f'{name}: сначала вызовите timed_fit.'
    assert record['model'] is model, 'Передайте в timed_predict ту же модель, что в timed_fit.'
    test = features.copy()
    prediction, elapsed, calls = _timed_estimator_call('predict', lambda: model.predict(features))
    elapsed_ms = elapsed * 1000
    record.update(test=test, predict_ms=elapsed_ms, predicts=calls, prediction=_np.asarray(prediction).copy())
    return prediction, elapsed_ms

def _same_input(actual, expected):
    if isinstance(actual, (_pd.Series, _pd.DataFrame)):
        return type(actual) is type(expected) and actual.equals(expected)
    return _np.array_equal(_np.asarray(actual), _np.asarray(expected))

def _same_values(actual, expected):
    a, b = _np.asarray(actual), _np.asarray(expected)
    return a.shape == b.shape and _np.allclose(a, b, rtol=1e-10, atol=1e-10)

def _check_times(name, table, train, target, test):
    record = _measurements.get(name)
    assert record is not None, f'{name}: вызовите timed_fit для финального обучения.'
    assert 'predict_ms' in record, f'{name}: вызовите timed_predict после timed_fit.'
    assert _same_input(record['train'], train) and _same_input(record['target'], target), f'{name}: передайте в timed_fit признаки и ответы из финальной обучающей части.'
    assert _same_input(record['test'], test), f'{name}: передайте в timed_predict весь финальный тест.'
    for column in ('fit_s', 'predict_ms'):
        value = table.loc[name, column]
        assert _np.isfinite(value) and _np.isclose(value, record[column], rtol=0, atol=1e-9), f'{name}: запишите в {column} измеренный интервал без округления.'
    return record

def _check_estimator(name, fit, predict, template, train, target, test, *, allow_seed=False):
    estimator, fit_x, fit_y, _ = fit
    assert isinstance(estimator, type(template)), f'{name}: замерьте обучение оценщика {type(template).__name__}.'
    params = template.get_params()
    if allow_seed:
        params.pop('random_state', None)
    actual_params = estimator.get_params()
    assert all(actual_params.get(key) == value for key, value in params.items()), f'{name}: сохраните настройки оценщика из заготовки.'
    pred_estimator, pred_x, _, prediction = predict
    assert pred_estimator is estimator, f'{name}: замерьте прогноз того же оценщика, который обучался внутри timed_fit.'
    assert _same_input(fit_x, train) and _same_values(fit_y, target), f'{name}: внутри обёртки обучайте оценщик на тех же признаках и ответах.'
    assert _same_input(pred_x, test), f'{name}: внутри обёртки прогнозируйте на тех же строках теста.'
    return prediction

from sklearn.model_selection import train_test_split as _split

_delivery = _pd.read_csv("deliveries.csv", parse_dates=["created"])
_valid_delivery = _delivery.loc[_delivery["actual_min"].between(1, 299)].copy()
_valid_delivery["hour"] = _valid_delivery["created"].dt.hour
_delivery_features = _pd.get_dummies(
    _valid_delivery[["distance_km", "items", "hour", "courier", "weather", "shop_id"]],
    dtype=int,
)
_delivery_train, _delivery_test, _delivery_y, _delivery_actual = _split(
    _delivery_features, _valid_delivery["actual_min"], test_size=0.25, random_state=42,
)

```

### starter
```python
import time
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import GradientBoostingRegressor, HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.metrics import mean_squared_error

d = pd.read_csv("deliveries.csv", parse_dates=["created"])
ok = d[d["actual_min"].between(1, 299)].copy()
ok["hour"] = ok["created"].dt.hour
X = pd.get_dummies(ok[["distance_km", "items", "hour", "courier", "weather", "shop_id"]], dtype=int)
y = ok["actual_min"]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=42)

models = {
    "GradientBoosting": GradientBoostingRegressor(n_estimators=200, max_depth=3, random_state=0),
    "HistGradientBoosting": HistGradientBoostingRegressor(max_iter=200, max_depth=3, random_state=0),
    "RandomForest": RandomForestRegressor(n_estimators=100, min_samples_leaf=5, random_state=0),
}

```

### check
```python
from sklearn.metrics import mean_squared_error as _mse

_ref = {
    'GradientBoosting': _GB(n_estimators=200, max_depth=3, random_state=0),
    'HistGradientBoosting': _H(max_iter=200, max_depth=3, random_state=0),
    'RandomForest': _RF(n_estimators=100, min_samples_leaf=5, random_state=0),
}
t = need('table', _pd.DataFrame)
assert set(t.index) == set(_ref), f'Индекс table — названия моделей {list(_ref)}, а сейчас {list(t.index)}.'
assert t.index.is_unique, 'Названия моделей в table не должны повторяться.'
assert {'rmse', 'fit_s', 'predict_ms'} <= set(t.columns), 'Нужны столбцы rmse, fit_s, predict_ms.'

for _name, _template in _ref.items():
    _record = _check_times(_name, t, _delivery_train, _delivery_y, _delivery_test)
    _fits, _predictions = _record['fits'], _record['predicts']
    assert len(_fits) == len(_predictions) == 1, f'{_name}: замерьте один fit и один predict этой модели.'
    _pred = _check_estimator(_name, _fits[0], _predictions[0], _template,
                             _delivery_train, _delivery_y, _delivery_test, allow_seed=True)
    assert _same_values(_record['prediction'], _pred), f'{_name}: верните прогноз измеренной модели.'
    _rmse = round(float(_np.sqrt(_mse(_delivery_actual, _pred))), 3)
    assert close(t.loc[_name, 'rmse'], _rmse, 0.00051), f'{_name}: рассчитайте RMSE в минутах по прогнозу из timed_predict. Для этого запуска ожидается {_rmse}.'

assert t['rmse'].is_monotonic_increasing, 'Строки table должны идти по возрастанию rmse: .sort_values("rmse").'
assert need('best') == t['rmse'].idxmin(), f'best = {need("best")!r}, а меньше всего ошибка у {t["rmse"].idxmin()!r}.'
assert need('fastest_fit') == t['fit_s'].idxmin(), f'fastest_fit = {need("fastest_fit")!r}, а по вашей же таблице быстрее всех обучилась {t["fit_s"].idxmin()!r}.'

```

### hint
В цикле по `models.items()` вызовите `fit_s = timed_fit(name, model, X_tr, y_tr)` и `pred, predict_ms = timed_predict(name, model, X_te)`. Готовые функции сами вызывают модель и меряют время; сохраните их интервалы без округления. RMSE на доставках укажите в минутах. Строки удобно копить словарями в списке.

### hint
`fit_s = timed_fit(name, model, X_tr, y_tr)`, затем `pred, predict_ms = timed_predict(name, model, X_te)`. Единицы уже преобразованы внутри функций. RMSE — `np.sqrt(mean_squared_error(y_te, pred))`.

### hint
```python
rows = []
for name, model in models.items():
    ...
    rows.append({"model": name, "rmse": round(float(rmse), 3), "fit_s": fit_s, "predict_ms": predict_ms})
table = pd.DataFrame(rows).set_index("model").sort_values("rmse")
best = table.index[0]
fastest_fit = table["fit_s"].idxmin()
```

### solution
```python
import time
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import GradientBoostingRegressor, HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.metrics import mean_squared_error

d = pd.read_csv("deliveries.csv", parse_dates=["created"])
ok = d[d["actual_min"].between(1, 299)].copy()
ok["hour"] = ok["created"].dt.hour
X = pd.get_dummies(ok[["distance_km", "items", "hour", "courier", "weather", "shop_id"]], dtype=int)
y = ok["actual_min"]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=42)

models = {
    "GradientBoosting": GradientBoostingRegressor(n_estimators=200, max_depth=3, random_state=0),
    "HistGradientBoosting": HistGradientBoostingRegressor(max_iter=200, max_depth=3, random_state=0),
    "RandomForest": RandomForestRegressor(n_estimators=100, min_samples_leaf=5, random_state=0),
}

rows = []
for name, model in models.items():
    fit_s = timed_fit(name, model, X_tr, y_tr)
    pred, predict_ms = timed_predict(name, model, X_te)

    rmse = np.sqrt(mean_squared_error(y_te, pred))
    rows.append({"model": name, "rmse": round(float(rmse), 3), "fit_s": fit_s, "predict_ms": predict_ms})

table = pd.DataFrame(rows).set_index("model").sort_values("rmse")
best = table.index[0]
fastest_fit = table["fit_s"].idxmin()
print(table.round(3))
print("лучший:", best, "| быстрее всех обучился:", fastest_fit)
```

### explain
Лучшая ошибка у классического `GradientBoosting` (RMSE 4.907), чуть хуже `HistGradientBoosting` (5.053) с теми же 200 деревьями глубины 3, у леса — 5.811. Это пример с `random_state=0` в оценщиках. В вашей таблице проверка сверяет время и ошибку с фактически измеренными вызовами и прогнозами. `fastest_fit` берётся из вашей таблицы. В браузере у нас быстрее всех обучился `HistGradientBoosting`, но на 1400 строках разница — доли секунды (у нас 0.2 с против 0.4–0.5 с). Его преимущество растёт с размером данных: он ищет пороги только между 255 интервалами каждого признака, а не перебирает все значения. Если в таблицу попали секунды вместо миллисекунд для прогноза, числа будут вида 0.03 вместо 30 — это видно сразу, поэтому единицы измерения пишут прямо в названии столбца.
