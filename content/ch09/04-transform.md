---
title: Преобразовать признаки матрицей
files: [deliveries.csv]
revisions: {c1: copied-field-v2}
lead: "Если умножить таблицу признаков на матрицу, получатся новые признаки — смеси старых. Разбираемся, когда такое преобразование ничего не теряет, почему при обратимой матрице обычная линейная регрессия сохраняет прогнозы на обучении и как проверить изменение качества дерева. Это основа проекта главы."
recap:
  - "X @ P — новая таблица: каждый новый признак — взвешенная сумма старых (столбец P — веса смеси)."
  - "Масштабирование — частный случай: умножение на диагональную матрицу (и сдвиг на среднее)."
  - "Если P обратима, исходные данные восстанавливаются: X = (X @ P) @ P⁻¹. Информация не теряется."
  - "У обычного МНК обратимая P сохраняет оптимальные прогнозы на обучении. Для любой новой строки прогноз сохраняется при переносе весов P⁻¹ @ w, а для двух независимых fit это гарантировано при полном ранге обучающего дизайна."
  - "Смешивание может изменить пороги дерева и расстояния в kNN. Для каждой модели эффект проверяют на выбранных данных."
  - "После удаления независимого признака модель может потерять точность. Удаление точной копии оставляет доступные прогнозы прежними."
---

## Новые признаки как смеси старых

Возьмём три признака доставки: расстояние, число позиций, флаг пешего курьера. Умножим таблицу $X$ ($n \times 3$) на матрицу $P$ ($3 \times 3$) — получим новую таблицу той же формы. Каждый новый признак — смесь старых с весами из столбца $P$:

```python
import numpy as np
X = np.array([[1.0, 2, 1],
              [4.0, 1, 0]])
P = np.array([[1.0, 0, 0.5],
              [0, 1, 0],
              [0, 0.5, 2]])
print(X @ P)
```

**Что здесь происходит:** каждая строка $X$ умножается на каждый столбец $P$. Первая строка [1, 2, 1] (1 км, 2 позиции, пеший):

- новый признак 1: 1 · 1 + 2 · 0 + 1 · 0 = **1**;
- новый признак 2: 1 · 0 + 2 · 1 + 1 · 0.5 = **2.5**;
- новый признак 3: 1 · 0.5 + 2 · 0 + 1 · 2 = **2.5**.

Вторая строка [4, 1, 0] даёт 4, 1 и 0.5 · 4 + 0 = **2**. Итог — [[1, 2.5, 2.5], [4, 1, 2]].

::: figure mix-features
Первая доставка до и после умножения на P. Выделен второй столбец P — «рецепт» признака f2: взять 0 частей км, 1 часть позиций и 0.5 части флага пешего.
:::

Форма: (n × **3**) @ (**3** × 3) → (n × 3). Сколько столбцов у P — столько новых признаков.

::: sql
В SQL это вычисляемые столбцы: `SELECT distance_km AS f1, items + 0.5 * walk AS f2, 0.5 * distance_km + 2 * walk AS f3 FROM deliveries`. Матрица P — компактная запись всех таких формул сразу.
:::

Первый новый признак — просто расстояние (столбец $P$: 1, 0, 0). Второй — «позиции + половина флага пешего». Третий — «половина расстояния + два флага». Смысла у них немного, но числа содержат всю исходную информацию — если $P$ можно «отменить».

::: tip Аналогия
Матрица P — как карта купажа у обжарщика: каждый бленд (новый признак) — это смесь сортов (старых признаков) в своих долях, по одному столбцу на бленд. Если знать карту и блендов столько же, сколько сортов, а доли не повторяют друг друга, по составу блендов можно вычислить, сколько было каждого сорта. С числами даже проще, чем с кофе: настоящий кофе после смешивания уже не разделить, а числа можно, умножив на обратную матрицу.
:::

{{practice: mix}}

## Масштаб — тоже матрица

Вспомним `StandardScaler` из главы 7. Из каждого признака вычитают среднее, затем делят на стандартное отклонение $\sigma$. Для постоянного признака sklearn использует делитель 1. После центрирования в таком столбце остаются нули.

```python
import numpy as np
from sklearn.preprocessing import StandardScaler
X = np.array([[1.0, 2, 1], [4.0, 1, 0], [6.0, 4, 0], [2.5, 3, 1]])
std = X.std(axis=0)
scale = np.where(std == 0, 1.0, std)
D = np.diag(1 / scale)
manual = (X - X.mean(axis=0)) @ D
print(np.allclose(manual, StandardScaler().fit_transform(X)))
```

**Что здесь происходит:**

- `X.std(axis=0)` вычисляет стандартные отклонения. На диагонали D стоят обратные делители: они задают множитель для каждого столбца.
- `np.diag(...)` — матрица 3 × 3 с этими числами на диагонали и нулями вокруг.
- `(X - X.mean(axis=0)) @ D` — сначала сдвиг (центрирование), потом растяжение. Нули вне диагонали гарантируют, что столбцы не смешиваются: новый первый признак зависит только от старого первого.

`np.diag(v)` строит матрицу с вектором `v` на диагонали и нулями вокруг. Умножение на неё растягивает каждый столбец в своё число раз. То же самое делает поэлементное `X * v` — матричная запись нужна, чтобы увидеть масштабирование как частный случай общего P.

::: predict
```python static
import numpy as np
X = np.ones((100, 3))
P = np.array([[1, 0], [0, 1], [0, 0]])
print((X @ P).shape)
```

