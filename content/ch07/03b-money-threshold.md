---
title: "Порог по деньгам"
lead: "Сколько бонусов получат гости и какую дополнительную маржу можно ожидать при заданной цене бонуса? Выберем порог на валидации и разберём, как изменится отбор, если оплачено строго определённое число бонусов."
files: [guests_churn.csv]
recap:
  - "Порог по деньгам: прибыль = TP × выгода − (TP + FP) × стоимость акции; считаем для сетки порогов и берём лучший."
  - "Порог подбирают на обучающей части (или отдельной валидации), а не на тесте — иначе тест перестаёт быть честным."
---

Модель — лес из урока «Порог, PR- и ROC-кривые»: он выдаёт вероятность ухода каждого гостя, а мы решаем, с какой вероятности давать бонус.

## Порог по деньгам

Точность и полнота — промежуточные цифры. Бизнесу важнее деньги. Допустим:

- бонус стоит «Зерну» **200 ₽** — его получат и уходящие, и оставшиеся гости;
- по условиям сценария бонус гостю, который без акции ушёл бы, в среднем приносит **1000 ₽ дополнительной маржи до стоимости бонуса**. В этой сумме уже учтены переменные расходы и вероятность удержания. Для гостя, который остался бы и без акции, дополнительная маржа равна нулю. Средний эффект бонуса задан в условии. В реальной акции его оценивают по сравнению с контрольной группой.

