---
title: "Порог по деньгам"
lead: "Сколько бонусов получат гости и какую дополнительную маржу можно ожидать при заданной цене бонуса? Выберем порог на валидации и разберём, как изменится отбор, если оплачено строго определённое число бонусов."
files: [guests_churn.csv]
recap:
  - "Порог по деньгам: прибыль = TP × выгода − (TP + FP) × стоимость акции; считаем для сетки порогов и берём лучший."
  - "Модель обучают на обучающих строках, порог подбирают по валидации. После фиксации порога один раз оценивают его на отложенном тесте."
---

Модель — лес из урока «Порог, PR- и ROC-кривые»: он выдаёт вероятность ухода каждого гостя, а мы решаем, с какой вероятности давать бонус.

В первой кривой мы переберём пороги на исторической группе с известными исходами, чтобы увидеть зависимость прибыли от порога. Максимум этой кривой описывает ту же группу, на которой его искали. Для оценки на новых гостях сначала выберите порог на валидации, затем примените его один раз на отдельном тесте. В упражнениях одни и те же гости встречаются в разных примерах. Для рабочего отчёта отложите группу, чьи исходы не использовались ни на одном этапе подбора.

Числа из примера получены в браузерной среде курса. При запуске того же леса в локальном Jupyter оценки на отдельных строках и число гостей на границе порога могут отличаться. Для расчётов используйте вероятности из своего запуска.

## Порог по деньгам

Точность и полнота — промежуточные цифры. Бизнесу важнее деньги. Допустим:

- бонус стоит «Зерну» **200 ₽** — его получат и уходящие, и оставшиеся гости;
- по условиям сценария бонус гостю, который без акции ушёл бы, в среднем приносит **1000 ₽ дополнительной маржи до стоимости бонуса**. В этой сумме уже учтены переменные расходы и вероятность удержания. Для гостя, который остался бы и без акции, дополнительная маржа равна нулю. Средний эффект бонуса задан в условии. В реальной акции его оценивают по сравнению с контрольной группой.

Тогда для порога t прибыль акции равна TP × 1000 − (TP + FP) × 200. Из выгоды от найденных уходящих вычитаем стоимость всех бонусов. В уроке «Матрица ошибок» мы считали потери от пропущенных (FN). В исторической группе 134 уходящих, значит FN = 134 − TP. Подставим это в формулу потерь:

потери = (TP + FP) × 200 + FN × 1000 = 134 × 1000 − [TP × 1000 − (TP + FP) × 200] = 134 000 − прибыль.

Первое слагаемое от порога не зависит, поэтому порог с наименьшими потерями — это порог с наибольшей прибылью. Посчитаем её для сетки порогов и нарисуем **кривую прибыли**:

```python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier

g = pd.read_csv("guests_churn.csv")
y = g["churned"]
X = pd.get_dummies(g.drop(columns=["guest_id", "churned", "card_blocked"]), dtype=int).fillna({"avg_check": 0})
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)
p = RandomForestClassifier(n_estimators=100, random_state=0).fit(X_train, y_train).predict_proba(X_test)[:, 1]

COST, GAIN = 200, 1000
rows = []
for t in np.arange(0.05, 1, 0.05).round(2):
    bonus = p >= t
    tp = int((y_test[bonus] == 1).sum())
    rows.append({"threshold": float(t), "bonuses": int(bonus.sum()), "profit": tp * GAIN - int(bonus.sum()) * COST})
profit = pd.DataFrame(rows)
print(profit.sort_values("profit").tail(3))
print("бонус всем:", int(y_test.sum()) * GAIN - len(y_test) * COST)

fig, ax = plt.subplots(figsize=(6, 3.5))
ax.plot(profit["threshold"], profit["profit"], marker="o")
ax.set_xlabel("порог")
ax.set_ylabel("прибыль на исторической группе, ₽")
ax.set_title("Кривая прибыли")
```

**Что здесь происходит:**

- `np.arange(0.05, 1, 0.05).round(2)` — сетка порогов; `.round(2)` убирает хвосты вроде 0.30000000000000004.
- `y_test[bonus] == 1` — среди получивших бонус находим ушедших: это TP.
- Прибыль: выгода с каждого TP минус стоимость **всех** бонусов, и TP, и FP.
- «Бонус всем» — точка отсчёта: модель полезна, если зарабатывает больше неё.

В браузере максимум на этой сетке получается при пороге 0.25. На 600 исторических гостях расчёт даёт около 79 тыс. ₽ против примерно 68 тыс. при пороге 0.5. Для рассылки всем получается 14 тыс. ₽.