- `(100, 3)`
- [x] `(100, 2)`
- `(3, 2)`

Почему: у X 100 строк, у P два столбца. Внутренние размеры совпадают, и результат содержит 100 строк и два признака.
:::

{{practice: diag}}

## Обратимо — значит, ничего не потеряли

Если у $P$ есть обратная матрица, исходные признаки восстанавливаются:

$$
(XP)P^{-1} = X(PP^{-1}) = XI = X
$$

```python
import numpy as np
X = np.array([[1.0, 2, 1], [4.0, 1, 0], [6.0, 4, 0]])
P = np.random.default_rng(1).normal(size=(3, 3))     # случайная матрица — почти всегда обратима
hidden = X @ P
print(hidden.round(2))                               # строки в новых координатах
print((hidden @ np.linalg.inv(P)).round(6) + 0.0)    # а с ключом P всё восстанавливается
```

**Что здесь происходит:**

- `default_rng(1).normal(size=(3, 3))` — 9 случайных чисел, фиксированный seed делает P воспроизводимой.
- `hidden = X @ P` — каждый столбец `hidden` смешивает все три исходных признака со случайными весами, в том числе отрицательными.
- `hidden @ np.linalg.inv(P)` — умножение на обратную справа; `.round(6)` прячет хвосты вроде 0.9999999999. Без `+ 0.0` в выводе мелькнул бы `-0.`: крошечное отрицательное число вроде −0.0000000001 после округления — «минус ноль». `+ 0.0` превращает его в обычный 0.

У случайной квадратной матрицы с непрерывным распределением значений вероятность точной вырожденности равна нулю. На практике проверьте ранг, обусловленность и точность обратного преобразования. В проекте та же матрица понадобится для прогноза на новой анкете.

::: figure key-roundtrip
Сверху показан перенос весов при обратимом ключе. В нижнем примере три исходных признака независимы, а P оставляет только первые два. Третий признак здесь теряется. Если бы третий столбец был копией первого, набор доступных обучающих прогнозов сохранился бы.
:::

::: warn
Обратимость нужна для перехода между координатами. Она сама по себе ничего не говорит о конфиденциальности. Например, один из выходных столбцов может полностью совпасть с исходным. Перед передачей проверьте признаки и состав комплекта, а для реальных данных — разрешённый доступ получателя.
:::

::: quiz
Аналитик перевёл таблицу синтетических доставок в новые координаты. При этом первый выходной столбец совпал с исходным расстоянием в километрах. Что стоит указать владельцу данных в отчёте?

- [x] Получатель видит исходные значения расстояний
  > Даже обратимая матрица может скопировать исходное поле. Проверьте каждое передаваемое поле и отдельно согласуйте допустимый состав таблицы.
- [ ] Остальные поля тоже сохранили свои единицы
  > Один скопированный столбец не определяет, что произошло с остальными.
- [ ] Линейная регрессия не сможет обучиться на таких признаках
  > Копирование одного поля само по себе не мешает обучению модели.
- [ ] Копирование исходного столбца лишает матрицу полного ранга
  > Единичная матрица копирует все поля и при этом имеет полный ранг.
:::

{{practice: p-restore, invertible, drop-col}}

## Линейная регрессия ничего не замечает

Обучим линейную регрессию на исходных признаках и на $XP$:

```python
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score

d = pd.read_csv("deliveries.csv")
ok = d[d["actual_min"].between(1, 299)].copy()
ok["walk"] = (ok["courier"] == "пеший").astype(int)
X = ok[["distance_km", "items", "walk"]].values
y = ok["actual_min"].values
P = np.random.default_rng(1).normal(size=(3, 3))

lr = LinearRegression().fit(X, y)
lr_p = LinearRegression().fit(X @ P, y)
print("R² исходные:", round(r2_score(y, lr.predict(X)), 4))
print("R² X @ P:   ", round(r2_score(y, lr_p.predict(X @ P)), 4))
print("веса X @ P: ", lr_p.coef_.round(2))
print("P⁻¹ @ w:    ", (np.linalg.inv(P) @ lr.coef_).round(2))
```

**Что здесь происходит:**

- `lr` и `lr_p` — две модели на одних и тех же строках, но на разных признаках: исходных и смешанных.
- `r2_score(y, ...)` — доля объяснённого разброса; сравниваем на обучающих данных, нам важна не обобщающая способность, а то, что модели умеют одно и то же.
- `np.linalg.inv(P) @ lr.coef_` — веса первой модели, «переведённые» на язык смешанных признаков.

Качество одинаковое до четвёртого знака, а веса новой модели — ровно $P^{-1} w$. Сами эти веса выглядят странно — большие, с разными знаками, — и это нормально: признаки-смеси не имеют смысла, поэтому и их веса читать бесполезно. Важно только совпадение с $P^{-1} w$. Почему: прогноз $(XP)w' = X(Pw')$. Здесь мы переставили скобки — в произведении матриц так можно: $(AB)C = A(BC)$. Переставлять сами множители нельзя ($AB \ne BA$), а скобки — можно, как у чисел $(2 \cdot 3) \cdot 4 = 2 \cdot (3 \cdot 4)$. Если взять $w' = P^{-1} w$, получится $Xw$ — тот же прогноз. Модель на $XP$ может выразить всё, что выражала модель на $X$, и наоборот, поэтому лучшие прогнозы у них совпадают.

::: predict
```python static
import numpy as np
P = np.array([[2, 0], [0, 4]])
print(np.linalg.inv(P).tolist())
```