Тогда для порога t прибыль акции = TP × 1000 − (TP + FP) × 200: выгода от пойманных уходящих минус стоимость всех бонусов. Это та же схема, что в уроке «Матрица ошибок»: бонус платим всем, кому отправили. Там мы считали потери от пропущенных (FN), здесь — выгоду от пойманных (TP); это одно и то же, потому что TP + FN — все уходящие, и их число от порога не зависит. В тесте 134 уходящих, значит FN = 134 − TP, и потери по схеме того урока (с нынешними ценами) равны:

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
ax.set_ylabel("прибыль на тесте, ₽")
ax.set_title("Кривая прибыли")
```

**Что здесь происходит:**

- `np.arange(0.05, 1, 0.05).round(2)` — сетка порогов; `.round(2)` убирает хвосты вроде 0.30000000000000004.
- `y_test[bonus] == 1` — среди получивших бонус находим ушедших: это TP.
- Прибыль: выгода с каждого TP минус стоимость **всех** бонусов, и TP, и FP.
- «Бонус всем» — точка отсчёта: модель полезна, если зарабатывает больше неё.

Лучший порог здесь около 0.25: прибыль около 79 тыс. ₽ на 600 тестовых гостях против примерно 68 тыс. при пороге 0.5. Бонус всем подряд почти не окупается — 14 тыс. ₽. Так выглядит подбор порога на уже размеченной группе. Для оценки результата на новых гостях зафиксируйте порог на валидации, затем примените его к отложенной группе в задании «Честный выбор порога».

Почему оптимум так низко? Бонус выгодно дать гостю, если ожидаемая выгода больше стоимости: p × 1000 > 200, то есть p > 0.2. Когда бонус дешёвый, а уход дорогой, порог должен быть низким — даже ценой точности. Это правило работает, только если вероятностям можно верить как числам — то есть модель **откалибрована**: среди гостей с p ≈ 0.3 уходит действительно около 30 %. Как это проверить — урок «Что делать с вероятностями: ранжирование и калибровка» главы 6.

::: figure profit-ev
Ожидаемый результат одного бонуса при вероятности ухода p: выгода p × 1000 минус стоимость 200 ₽. Прямая пересекает ноль в p = 0.2 — правее бонус в среднем окупается.
:::

::: warn Порог тоже подгоняется
Мы выбрали порог, глядя на тестовые данные, — это подглядывание из урока «Честное сравнение моделей» главы 6. Для отчёта порог выбирают на обучающей части (отдельная валидация или кросс-валидация), а на тесте один раз рассчитывают дополнительную маржу по тем же допущениям о пользе и стоимости бонуса. Порядок такой: обучить → подобрать порог на валидации → один раз оценить на тесте. На основном маршруте в задании «Прибыль при дорогом бонусе» выберите порог по валидации. В дополнительном задании «Честный выбор порога» примените зафиксированный порог к тесту и оцените прибыль.
:::

{{practice: warm-profit, profit, budget, honest-t}}

## Практика

## task: warm-profit | Прибыль при одном пороге | warmup

При пороге 0.5 лес из теории раздаёт 116 бонусов, из них 91 достаётся уходящим (TP). Всего уходящих в тесте 134. Цены — как в теории: бонус 200 ₽, выгода от бонуса уходящему 1000 ₽. Посчитайте руками (кодом, но без модели):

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
assert int(need('profit')) == 91 * 1000 - 116 * 200, f'profit = {need("profit")}, а нужно 67800. Выгода — только с TP, стоимость — за все 116 бонусов.'
assert int(need('loss')) == 116 * 200 + (134 - 91) * 1000, f'loss = {need("loss")}, а нужно 66200. FN = 134 − 91 = 43; бонусы оплачиваем все 116.'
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
Прибыль 67 800 ₽ — то же число, что даёт кривая прибыли при пороге 0.5. Потери — 66 200 ₽. Сложите: 67 800 + 66 200 = 134 000 = 134 × 1000. Сумма от порога не зависит, поэтому рост прибыли на рубль — это ровно рубль меньших потерь.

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
_got = need('profits')
assert len(_got) == len(_ts), f'В profits {len(_got)} значений, а порогов {len(_ts)}.'
_got = [int(v) for v in _got]
assert _got == _w, f'profits = {_got}, а ожидалось {_w}. TP — ушедшие среди получивших бонус; стоимость — за все бонусы, а не только за TP.'
_i = _w.index(max(_w))
assert close(need('best_t'), _ts[_i]), f'best_t = {need("best_t")}, а ожидался порог с наибольшей прибылью.'
assert int(need('best_profit')) == _w[_i], f'best_profit = {need("best_profit")}, а ожидалось {_w[_i]}.'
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
assert int(need('n_bonus')) == int(_s.sum()), f'n_bonus = {need("n_bonus")}, а ожидалось {int(_s.sum())}: все гости с p ≥ t100.'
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
В этой задаче число 100 — ориентир. У 98 гостей оценка выше 0,57, ещё у двоих она равна 0,57. По условию бонус получают все 100. Если оплачено строго 99 бонусов, тот же порог включил бы одного лишнего гостя. Для жёсткой квоты отсортируйте гостей по убыванию риска, при равенстве — по возрастанию guest_id, и возьмите ровно первые 99. Правило для ничьих задайте до просмотра исходов.

## task: honest-t | Честный выбор порога | plus

В теории мы выбрали порог по прибыли прямо на тесте — это подглядывание. Сделайте честно (тест в шагах 1–3 не трогайте):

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
_pv, _pt = _m.predict_proba(_av)[:, 1], _m.predict_proba(_b)[:, 1]
def _pr(yy, pp, t):
    s = pp >= t
    return int((yy[s] == 1).sum()) * 1000 - int(s.sum()) * 200
_grid = _np.arange(0.05, 1, 0.05).round(2)
_vals = [_pr(_cv, _pv, t) for t in _grid]
_tv = float(_grid[int(_np.argmax(_vals))])
assert close(need('t_val'), _tv), f't_val = {need("t_val")}, а ожидался другой порог. Выбирайте по прибыли на X_val (не на тесте!), модель обучайте только на X_fit.'
assert int(need('profit_test')) == _pr(_d, _pt, _tv), f'profit_test = {need("profit_test")}, а ожидалось {_pr(_d, _pt, _tv)}. Прибыль на тесте при пороге t_val той же моделью.'
assert int(need('profit_05')) == _pr(_d, _pt, 0.5), f'profit_05 = {need("profit_05")}, а ожидалось {_pr(_d, _pt, 0.5)}.'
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
p_test = model.predict_proba(X_test)[:, 1]

def profit(y_true, p, t):
    bonus = p >= t
    tp = int((y_true[bonus] == 1).sum())
    return tp * 1000 - int(bonus.sum()) * 200

grid = np.arange(0.05, 1, 0.05).round(2)
vals = [profit(y_val, p_val, t) for t in grid]
t_val = float(grid[int(np.argmax(vals))])
profit_test = profit(y_test, p_test, t_val)
profit_05 = profit(y_test, p_test, 0.5)
```

### explain
Порог, найденный на валидации, — это честная оценка того, что будет «в бою»: тест его не видел. Он снова получается заметно ниже 0.5 и на тесте приносит больше денег, чем порог по умолчанию. Дальше в этой главе вы увидите, как подбирать настройки модели кросс-валидацией — порог выбирают по тому же принципу.