Почему оптимум так низко? Бонус выгодно дать гостю, если ожидаемая выгода больше стоимости: p × 1000 > 200, то есть p > 0.2. Когда бонус дешёвый, а уход дорогой, порог должен быть низким — даже ценой точности. Это правило работает, только если вероятностям можно верить как числам — то есть модель **откалибрована**: среди гостей с p ≈ 0.3 уходит действительно около 30 %. Как это проверить — урок «Что делать с вероятностями: ранжирование и калибровка» главы 6.

::: figure profit-ev
Ожидаемый результат одного бонуса при вероятности ухода p: выгода p × 1000 минус стоимость 200 ₽. Прямая пересекает ноль в p = 0.2 — правее бонус в среднем окупается.
:::

::: note Три условия отбора
В прошлом уроке порог подбирали так, чтобы найти заданную долю уходящих. В денежной задаче целевая величина — прибыль при заданной цене и марже. При жёстком числе мест составьте очередь нужной длины и заранее задайте дополнительный ключ для равных оценок.

В задании «Прибыль при дорогом бонусе» выберите порог по валидации. В дополнительном задании «Честный выбор порога» зафиксируйте порог и оцените его на тесте по тем же допущениям о марже и стоимости.
:::

{{practice: warm-profit, profit, budget, honest-t}}

## Практика

## task: warm-profit | Прибыль при одном пороге | warmup

При пороге 0.5 в браузерном примере лес раздаёт 116 бонусов, из них 91 достаётся уходящим (TP). Всего в группе 134 уходящих. Цены — как в теории: бонус 200 ₽, выгода от бонуса уходящему 1000 ₽. Используйте эти числа и посчитайте кодом две целые суммы в рублях:

- `profit` — прибыль акции: TP × 1000 − (число бонусов) × 200;
- `loss` — потери по схеме урока «Матрица ошибок»: (число бонусов) × 200 + FN × 1000, где FN — пропущенные уходящие.

### starter
```python
tp = 91
bonuses = 116
churned = 134
COST, GAIN = 200, 1000

```

### check
```python
assert need('profit') == 91 * 1000 - 116 * 200, f'profit = {need("profit")}, а нужно ровно 67800 ₽. Умножьте выгоду на TP, а стоимость на все 116 бонусов.'
assert need('loss') == 116 * 200 + (134 - 91) * 1000, f'loss = {need("loss")}, а нужно ровно 66200 ₽. FN = 134 − 91 = 43, бонусы оплачиваем все 116.'
```

### hint
FN — уходящие, которым бонус не достался: `churned - tp`.

### hint
`profit = tp * GAIN - bonuses * COST`, `loss = bonuses * COST + (churned - tp) * GAIN`.

### solution
```python
tp = 91
bonuses = 116
churned = 134
COST, GAIN = 200, 1000

profit = tp * GAIN - bonuses * COST
loss = bonuses * COST + (churned - tp) * GAIN
```

### explain
Прибыль 67 800 ₽ совпадает с точкой кривой при пороге 0.5 в браузере курса. Потери составляют 66 200 ₽. В сумме это 134 000 ₽, по 1000 ₽ на каждого из 134 ушедших гостей. Сумма фиксирована на одной группе, поэтому рост прибыли на рубль означает уменьшение потерь на рубль.

## task: profit | Прибыль при дорогом бонусе | base

Бонус подорожал: теперь он стоит **300 ₽**, а выгода от бонуса уходящему гостю — **900 ₽**. Для порогов `[0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]` посчитайте прибыль на валидации: TP × 900 − (число бонусов) × 300, бонус — при p ≥ порога. Сохраните `profits` — **список** прибылей (целые числа) в порядке порогов, `best_t` — порог с наибольшей прибылью и `best_profit` — эту прибыль.


Сначала выделите 20 % строк в окончательный тест (`random_state=42`, `stratify=y`). Остальные 80 % разделите на обучение и валидацию: 25 % остатка — валидация (`random_state=43`, `stratify=y_pool`). Получатся 60/20/20 % исходных строк. Здесь выбираем только по `X_valid`, `y_valid`; окончательный тест не открываем. После фиксации выбора его используют один раз в отдельной оценке.

### starter
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier

g = pd.read_csv("guests_churn.csv")
y = g["churned"]
X = pd.get_dummies(g.drop(columns=["guest_id", "churned", "card_blocked"]), dtype=int).fillna({"avg_check": 0})
X_pool, X_test, y_pool, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
X_train, X_valid, y_train, y_valid = train_test_split(X_pool, y_pool, test_size=0.25, random_state=43, stratify=y_pool)
p = RandomForestClassifier(n_estimators=100, random_state=0).fit(X_train, y_train).predict_proba(X_valid)[:, 1]
thresholds = [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]

```

### check
```python
import pandas as _pd
from sklearn.model_selection import train_test_split as _tts
from sklearn.ensemble import RandomForestClassifier as _RF
_g = _pd.read_csv('guests_churn.csv')
_y = _g['churned']
_X = _pd.get_dummies(_g.drop(columns=['guest_id', 'churned', 'card_blocked']), dtype=int).fillna({'avg_check': 0})
_pool, _final, _ypool, _yfinal = _tts(_X, _y, test_size=0.2, random_state=42, stratify=_y)
_a, _b, _c, _d = _tts(_pool, _ypool, test_size=0.25, random_state=43, stratify=_ypool)
_p = _RF(n_estimators=100, random_state=0).fit(_a, _c).predict_proba(_b)[:, 1]
_ts = [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]
_w = [int((_d[_p >= t] == 1).sum()) * 900 - int((_p >= t).sum()) * 300 for t in _ts]
_got = list(need('profits'))
assert len(_got) == len(_ts), f'В profits {len(_got)} значений, а порогов {len(_ts)}.'
assert _got == _w, f'profits = {_got}, а ожидались точные целые суммы {_w}. Для каждого порога посчитайте TP среди гостей с p ≥ t и вычтите стоимость всех бонусов.'
_i = _w.index(max(_w))
assert close(need('best_t'), _ts[_i]), f'best_t = {need("best_t")}, а ожидался порог с наибольшей прибылью.'
assert need('best_profit') == _w[_i], f'best_profit = {need("best_profit")}, а ожидалось ровно {_w[_i]} ₽. Возьмите максимум из точных целых сумм profits.'
```

### hint
Для одного порога: `bonus = p >= t`, `tp = int((y_valid[bonus] == 1).sum())`, прибыль `tp * 900 - int(bonus.sum()) * 300`.

### hint
Индекс максимума списка: `profits.index(max(profits))`, по нему берите порог из `thresholds`.

### solution
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier

g = pd.read_csv("guests_churn.csv")
y = g["churned"]
X = pd.get_dummies(g.drop(columns=["guest_id", "churned", "card_blocked"]), dtype=int).fillna({"avg_check": 0})
X_pool, X_test, y_pool, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
X_train, X_valid, y_train, y_valid = train_test_split(X_pool, y_pool, test_size=0.25, random_state=43, stratify=y_pool)
p = RandomForestClassifier(n_estimators=100, random_state=0).fit(X_train, y_train).predict_proba(X_valid)[:, 1]
thresholds = [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]

profits = []
for t in thresholds:
    bonus = p >= t
    tp = int((y_valid[bonus] == 1).sum())
    profits.append(tp * 900 - int(bonus.sum()) * 300)
i = profits.index(max(profits))
best_t = thresholds[i]
best_profit = profits[i]
```

### explain
Таблица показывает прибыль при каждом пороге на валидации. Выбранный максимум ещё не является ожидаемой прибылью на новых гостях: окончательный порог фиксируют до теста. Формула использует заданную дополнительную маржу 900 ₽ на найденного уходящего и стоимость всех бонусов 300 ₽.

Если бонус дешевеет до 150 ₽, на той же сетке можно пересчитать прибыль с прежними вероятностями и метками. В этом примере максимум смещается с 0.4 до 0.3.

## task: budget | Бюджет на 100 бонусов | plus

Бюджета хватает примерно на 100 бонусов на тестовую группу. Возьмите в качестве порога `t100` вероятность 100-го по риску гостя (отсортируйте `p` по убыванию). Бонус получают все с `p >= t100` — из-за одинаковых вероятностей их может оказаться чуть больше 100. Сохраните `t100` (3 знака), `n_bonus` — сколько бонусов раздадут, `prec` и `rec` — точность и полноту при этом пороге (3 знака).

### starter
```python
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import precision_score, recall_score

g = pd.read_csv("guests_churn.csv")
y = g["churned"]
X = pd.get_dummies(g.drop(columns=["guest_id", "churned", "card_blocked"]), dtype=int).fillna({"avg_check": 0})
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)
p = RandomForestClassifier(n_estimators=100, random_state=0).fit(X_train, y_train).predict_proba(X_test)[:, 1]

```