- `[[2.0, 0.0], [0.0, 4.0]]`
- [x] `[[0.5, 0.0], [0.0, 0.25]]`
- `[[-2.0, 0.0], [0.0, -4.0]]`

Почему: диагональная матрица растягивает каждый столбец в своё число раз, обратная — сжимает обратно: 1/2 и 1/4.
:::

### Перенести веса или обучить заново

Гарантия относится к обычному МНК **без штрафа**. Обратимая P сохраняет множество достижимых прогнозов; явный перенос весов через P⁻¹ сохраняет прогноз любой строки. Два независимых fit дают одинаковые прогнозы на произвольной новой строке при единственности решения (со свободным членом — полный столбцовый ранг расширенной матрицы). При зависимых столбцах гарантированы одинаковые оптимальные прогнозы на обучении, но выбранные решения минимальной нормы вне его подпространства могут различаться.

Сначала проверим перестановку на той же доставке. Пусть в строке 1 км и 2 позиции, а веса 3 и 5. При нулевом свободном члене прогноз равен 13 минутам. Переставим столбцы и сверим три вычисления:

| Строка | Веса | Прогноз, мин |
|---|---|---:|
| (1, 2) | (3, 5) | 1 · 3 + 2 · 5 = 13 |
| (2, 1) | (5, 3) | 2 · 5 + 1 · 3 = 13 |
| (2, 1) | (3, 5) | 2 · 3 + 1 · 5 = 11 |

Теперь сравним перенос весов и два обучения на зависимых признаках. Учебные строки (0, 0), (1, 1), (2, 2) дают ответы 0, 1, 2. Свободный член равен нулю. После удвоения второго столбца веса минимальной нормы меняются с (0.5, 0.5) на (0.2, 0.4). Прогнозы на учебных строках совпадают. Новая строка (2, 0) нарушает зависимость и после удвоения остаётся (2, 0). Для неё прежняя модель выдаёт 1, явно перенесённые веса (0.5, 0.25) дают 1, а новый `fit` даёт 0.4.

**Проверьте на новой строке.** Возьмите исходную строку (0, 2) и удвойте второй признак. Запишите преобразованную строку и три прогноза: прежней модели, с явно перенесёнными весами и после нового fit из примера. Какое наблюдение на обучении не гарантирует результат для этой строки?

Для Ridge масштабирование меняет и штраф за веса. Например, при x = 1, y = 1, α = 1 без свободного члена прогноз равен 0.5, а после умножения x на 2 — 0.8.

::: quiz
Обычную линейную регрессию без штрафа обучили на X и на X @ P с обратимой P. Обе модели со свободным членом. Что станет с R² на тех же обучающих строках?

- [x] Останется прежним на обеих таблицах признаков
  > Перенесённые веса P⁻¹w дают те же прогнозы. При зависимых столбцах новый fit может подобрать другой оптимальный вектор весов.
- [ ] Снизится из-за смешивания исходных признаков
  > Для линейной модели это просто другие координаты того же пространства.
- [ ] Вырастет, поскольку модель получила новые признаки
  > Информации не прибавилось — качество то же.
- [ ] Изменится в том же направлении, что и у дерева
  > Дерево режет по отдельным признакам, и для него смеси признаков — другие данные.
:::

{{practice: same-quality, weights, attack}}

## А дерево замечает

Дерево выбирает пороги по одному признаку. При смешивании колонок порог по новой оси может разбить доставки на другие группы. Для kNN важно, как преобразование меняет расстояния между точками.

Та же $P$ из `default_rng(1)`, что в разделе выше, R² на обучающих данных:

| модель | R² на $X$ | R² на $XP$ |
|---|---|---|
| линейная регрессия | 0.505 | 0.505 |
| дерево глубины 4 | 0.603 | 0.399 |
| kNN, 15 соседей | 0.612 | 0.584 |

В этом сравнении kNN получает исходные признаки без масштабирования и те же строки после умножения на P. Все оценки посчитаны на обучающих данных. При равных расстояниях до нескольких соседей последние цифры R² могут зависеть от порядка строк.

С этой P обучающий R² дерева снизился примерно на 0.20, у kNN — примерно на 0.03. Чтобы узнать, сколько соседей сохранилось, сравните их номера до и после преобразования. В браузере курса совпадают в среднем 13.3 из 15 номеров на запрос. При равных расстояниях конкретный выбор соседей зависит от разрешения ничьей, поэтому в другой среде среднее может немного отличаться.

**Проверьте другой случай.** Поменяйте местами столбцы у точек (0, 0), (3, 4), (1, 1). До вычисления назовите ближайшую к началу точку и объясните, сохранится ли расстояние до неё. Какие из прежних порогов сможет использовать дерево после такой перестановки осей?

{{practice: tree-vs-linear}}

## Разберём вместе: куда пропал пеший курьер

Посмотрим на дерево глубины 2 — его видно целиком (`export_text`, глава 6). Обучим два дерева: на исходных признаках и на $XP$ с той же $P$ из `default_rng(1)`. Смеси назовём a, b, c.

```python
import numpy as np
import pandas as pd
from sklearn.tree import DecisionTreeRegressor, export_text
from sklearn.metrics import r2_score

d = pd.read_csv("deliveries.csv")
ok = d[d["actual_min"].between(1, 299)].copy()
ok["walk"] = (ok["courier"] == "пеший").astype(int)
X = ok[["distance_km", "items", "walk"]].values
y = ok["actual_min"].values
P = np.random.default_rng(1).normal(size=(3, 3))

for title, data, names in [("исходные", X, ["km", "items", "walk"]),
                           ("X @ P", X @ P, ["a", "b", "c"])]:
    tree = DecisionTreeRegressor(max_depth=2, random_state=0).fit(data, y)
    print(title, "| R²:", round(r2_score(y, tree.predict(data)), 3))
    print(export_text(tree, feature_names=names, decimals=2))
```

**Что здесь происходит:**

- цикл обучает одно и то же дерево на двух таблицах: `X` и `X @ P`;
- `export_text(..., feature_names=names)` печатает вопросы дерева с нашими именами признаков; `value` в листе — среднее время доставки в этой группе.

На исходных признаках первый вопрос — про расстояние (`km <= 3.15`), второй — про пешего курьера. В листьях 28.6, 37.0, 38.9 и **68.7** минуты: дерево нашло главную группу риска — пеший на дальнем заказе, почти 69 минут.

На $XP$ вопросы задаются по смесям: сначала `b <= 5.43`, потом `c <= 1.53` или ещё раз `b <= 7.57`. В листьях 27.2, 33.7, 39.0 и 48.8 минуты. Группы «68.7 минуты» больше нет. Пеший сидит внутри b и c, но вместе с расстоянием и позициями, и ни один порог по одной смеси не отделяет его чисто. R² дерева глубины 2: **0.385 → 0.296**.

::: figure tree-mix
Два дерева глубины 2 из разбора. Слева вопросы про км и пешего курьера находят группу риска 68.7 минуты. Справа пеший растворён в смесях b и c, и такой группы нет; R² падает с 0.385 до 0.296.
:::

При глубине 1 обучающий R² на смесях даже выше: 0.191 против 0.166. При глубинах 2–4 разрыв в пользу исходных признаков растёт; на глубине 4 получаем 0.603 против 0.399. На глубине 8 разрыв снова меньше: 0.706 против 0.668. Направление и размер изменения зависят от данных, преобразования и глубины.

::: warn Типичные ошибки
- **Не с той стороны.** Признаки смешивает `X @ P` (P справа). `P @ X` смешивает строки — то есть разных клиентов между собой, и форма обычно даже не сходится.
- **Разные P для train и test.** Модель, обученная на `X_train @ P`, ждёт ту же P и на новых данных. Сгенерировали P заново — прогнозы мусорные.
- **`inv` для неквадратной P.** При форме 3 × 2 у P нет обычной обратной матрицы. Сравните ранги X и XP: уменьшение ранга означает потерю независимого направления в исходной таблице.
- **Вывод про веса.** Качество линейной модели не меняется, но веса смешанных признаков читать бессмысленно — «минуты на единицу смеси» ничего не значат.
:::


## Практика

## task: mix | Смесь признаков | warmup

Новый признак `score = 0.5 × km + 2 × items`. Задайте матрицу `P` (2 × 1) так, чтобы `X @ P` давала этот признак, и сохраните `score = X @ P`.

### starter
```python
import numpy as np
X = np.array([[1.0, 2], [4.0, 1], [6.0, 4]])

```

### check
```python
import numpy as _np
X0 = _np.array([[1.0, 2], [4.0, 1], [6.0, 4]])
P0 = _np.asarray(need('P'))
assert P0.shape == (2, 1), f'Форма P: {P0.shape}, нужна (2, 1).'
assert _np.allclose(need('score'), X0 @ _np.array([[0.5], [2]])), f'score = {need("score")}.'
```

### hint
Форма P — (число старых признаков) × (число новых): 2 × 1. Первое число столбца — вес km, второе — вес items.

### hint
Столбец P — веса смеси: `P = np.array([[0.5], [2]])`.

### solution
```python
import numpy as np
X = np.array([[1.0, 2], [4.0, 1], [6.0, 4]])
P = np.array([[0.5], [2]])
score = X @ P
```

## task: diag | Масштаб диагональной матрицей | warmup

Переведите расстояние из километров в метры, а время из минут в часы, умножив `X` (столбцы: км, минуты) на диагональную матрицу `D`. Сохраните `D` и `converted`.

### starter
```python
import numpy as np
X = np.array([[1.2, 30.0], [4.0, 45.0], [6.5, 72.0]])

```

### check
```python
import numpy as _np
X0 = _np.array([[1.2, 30.0], [4.0, 45.0], [6.5, 72.0]])
assert _np.allclose(need('D'), _np.diag([1000, 1 / 60])), f'D = {need("D")}. На диагонали — множители 1000 и 1/60.'
assert _np.allclose(need('converted'), X0 * [1000, 1 / 60]), 'converted = X @ D.'
```

### hint
Километры в метры — × 1000, минуты в часы — × 1/60. Эти множители стоят на диагонали.

### hint
`D = np.diag([1000, 1 / 60])`, `converted = X @ D`.

### solution
```python
import numpy as np
X = np.array([[1.2, 30.0], [4.0, 45.0], [6.5, 72.0]])
D = np.diag([1000, 1 / 60])
converted = X @ D
```

## task: p-restore | Спрятать и восстановить | warmup

Соберите код, который переводит учебную таблицу в новые координаты и возвращает её в исходные координаты с помощью той же матрицы.

### parsons
```python
import numpy as np
X = np.array([[1.0, 2.0], [3.0, 4.0]])
P = np.random.default_rng(0).normal(size=(2, 2))
hidden = X @ P
restored = hidden @ np.linalg.inv(P)
print(np.allclose(restored, X))
```

### check
```python
assert _lines == ['True'], f'Сейчас: {_lines}.'
```