### check
```python
import numpy as _np
import pandas as _pd
from sklearn.model_selection import train_test_split as _tts
from sklearn.ensemble import RandomForestClassifier as _RF
from sklearn.metrics import precision_score as _ps, recall_score as _rs
_g = _pd.read_csv('guests_churn.csv')
_y = _g['churned']
_X = _pd.get_dummies(_g.drop(columns=['guest_id', 'churned', 'card_blocked']), dtype=int).fillna({'avg_check': 0})
_a, _b, _c, _d = _tts(_X, _y, test_size=0.25, random_state=42, stratify=_y)
_p = _RF(n_estimators=100, random_state=0).fit(_a, _c).predict_proba(_b)[:, 1]
_t = _np.sort(_p)[::-1][99]
_s = _p >= _t
assert close(need('t100'), round(float(_t), 3)), f't100 = {need("t100")}, а ожидалось {round(float(_t), 3)}. Сортируйте по убыванию и берите элемент с индексом 99 — это сотый гость.'
assert need('n_bonus') == int(_s.sum()), f'n_bonus = {need("n_bonus")}, а ожидалось ровно {int(_s.sum())} гостей. Посчитайте все строки с p ≥ t100 до округления порога.'
assert close(need('prec'), round(_ps(_d, _s), 3)), f'prec = {need("prec")}, а ожидалось {round(_ps(_d, _s), 3)}.'
assert close(need('rec'), round(_rs(_d, _s), 3)), f'rec = {need("rec")}, а ожидалось {round(_rs(_d, _s), 3)}.'
```

### hint
`np.sort(p)` сортирует по возрастанию; `[::-1]` разворачивает массив. Сотый элемент — индекс 99.

### hint
Дальше как обычно: `bonus = p >= t100`, `int(bonus.sum())`, `precision_score(y_test, bonus)`.

### solution
```python
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import precision_score, recall_score

g = pd.read_csv("guests_churn.csv")
y = g["churned"]
X = pd.get_dummies(g.drop(columns=["guest_id", "churned", "card_blocked"]), dtype=int).fillna({"avg_check": 0})
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)
p = RandomForestClassifier(n_estimators=100, random_state=0).fit(X_train, y_train).predict_proba(X_test)[:, 1]

t_raw = np.sort(p)[::-1][99]
bonus = p >= t_raw
t100 = round(float(t_raw), 3)
n_bonus = int(bonus.sum())
prec = round(precision_score(y_test, bonus), 3)
rec = round(recall_score(y_test, bonus), 3)
```

### explain
В этой задаче число 100 — ориентир. В браузере у 98 гостей оценка выше 0,57, ещё у двоих она равна 0,57. Порог даёт 100 бонусов. Если оплачено строго 99, нужен список заданной длины: отсортируйте гостей по убыванию риска, при равенстве — по возрастанию `guest_id`, и возьмите первые 99. Правило для ничьих задайте до просмотра исходов.

## task: honest-t | Честный выбор порога | plus

В первой кривой мы перебрали пороги на одной исторической группе. Теперь выделите отдельную группу для выбора, а метки отложенного теста откройте только на шаге 4.

1. Разделите `X_train, y_train` ещё раз: `train_test_split(X_train, y_train, test_size=0.25, random_state=0, stratify=y_train)` → `X_fit, X_val, y_fit, y_val`.
2. Обучите `RandomForestClassifier(n_estimators=100, random_state=0)` на `X_fit`.
3. На `X_val` посчитайте прибыль (бонус 200 ₽, выгода 1000 ₽) для порогов `np.arange(0.05, 1, 0.05).round(2)` и выберите лучший — `t_val` (если лучших несколько, берите первый).
4. Той же моделью оцените тест: `profit_test` — прибыль на тесте при пороге `t_val`, `profit_05` — при пороге 0.5 (целые числа).

### starter
```python
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier

g = pd.read_csv("guests_churn.csv")
y = g["churned"]
X = pd.get_dummies(g.drop(columns=["guest_id", "churned", "card_blocked"]), dtype=int).fillna({"avg_check": 0})
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)

```