### hint
Восстановление — умножение на обратную матрицу справа.

### hint
Порядок: данные → ключ P → спрятать → восстановить → проверить.

## task: invertible | Обратима ли матрица | base

Для трёх матриц `P1`, `P2`, `P3` сохраните список рангов `ranks` и список `usable` — названия матриц (`"P1"`, …), которыми можно прятать данные без потерь (ранг равен размеру).

### starter
```python
import numpy as np
P1 = np.array([[1, 2, 0], [0, 1, 3], [1, 0, 1]])
P2 = np.array([[1, 2, 3], [2, 4, 6], [0, 1, 1]])
P3 = np.array([[2, 0, 0], [0, 0, 0], [0, 0, 5]])

```

### check
```python
import numpy as _np
Ps = [_np.array([[1, 2, 0], [0, 1, 3], [1, 0, 1]]), _np.array([[1, 2, 3], [2, 4, 6], [0, 1, 1]]), _np.array([[2, 0, 0], [0, 0, 0], [0, 0, 5]])]
r = [int(_np.linalg.matrix_rank(p)) for p in Ps]
assert [int(x) for x in need('ranks')] == r, f'ranks = {need("ranks")}, а нужно {r}.'
assert list(need('usable')) == [f'P{i + 1}' for i in range(3) if r[i] == 3], f'usable = {need("usable")}.'
```

### hint
`np.linalg.matrix_rank(P)` для каждой матрицы. Размер — 3, значит пригодны матрицы ранга 3.

### hint
Удобно сложить матрицы в словарь `{"P1": P1, ...}` и пройти по нему циклом: ранги — в одном списке, подходящие имена — в другом.

### solution
```python
import numpy as np
P1 = np.array([[1, 2, 0], [0, 1, 3], [1, 0, 1]])
P2 = np.array([[1, 2, 3], [2, 4, 6], [0, 1, 1]])
P3 = np.array([[2, 0, 0], [0, 0, 0], [0, 0, 5]])
mats = {"P1": P1, "P2": P2, "P3": P3}
ranks = [int(np.linalg.matrix_rank(m)) for m in mats.values()]
usable = [name for name, m in mats.items() if np.linalg.matrix_rank(m) == 3]
```

### explain
В P2 вторая строка — удвоенная первая; в P3 нулевой столбец стирает второй признак. Поэтому эти преобразования могут склеить разные строки. На конкретной таблице проверьте, был ли отброшенный признак независимым.

## task: drop-col | Необратимое преобразование | base

Матрица `Pd` (3 × 2) оставляет расстояние и позиции и выбрасывает флаг пешего. Сохраните её ранг `rank_d`, форму результата `shape_d` (кортеж), R² линейной регрессии на `X` (`r2_full`) и на `X @ Pd` (`r2_drop`, оба 4 знака) и `lost` — сколько R² потеряно (`r2_full − r2_drop`, 4 знака).

### starter
```python
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score

d = pd.read_csv("deliveries.csv")
ok = d[d["actual_min"].between(1, 299)].copy()
ok["walk"] = (ok["courier"] == "пеший").astype(int)
X = ok[["distance_km", "items", "walk"]].values
y = ok["actual_min"].values
Pd = np.array([[1, 0], [0, 1], [0, 0]])

```

### check
```python
import numpy as _np, pandas as _pd
from sklearn.linear_model import LinearRegression as _LR
from sklearn.metrics import r2_score as _r2
d = _pd.read_csv('deliveries.csv'); ok = d[d['actual_min'].between(1, 299)].copy()
ok['walk'] = (ok['courier'] == 'пеший').astype(int)
X0 = ok[['distance_km', 'items', 'walk']].values; y0 = ok['actual_min'].values
P0 = _np.array([[1, 0], [0, 1], [0, 0]])
a = round(_r2(y0, _LR().fit(X0, y0).predict(X0)), 4); b = round(_r2(y0, _LR().fit(X0 @ P0, y0).predict(X0 @ P0)), 4)
assert need('rank_d') == 2, f'rank_d = {need("rank_d")}.'
assert tuple(need('shape_d')) == (len(X0), 2), f'shape_d = {need("shape_d")}.'
assert close(need('r2_full'), a) and close(need('r2_drop'), b), f'r2_full, r2_drop = {need("r2_full")}, {need("r2_drop")}, а нужно {a}, {b}.'
assert close(need('lost'), round(a - b, 4), 0.0002), f'lost = {need("lost")}.'
```

### hint
Ранг — `np.linalg.matrix_rank(Pd)`, форма — `(X @ Pd).shape`.

### hint
Две модели: `LinearRegression().fit(X, y)` и `LinearRegression().fit(X @ Pd, y)`, каждую оцените `r2_score` на её же признаках.

### solution
```python
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score

d = pd.read_csv("deliveries.csv")
ok = d[d["actual_min"].between(1, 299)].copy()
ok["walk"] = (ok["courier"] == "пеший").astype(int)
X = ok[["distance_km", "items", "walk"]].values
y = ok["actual_min"].values
Pd = np.array([[1, 0], [0, 1], [0, 0]])

rank_d = int(np.linalg.matrix_rank(Pd))
Xd = X @ Pd
shape_d = Xd.shape
r2_full = round(r2_score(y, LinearRegression().fit(X, y).predict(X)), 4)
r2_drop = round(r2_score(y, LinearRegression().fit(Xd, y).predict(Xd)), 4)
lost = round(r2_full - r2_drop, 4)
```

### explain
На этих обучающих строках без флага пешего курьера R² снизился с 0.5053 до 0.2817. Вклад флага оценили при сохранённых расстоянии и числе позиций. Если вместо флага удалить точную копию расстояния, модели останутся доступны те же прогнозы.

## task: same-quality | Регрессия не замечает | base

На доставках (признаки `distance_km`, `items`, `walk`; цель `actual_min`, время 1–299) возьмите `P = np.random.default_rng(7).normal(size=(3, 3))`. Обучите две модели `LinearRegression` и сохраните их: `model_x` обучается на `X`, `model_p` на `X @ P`. Для новой доставки первая модель получит исходные признаки, вторая — признаки в том же преобразовании, что при обучении. Сохраните `pred_x` — массив прогнозов обученной на X модели для X, и `pred_p` — массив прогнозов обученной на X @ P модели для X @ P (в исходном порядке строк). По этим массивам посчитайте `r2_x`, `r2_p` (4 знака) и `max_pred_diff` — максимальную абсолютную разницу. Максимальная абсолютная разница — конечное неотрицательное число.

### starter
```python
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score

d = pd.read_csv("deliveries.csv")
ok = d[d["actual_min"].between(1, 299)].copy()
ok["walk"] = (ok["courier"] == "пеший").astype(int)
X = ok[["distance_km", "items", "walk"]].values
y = ok["actual_min"].values
P = np.random.default_rng(7).normal(size=(3, 3))

```

### check
```python
import numpy as _np, pandas as _pd
from sklearn.linear_model import LinearRegression as _LR
from sklearn.metrics import r2_score as _r2
d = _pd.read_csv('deliveries.csv'); ok = d[d['actual_min'].between(1, 299)].copy()
ok['walk'] = (ok['courier'] == 'пеший').astype(int)
X0 = ok[['distance_km', 'items', 'walk']].values; y0 = ok['actual_min'].values
P0 = _np.random.default_rng(7).normal(size=(3, 3))
_reference = _LR().fit(X0, y0)
a = _reference.predict(X0)
b = _LR().fit(X0 @ P0, y0).predict(X0 @ P0)
_new = _np.array([[3.5, 4., 1.], [8., 2., 0.], [1., 1., 0.], [2., 5., 1.]])
for _name, _rows in [("model_x", _new), ("model_p", _new @ P0)]:
    _model = need(_name)
    assert callable(getattr(_model, "predict", None)), f"Сохраните в {_name} обученную модель с методом predict."
    try:
        _pred = _np.asarray(_model.predict(_rows))
    except Exception:
        raise AssertionError(f"Проверьте, что {_name} обучена и принимает три признака.")
    assert _pred.shape == (len(_new),) and _np.allclose(_pred, _reference.predict(_new), rtol=1e-8, atol=1e-8), f"Прогноз {_name} на новой доставке отличается. Проверьте, на каких признаках обучена модель."

assert close(need('r2_x'), round(_r2(y0, a), 4)) and close(need('r2_p'), round(_r2(y0, b), 4)), f'r2_x, r2_p = {need("r2_x")}, {need("r2_p")}.'
assert need('max_pred_diff') < 1e-6, f'max_pred_diff = {need("max_pred_diff")} — прогнозы должны совпасть.'

_submitted_x=_np.asarray(need('pred_x'),dtype=float)
_submitted_p=_np.asarray(need('pred_p'),dtype=float)
assert _submitted_x.shape==y0.shape and _submitted_p.shape==y0.shape, 'pred_x и pred_p — по одному прогнозу на каждую исходную строку X.'
assert _np.allclose(_submitted_x,a,rtol=1e-8,atol=1e-8) and _np.allclose(_submitted_p,b,rtol=1e-8,atol=1e-8), 'pred_x и pred_p должны содержать прогнозы двух обученных моделей на X и X @ P в исходном порядке строк.'
_actual=float(_np.abs(_submitted_x-_submitted_p).max()); _claim=float(need('max_pred_diff'))
assert _np.isfinite(_claim) and _claim>=0 and _np.isclose(_claim,_actual,rtol=0,atol=1e-9), 'max_pred_diff — максимальная абсолютная разница переданных pred_x и pred_p, конечное неотрицательное число.'
assert close(need('r2_x'),round(_r2(y0,_submitted_x),4)) and close(need('r2_p'),round(_r2(y0,_submitted_p),4)), 'r2_x и r2_p пересчитываются по переданным массивам прогнозов.'
```

### hint
`Xp = X @ P`; прогнозы каждой модели — на своих признаках.

### hint
Сначала сохраните обученные модели. Затем `pred_x = model_x.predict(X)`, `pred_p = model_p.predict(Xp)`, `max_pred_diff = np.abs(pred_x - pred_p).max()`.

### solution
```python
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score

d = pd.read_csv("deliveries.csv")
ok = d[d["actual_min"].between(1, 299)].copy()
ok["walk"] = (ok["courier"] == "пеший").astype(int)
X = ok[["distance_km", "items", "walk"]].values
y = ok["actual_min"].values
P = np.random.default_rng(7).normal(size=(3, 3))

Xp = X @ P
model_x = LinearRegression().fit(X, y)
model_p = LinearRegression().fit(Xp, y)
pred_x = model_x.predict(X)
pred_p = model_p.predict(Xp)
r2_x = round(r2_score(y, pred_x), 4)
r2_p = round(r2_score(y, pred_p), 4)
max_pred_diff = np.abs(pred_x - pred_p).max()
```