### check
```python
import numpy as _np
import pandas as _pd
from sklearn.model_selection import train_test_split as _tts
from sklearn.ensemble import RandomForestClassifier as _RF
_g = _pd.read_csv('guests_churn.csv')
_y = _g['churned']
_X = _pd.get_dummies(_g.drop(columns=['guest_id', 'churned', 'card_blocked']), dtype=int).fillna({'avg_check': 0})
_a, _b, _c, _d = _tts(_X, _y, test_size=0.25, random_state=42, stratify=_y)
_af, _av, _cf, _cv = _tts(_a, _c, test_size=0.25, random_state=0, stratify=_c)
_m = _RF(n_estimators=100, random_state=0).fit(_af, _cf)
_pv = _m.predict_proba(_av)[:, 1]
def _pr(yy, pp, t):
    s = pp >= t
    return int((yy[s] == 1).sum()) * 1000 - int(s.sum()) * 200
_grid = _np.arange(0.05, 1, 0.05).round(2)
_vals = [_pr(_cv, _pv, t) for t in _grid]
_tv = float(_grid[int(_np.argmax(_vals))])
assert close(need('t_val'), _tv), f't_val = {need("t_val")}, а ожидался другой порог. Выбирайте по прибыли на X_val (не на тесте!), модель обучайте только на X_fit.'
_pt = _m.predict_proba(_b)[:, 1]
_test_profit, _half_profit = _pr(_d, _pt, _tv), _pr(_d, _pt, 0.5)
assert need('profit_test') == _test_profit, f'profit_test = {need("profit_test")}, а ожидалось ровно {_test_profit} ₽. Примените t_val к тестовым вероятностям той же модели и оплатите все бонусы.'
assert need('profit_05') == _half_profit, f'profit_05 = {need("profit_05")}, а ожидалось ровно {_half_profit} ₽. На тех же строках примените порог 0.5.'
# порог не должен зависеть от теста: перемешаем признаки тестовых гостей (ответы и разбиение те же)
# и запустим решение ещё раз — t_val обязан остаться прежним
import contextlib as _cl, io as _io
_src = open('guests_churn.csv', encoding='utf-8').read()
_g2 = _g.copy()
_cols = [c for c in _g.columns if c not in ('guest_id', 'churned')]
_perm = _np.random.default_rng(0).permutation(_b.index)
_g2.loc[_b.index, _cols] = _g.loc[_perm, _cols].to_numpy()
try:
    _g2.to_csv('guests_churn.csv', index=False)
    _ns = {}
    with _cl.redirect_stdout(_io.StringIO()):
        exec(_code, _ns)
finally:
    open('guests_churn.csv', 'w', encoding='utf-8').write(_src)
assert close(_ns.get('t_val'), _tv), (f'Когда меняются только тестовые гости, t_val меняется ({_ns.get("t_val")} вместо {_tv}). '
                                      'Значит, порог выбран с участием теста. Подбирайте его только по X_val.')
```

### hint
Функция прибыли пригодится дважды: `def profit(y_true, p, t):` → `bonus = p >= t`, `tp = int((y_true[bonus] == 1).sum())`, `return tp * 1000 - int(bonus.sum()) * 200`.

### hint
Список прибылей по сетке на валидации, затем `grid[int(np.argmax(vals))]` — `argmax` возвращает первый максимум.

### solution
```python
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier

g = pd.read_csv("guests_churn.csv")
y = g["churned"]
X = pd.get_dummies(g.drop(columns=["guest_id", "churned", "card_blocked"]), dtype=int).fillna({"avg_check": 0})
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)

X_fit, X_val, y_fit, y_val = train_test_split(X_train, y_train, test_size=0.25, random_state=0, stratify=y_train)
model = RandomForestClassifier(n_estimators=100, random_state=0).fit(X_fit, y_fit)
p_val = model.predict_proba(X_val)[:, 1]

def profit(y_true, p, t):
    bonus = p >= t
    tp = int((y_true[bonus] == 1).sum())
    return tp * 1000 - int(bonus.sum()) * 200

grid = np.arange(0.05, 1, 0.05).round(2)
vals = [profit(y_val, p_val, t) for t in grid]
t_val = float(grid[int(np.argmax(vals))])
p_test = model.predict_proba(X_test)[:, 1]
profit_test = profit(y_test, p_test, t_val)
profit_05 = profit(y_test, p_test, 0.5)
```

### explain
Выбранный на валидации порог получается заметно ниже 0.5. На отложенной группе он даёт больше расчётной маржи, чем порог по умолчанию, при заданных цене и эффекте бонуса. Для рабочего отчёта повторите эту оценку на группе, чьи исходы ещё не участвовали в решениях. В уроке о подборе гиперпараметров вы используете тот же порядок действий с кросс-валидацией.