### explain
R² совпадает до четвёртого знака, а прогнозы различаются на величину порядка 10⁻¹² — это ошибки округления, а не разница моделей. Линейная регрессия на X @ P может выразить ровно те же прогнозы, что и на X, поэтому находит то же лучшее решение.

## task: weights | Веса переводятся матрицей | plus

Для моделей из прошлой задачи проверьте формулу w' = P⁻¹ @ w. Сохраните `w` (веса модели на X), `w_p` (веса модели на X @ P), `w_formula = np.linalg.inv(P) @ w` и `match` — `True`, если `w_p` и `w_formula` совпадают (`np.allclose`). Совпадают ли свободные члены? Сохраните `same_intercept`.

### starter
```python
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

d = pd.read_csv("deliveries.csv")
ok = d[d["actual_min"].between(1, 299)].copy()
ok["walk"] = (ok["courier"] == "пеший").astype(int)
X = ok[["distance_km", "items", "walk"]].values
y = ok["actual_min"].values
P = np.random.default_rng(7).normal(size=(3, 3))

```

### check
```python
import numpy as _np, pandas as _pd
from sklearn.linear_model import LinearRegression as _LR
d = _pd.read_csv('deliveries.csv'); ok = d[d['actual_min'].between(1, 299)].copy()
ok['walk'] = (ok['courier'] == 'пеший').astype(int)
X0 = ok[['distance_km', 'items', 'walk']].values; y0 = ok['actual_min'].values
P0 = _np.random.default_rng(7).normal(size=(3, 3))
m1 = _LR().fit(X0, y0); m2 = _LR().fit(X0 @ P0, y0)
assert _np.allclose(need('w'), m1.coef_) and _np.allclose(need('w_p'), m2.coef_, atol=1e-6), 'w и w_p — coef_ двух моделей.'
assert _np.allclose(need('w_formula'), _np.linalg.inv(P0) @ m1.coef_), 'w_formula = np.linalg.inv(P) @ w.'
assert need('match') == True, 'match должно быть True.'
assert need('same_intercept') == bool(_np.isclose(m1.intercept_, m2.intercept_)), f'same_intercept = {need("same_intercept")}.'
```

### hint
Обучите `m1` на `X` и `m2` на `X @ P`; веса — `coef_`, свободный член — `intercept_`.

### hint
`w_formula = np.linalg.inv(P) @ w`, `match = bool(np.allclose(w_p, w_formula, atol=1e-6))`, `same_intercept = bool(np.isclose(m1.intercept_, m2.intercept_))`.

### solution
```python
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

d = pd.read_csv("deliveries.csv")
ok = d[d["actual_min"].between(1, 299)].copy()
ok["walk"] = (ok["courier"] == "пеший").astype(int)
X = ok[["distance_km", "items", "walk"]].values
y = ok["actual_min"].values
P = np.random.default_rng(7).normal(size=(3, 3))

m1 = LinearRegression().fit(X, y)
m2 = LinearRegression().fit(X @ P, y)
w, w_p = m1.coef_, m2.coef_
w_formula = np.linalg.inv(P) @ w
match = bool(np.allclose(w_p, w_formula, atol=1e-6))
same_intercept = bool(np.isclose(m1.intercept_, m2.intercept_))
```

### explain
Свободный член тот же: преобразование P перемешивает признаки, но не сдвигает их, а свободный член отвечает за сдвиг. Если бы мы ещё и прибавляли к признакам константу (как StandardScaler вычитает среднее), свободный член изменился бы, а прогнозы — всё равно нет.

## task: attack | Какие поля видны в демонстрационной таблице | plus

Вы готовите пример для коллеги. Строка входной таблицы — одна доставка, столбцы идут в порядке `km`, `items`, `courier`. Известна ваша собственная матрица преобразования `P`. Проверьте перед публикацией, какие исходные поля целиком скопированы хотя бы в один выходной столбец. Например, если столбец матрицы равен `[0, 1, 0]`, в выходе на этом месте стоят исходные значения `items`.

Напишите функцию `copied_fields(names, P)`. В `names` перечислены уникальные имена исходных полей. Верните список имён таких полей в порядке `names`, каждое имя один раз. Матрица может иметь другое число выходных столбцов. В этой карточке коэффициенты целые и сравниваются точно. Если прямых копий нет, верните пустой список. По этому результату можно судить только о прямом копировании столбцов.

### starter
```python
import numpy as np

names = ["km", "items", "courier"]
P = np.array([[0, 1, 1],
              [0, 0, 1],
              [1, 0, 0]])

def copied_fields(names, P):
    ...

print(copied_fields(names, P))
```

### check
```python
import numpy as _np
_fields = need("copied_fields")
assert callable(_fields), "Нужна функция copied_fields(names, P)."
for _names, _matrix, _want in [
    (["km", "items", "courier"], [[0, 1, 1], [0, 0, 1], [1, 0, 0]], ["km", "courier"]),
    (["a", "b"], [[0, 0, 2], [1, 1, 0]], ["b"]),
    (["time", "cost"], [[1, -1], [1, 1]], []),
    (["x", "y"], [[-1, 0], [0, 1]], ["y"]),
    (["a", "b"], [[0, 0, 1], [1, 1, 0]], ["a", "b"]),
    (["a", "b"], [[], []], []),
    (["x", "y", "z"], [[0], [1], [0]], ["y"]),
]:
    _result = _fields(_names, _np.array(_matrix))
    assert isinstance(_result, list) and _result == _want, "Проверьте каждый столбец матрицы: одна единица, остальные коэффициенты нулевые. Сохраните порядок исходных полей."
```

### hint
Для первого входного поля прямую копию даёт столбец с единицей в первой строке и нулями в остальных. Столбцы выходной матрицы можно перебирать как строки `P.T`.

### solution
```python
import numpy as np

def copied_fields(names, P):
    unit_vectors = np.eye(len(names), dtype=int)
    copied = []
    for name, unit in zip(names, unit_vectors):
        if any(np.array_equal(column, unit) for column in P.T):
            copied.append(name)
    return copied
```

### explain
В примере третий входной признак скопирован в первый выходной столбец, а первый — во второй. Функция вернёт `["km", "courier"]`. Даже пустой список говорит лишь об отсутствии буквальных копий. Для решения о передаче важно отдельно проверить состав комплекта и согласовать доступ к построчным данным.

## task: tree-vs-linear | Кто чувствителен к смешиванию | star

Соберите таблицу из раздела «А дерево замечает». Возьмите ту же `P`, что в теории (`default_rng(1)`; в двух прошлых задачах была другая, `default_rng(7)`), и три модели: `LinearRegression`, `DecisionTreeRegressor(max_depth=4, random_state=0)` и `KNeighborsRegressor(n_neighbors=15)`. Для каждой посчитайте R² на обучающих данных на X и на X @ P. Сохраните DataFrame `cmp` (индекс — `"linear"`, `"tree"`, `"knn"`, столбцы `x`, `xp`, 3 знака) и список `sensitive` — названия моделей, у которых R² изменился больше чем на 0.02 (порядок в списке не важен).

### starter
```python
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor
from sklearn.neighbors import KNeighborsRegressor
from sklearn.metrics import r2_score

d = pd.read_csv("deliveries.csv")
ok = d[d["actual_min"].between(1, 299)].copy()
ok["walk"] = (ok["courier"] == "пеший").astype(int)
X = ok[["distance_km", "items", "walk"]].values
y = ok["actual_min"].values
P = np.random.default_rng(1).normal(size=(3, 3))

```

### check
```python
import numpy as _np, pandas as _pd
from sklearn.linear_model import LinearRegression as _LR
from sklearn.tree import DecisionTreeRegressor as _T
from sklearn.neighbors import KNeighborsRegressor as _K
from sklearn.metrics import r2_score as _r2
d = _pd.read_csv('deliveries.csv'); ok = d[d['actual_min'].between(1, 299)].copy()
ok['walk'] = (ok['courier'] == 'пеший').astype(int)
X0 = ok[['distance_km', 'items', 'walk']].values; y0 = ok['actual_min'].values
P0 = _np.random.default_rng(1).normal(size=(3, 3))
ms = {'linear': _LR(), 'tree': _T(max_depth=4, random_state=0), 'knn': _K(n_neighbors=15)}
c = need('cmp', _pd.DataFrame); sens = []
for k, m in ms.items():
    a = round(_r2(y0, m.fit(X0, y0).predict(X0)), 3); b = round(_r2(y0, m.fit(X0 @ P0, y0).predict(X0 @ P0)), 3)
    assert close(c.loc[k, 'x'], a, 0.002) and close(c.loc[k, 'xp'], b, 0.002), f'{k}: x, xp = {c.loc[k, "x"]}, {c.loc[k, "xp"]}, а нужно {a}, {b}.'
    if abs(a - b) > 0.02: sens.append(k)
assert sorted(str(v) for v in need('sensitive')) == sorted(sens), f'sensitive = {[str(v) for v in need("sensitive")]}, а нужно {sens} (порядок не важен).'
```

### hint
Словарь `{"linear": LinearRegression(), ...}` и цикл: для каждой модели два `fit` — на `X` и на `X @ P`.

### hint
Собирайте результаты в словарь `rows[name] = {"x": ..., "xp": ...}`, затем `pd.DataFrame(rows).T` — модели станут индексом.

### solution
```python
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor
from sklearn.neighbors import KNeighborsRegressor
from sklearn.metrics import r2_score

d = pd.read_csv("deliveries.csv")
ok = d[d["actual_min"].between(1, 299)].copy()
ok["walk"] = (ok["courier"] == "пеший").astype(int)
X = ok[["distance_km", "items", "walk"]].values
y = ok["actual_min"].values
P = np.random.default_rng(1).normal(size=(3, 3))

models = {"linear": LinearRegression(), "tree": DecisionTreeRegressor(max_depth=4, random_state=0),
          "knn": KNeighborsRegressor(n_neighbors=15)}
Xp = X @ P
rows = {}
for name, m in models.items():
    rows[name] = {"x": round(r2_score(y, m.fit(X, y).predict(X)), 3),
                  "xp": round(r2_score(y, m.fit(Xp, y).predict(Xp)), 3)}
cmp = pd.DataFrame(rows).T
sensitive = [k for k in cmp.index if abs(cmp.loc[k, "x"] - cmp.loc[k, "xp"]) > 0.02]
```

### explain
В браузерной среде курса при `default_rng(1)` обучающий R² линейной регрессии равен 0.505 в обоих представлениях, у дерева оценки 0.603 и 0.399, у kNN — 0.612 и 0.584. При `default_rng(7)` у дерева 0.603 и 0.513, у kNN — 0.612 и 0.623. Изменение порогов дерева и расстояний kNN может как снизить, так и повысить оценку. У обычной линейной регрессии без штрафа обратимое преобразование сохраняет оптимальные прогнозы на обучающих строках.
