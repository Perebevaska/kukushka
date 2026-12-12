---
title: Распределения и гистограммы
lead: "Среднее время доставки — около 35 минут. Это много или мало? Зависит от того, как время распределено: все ли доставки около 35 минут или половина приезжает за 20, а часть — через час. Учимся смотреть на распределение целиком: гистограмма, форма, квантили."
files: [deliveries.csv]
recap:
  - "Распределение — какие значения встречаются и как часто. Его рисует гистограмма: `ax.hist(s, bins=30)`."
  - "Сначала проверьте пропуски и крайние значения. Укажите, сколько строк вошло в расчёт по выбранному правилу."
  - "`bins` — число корзин; `range=(0, 120)` — какой диапазон показывать."
  - "Хвост вправо (скошенное распределение): среднее больше медианы. Для таких данных опирайтесь на медиану и квантили."
  - "Квантиль `s.quantile(0.9)` даёт ориентир для 90 % наблюдений. В нашей выборке около 90 % доставок заняли не более 48 минут."
  - "Целые значения с несколькими вариантами (число позиций) — не гистограмма, а столбцы `value_counts().sort_index()`."
  - "Вертикальная линия-отметка: `ax.axvline(x, color=\"red\", linestyle=\"--\")`."
---

## Новые данные: доставка

С осени «Зерно» возит кофе курьерами. В синтетической выгрузке `deliveries.csv` одна строка на доставку, `delivery_id` — её идентификатор. Период с 1 сентября по 30 ноября 2026 года.

```python
import pandas as pd
d = pd.read_csv("deliveries.csv", parse_dates=["created"])
print(d.shape)
d.head()
```

Столбцы: `created` — когда создан заказ, `shop_id` — кофейня, `courier` — тип курьера (пеший, вело, авто), `distance_km` — расстояние, `weather` — погода, `items` — позиций в заказе, `amount` — сумма, `promised_min` — обещанное время доставки, `actual_min` — фактическое, `rating` — оценка гостя (если поставил).

В этой главе выясним, где и насколько часто опаздывают доставки. В проекте используем срезы, чтобы выбрать группу и сформулировать гипотезу для проверки.

## Что такое распределение

`describe()` даёт несколько чисел: среднее, медиану, квартили. **Распределение** — более полная картина: какие значения встречаются и как часто. Рисуют его **гистограммой**: ось X делят на одинаковые отрезки (корзины, bins), высота столбца — сколько значений попало в отрезок.

```python
import pandas as pd
import matplotlib.pyplot as plt

d = pd.read_csv("deliveries.csv")
fig, ax = plt.subplots(figsize=(8, 3.5))
ax.hist(d["distance_km"], bins=30)
ax.set_title("Расстояние доставки")
ax.set_xlabel("км")
ax.set_ylabel("доставок")
```

Большая часть доставок — в пределах 1–4 км, а справа тянется длинный редкий «хвост» до 15 км. Это видно только на картинке: в `describe()` хвост прячется за одним числом `max`.

::: predict
```python static
import matplotlib.pyplot as plt
fig, ax = plt.subplots()
counts, edges, bars = ax.hist([1, 2, 2, 3, 10], bins=3)
print(counts.tolist())
```

- `[1.0, 2.0, 1.0]`
- [x] `[4.0, 0.0, 1.0]`
- `[3.0, 1.0, 1.0]`

Почему: диапазон от 1 до 10 делится на три равные корзины: 1–4, 4–7, 7–10. В первую попали 1, 2, 2, 3, во вторую — ничего, в третью — 10. `hist` возвращает и сами количества — их удобно проверять.
:::

{{practice: hist-km, p-hist}}

## Сначала проверьте время доставки

Попробуем нарисовать фактическое время доставки:

```python
import pandas as pd
import matplotlib.pyplot as plt

d = pd.read_csv("deliveries.csv")
print(d["actual_min"].describe())
fig, ax = plt.subplots(figsize=(8, 3))
ax.hist(d["actual_min"].dropna(), bins=30)
ax.set_title("Время доставки — как есть")
```

Ось растянулась до 1 300 минут. Чтобы разобраться, какие записи дали такой диапазон, выведите строки с отрицательным временем и строки, где `actual_min > 299`.

У пяти заказов записано от 735 до 1 281 минуты при обещании 30–60 минут. Следующее по величине время — 96 минут. В этом исследовании оставим значения от 1 до 299 минут включительно. Верхняя граница лежит в пустом промежутке между 96 и 735. Позднее закрытие заказа могло дать такое большое время. Чтобы установить причину, понадобятся отдельные отметки вручения и закрытия. Исходные строки сохраняем для сверки.

```python
import pandas as pd
import matplotlib.pyplot as plt

d = pd.read_csv("deliveries.csv")
ok = d[d["actual_min"].between(1, 299)]
print("убрали:", len(d) - len(ok), "из", len(d))

fig, ax = plt.subplots(figsize=(8, 3.5))
ax.hist(ok["actual_min"], bins=40)
ax.set_title("Время доставки, мин")
ax.set_xlabel("минут")
ax.set_ylabel("доставок")
```

В расчёт вошла 1 841 доставка из 1 877. Фильтр исключил 25 пропусков, 6 неположительных значений и 5 очень долгих записей. Теперь видны горб около 30 минут и хвост вправо.

## Корзины: сколько и какие

Число корзин меняет картинку. Слишком мало — форма теряется; слишком много — столбцы «шумят»:

```python
import pandas as pd
import matplotlib.pyplot as plt

d = pd.read_csv("deliveries.csv")
ok = d[d["actual_min"].between(1, 299)]["actual_min"]
fig, axes = plt.subplots(1, 3, figsize=(12, 3))
for ax, bins in zip(axes, [5, 30, 300]):
    ax.hist(ok, bins=bins)
    ax.set_title(f"bins={bins}")
fig.tight_layout()
```

Удобно задавать корзины «круглой» ширины, тогда столбцы легко читать. `range` ограничивает диапазон: `bins=24, range=(0, 120)` — 24 корзины по 5 минут от 0 до 120.

### Разберём вместе: гистограмма руками

Десять доставок: 12, 18, 22, 25, 27, 31, 33, 38, 45, 70 минут. Разложим по корзинам шириной 10 минут:

| корзина | какие попали | сколько |
|---|---|---|
| 10–20 | 12, 18 | 2 |
| 20–30 | 22, 25, 27 | 3 |
| 30–40 | 31, 33, 38 | 3 |
| 40–50 | 45 | 1 |
| 50–60 | — | 0 |
| 60–70 | — | 0 |
| 70–80 | 70 | 1 |

Высота столбца — число доставок в корзине. Две пустые корзины между 45 и 70 сразу показывают: 70 минут — одиночка, далеко от остальных. В таблице из десяти чисел это легко пропустить, на картинке — нет.

Внутренняя граница принадлежит корзине справа: 70 попадает в 70–80. Поэтому одно и то же значение на границе может «переехать» при сдвиге корзин — ещё одна причина пробовать разную ширину.

Исключение одно — **самая последняя корзина**: она включает и свою правую границу, иначе максимальное значение не попало бы никуда. Так было в предикте выше: при `bins=3` корзины — 1–4, 4–7, 7–10, и 10 стоит на правой границе последней, но посчитано в ней.

::: figure hist-by-hand
Десять доставок по корзинам в 10 минут: высота стопки — число в корзине. Две пустые корзины отделяют 70 минут от остальных; 70 стоит на границе и уходит в правую корзину.
:::

```python
import numpy as np
counts, edges = np.histogram([12, 18, 22, 25, 27, 31, 33, 38, 45, 70], bins=range(10, 90, 10))
print(counts.tolist())
print(edges.tolist())
```

Что здесь происходит:

- **numpy** (`np`) — библиотека для вычислений над массивами чисел, на ней построены pandas и matplotlib. Здесь из неё нужна одна функция;
- `np.histogram` считает то же, что `ax.hist`, но **без картинки**: только высоты столбцов `counts` и границы корзин `edges`. Удобно, когда нужны сами числа;
- в `bins` здесь передано не число корзин, а **список границ**: `range(10, 90, 10)` — это 10, 20, …, 80. Восемь границ дают семь корзин 10–20, …, 70–80 — ровно как в таблице. `ax.hist` понимает `bins` так же: число — «раздели диапазон поровну», список — «вот границы».

{{practice: five-min}}

## Форма распределения

Три формы встречаются чаще всего:

- **симметричное** — горб посередине, хвосты одинаковые; среднее ≈ медиана;
- **скошенное вправо** — длинный хвост больших значений (время, деньги, расстояния); среднее **больше** медианы;
- **с двумя горбами** — обычно в данных смешаны две разные группы (например, пешие и авто-курьеры).

У скошенного распределения хвост тянет среднее за собой, а медиана остаётся на месте:

::: predict
```python static
import pandas as pd
s = pd.Series([20, 25, 30, 35, 200])
print(s.mean(), s.median())
```

- `30.0 30.0`
- [x] `62.0 30.0`
- `62.0 62.0`

Почему: одно большое значение 200 подняло среднее до 62, а медиана — середина упорядоченного ряда — осталась 30. Поэтому для времени, денег и расстояний медиана обычно честнее среднего.
:::

::: figure mean-median
Тот же ряд 20, 25, 30, 35, 200 на оси: медиана — третье значение по порядку, а среднее одна долгая доставка утащила к 62.
:::

::: tip Аналогия
За стойкой девять гостей заплатили по 300 ₽, а десятый взял кофе на весь офис за 3000 ₽. Средний чек — 570 ₽, хотя так не платил никто, а медиана — 300 ₽, чек типичного гостя. Но медиана честнее не всегда — для выручки за день нужна сумма, а в ней большой заказ законно весит много.
:::

Покажем среднее и медиану прямо на гистограмме вертикальными линиями:

```python
import pandas as pd
import matplotlib.pyplot as plt

d = pd.read_csv("deliveries.csv")
km = d["distance_km"]
fig, ax = plt.subplots(figsize=(8, 3.5))
ax.hist(km, bins=30, color="lightgray")
ax.axvline(km.median(), color="tab:blue", linestyle="--", label=f"медиана {km.median():.1f}")
ax.axvline(km.mean(), color="tab:red", linestyle="--", label=f"среднее {km.mean():.1f}")
ax.legend()
ax.set_title("Расстояние доставки, км")
```

`label` у линии и `ax.legend()` — подпись в легенде.

::: quiz
У времени доставки среднее заметно больше медианы. Что это говорит о распределении?

- [x] У него длинный хвост вправо: немного очень долгих доставок тянут среднее вверх
  > Медиана устойчива к хвосту, среднее — нет. Поэтому для типичной доставки в отчёте лучше медиана.
- [ ] Большинство доставок дольше среднего
  > Наоборот: при хвосте вправо больше половины доставок короче среднего.
- [ ] В данных ошибка: среднее и медиана должны совпадать
  > Они совпадают только у симметричных распределений.
- [ ] Хвост влево: есть очень быстрые доставки
  > Хвост влево тянул бы среднее вниз, ниже медианы.
:::

{{practice: skew, vline}}

## Квантили: язык для бизнеса

Медиана — квантиль 0.5. Не менее половины наблюдений лежат на уровне медианы или ниже, и не менее половины — на её уровне или выше. Квантиль 0.9 даёт ориентир для 90 % наблюдений. Если несколько доставок заняли ровно столько же минут, проверьте долю с включённой границей.

```python
import pandas as pd
d = pd.read_csv("deliveries.csv")
t = d[d["actual_min"].between(1, 299)]["actual_min"]
print(t.quantile([0.5, 0.75, 0.9, 0.95]))
```

Формулировка для отчёта: «Около половины доставок заняли не более 33 минут, около 90 % — не более 48». Сверьте вторую границу сами: `(t < 48).sum()` даёт 1 645 доставок, `(t <= 48).sum()` — 1 657 из 1 841. Разница — 12 доставок ровно за 48 минут.

::: sql
`PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY actual_min)` — квантиль 0.9 в SQL. Для совпадения с примером отберите `WHERE actual_min BETWEEN 1 AND 299`.
:::

{{practice: p90}}

## Целые значения: столбцы, а не гистограмма

Число позиций в заказе — от 1 до 6. Гистограмма для таких данных неудобна: корзины ложатся между целыми числами. Лучше просто посчитать каждое значение:

```python
import pandas as pd
import matplotlib.pyplot as plt

d = pd.read_csv("deliveries.csv")
counts = d["items"].value_counts().sort_index()
fig, ax = plt.subplots(figsize=(6, 3))
ax.bar(counts.index, counts.values)
ax.set_title("Позиций в заказе")
ax.set_xlabel("позиций")
ax.set_ylabel("заказов")
```

::: warn Типичные ошибки
- **Гистограмма без очистки.** Одно время «1440 минут» растянет ось, и все нормальные доставки сожмутся в один столбец.
- **Корзин слишком мало или много.** 5 корзин прячут форму, 500 — превращают её в шум; пробуйте 2–3 варианта.
- **Гистограмма для целых значений.** Позиции 1–6 — это категории, рисуйте столбцы `value_counts().sort_index()`.
- **Среднее как «типичное».** При хвосте вправо типичное значение — медиана.
:::

{{practice: items}}

## Сравнить два распределения

Две гистограммы на одной оси с прозрачностью `alpha` показывают, чем группы отличаются. При `density=True` площадь всех столбцов каждой группы в показанном диапазоне равна 1. Высота — плотность в 1/мин. Если в корзине шириной 2 минуты оказались 4 из 10 показанных доставок, площадь равна 4/10 = 0.4, а высота — 0.4/2 = 0.2.

```python
import pandas as pd
import matplotlib.pyplot as plt

d = pd.read_csv("deliveries.csv")
ok = d[d["actual_min"].between(1, 299)]
fig, ax = plt.subplots(figsize=(8, 3.5))
for courier in ["пеший", "авто"]:
    ax.hist(ok.loc[ok["courier"] == courier, "actual_min"], bins=30, range=(0, 90),
            alpha=0.5, density=True, label=courier)
ax.legend()
ax.set_title("Время доставки: пешие и авто")
ax.set_xlabel("Время, мин")
ax.set_ylabel("Плотность, 1/мин")
```

Пешие курьеры в среднем возят дольше, хотя ездят на короткие расстояния. Запомним это — вернёмся в проекте.

::: warn Типичная ошибка
**Сравнение групп разного размера по высоте.** Без `density=True` группа, где доставок больше, выше почти во всех корзинах, и кажется, что «у неё больше долгих доставок», хотя форма может быть та же. Задайте одинаковые границы корзин и сравнивайте площади соответствующих столбцов.
:::

::: quiz
После очистки доставок на авто почти в полтора раза больше, чем пеших. Зачем при сравнении их гистограмм на одной оси ставить `density=True`?

- [x] Чтобы площадь каждой гистограммы равнялась единице и можно было сравнить формы при разном числе доставок
  > Вопрос «чем распределения отличаются» — про форму: где горб, насколько длинный хвост. `density=True` приводит группы к одному масштабу.
- [ ] Чтобы убрать выбросы из обеих групп
  > `density` не отбрасывает значения; выбросы убирают отдельно — через `between` или `range`.
- [ ] Чтобы у обеих групп было одинаковое число корзин
  > Число корзин задаёт `bins` (а общую сетку — `range`), `density` на это не влияет.
- [ ] Чтобы гистограммы не перекрывали друг друга
  > Перекрытие делает читаемым прозрачность `alpha`, а не `density`.
:::

{{practice: compare, delay}}

Если в примере было 11 доставок и одна оказалась за пределами показанного диапазона, площадь 0.4 относится к 10 показанным. Во всей группе в эту корзину попали 4 из 11 доставок. Подпишите окно и число исключённых; медиану полной группы можно считать без обрезки.

## Практика

## task: hist-km | Гистограмма расстояний | warmup

Нарисуйте гистограмму расстояния доставки (`distance_km`) с 30 корзинами и заголовком «Расстояние, км».

### starter
```python
import pandas as pd
import matplotlib.pyplot as plt

d = pd.read_csv("deliveries.csv")

```

### check
```python
import numpy as _np
import pandas as _pd
from matplotlib.patches import Rectangle as _Rectangle, Polygon as _Polygon, StepPatch as _StepPatch
km = _pd.read_csv('deliveries.csv')['distance_km'].dropna().to_numpy()
ax = ax_of()
candidates = []
patches = list(ax.patches)
if len(patches) == 30 and all(isinstance(p,_Rectangle) for p in patches):
    bars = sorted(patches,key=lambda p:p.get_x()+p.get_width()/2)
    centers = _np.array([p.get_x()+p.get_width()/2 for p in bars])
    widths = _np.array([p.get_width() for p in bars])
    heights = _np.array([p.get_height() for p in bars])
    assert all(close(p.get_y(),0) for p in bars), 'Корзины числа доставок должны начинаться от нуля по оси Y.'
    spacing = _np.diff(centers)
    assert _np.isfinite(centers).all() and _np.isfinite(widths).all() and (spacing>0).all() and (widths>0).all(), 'Корзины должны иметь конечные границы расстояний и положительную ширину.'
    # rwidth may leave gaps between bars; infer the actual bins, not the rectangles' widths.
    for align, ratios in [('mid',(widths[:-1]+widths[1:])/(2*spacing)),('left',widths[:-1]/spacing),('right',widths[1:]/spacing)]:
        ratio = ratios.mean()
        if ratio>0 and _np.allclose(ratios,ratio,rtol=1e-7,atol=1e-9):
            bin_widths=widths/ratio
            left = centers-bin_widths/2 if align=='mid' else centers if align=='left' else centers-bin_widths
            if _np.allclose(left[1:],left[:-1]+bin_widths[:-1],rtol=1e-7,atol=1e-7):
                candidates.append((_np.r_[left,left[-1]+bin_widths[-1]],heights))
elif len(patches)==1 and isinstance(patches[0],_StepPatch):
    data=patches[0].get_data()
    assert patches[0].orientation=='vertical', 'По горизонтальной шкале должны быть расстояния в км.'
    assert data.baseline is None or _np.allclose(data.baseline,0), 'Отсчёт числа доставок начинается от нуля.'
    candidates.append((_np.asarray(data.edges),_np.asarray(data.values)))
elif len(patches)==1 and isinstance(patches[0],_Polygon):
    vertices=patches[0].get_xy()
    segments=[(a[0],b[0],a[1]) for a,b in zip(vertices[:-1],vertices[1:]) if b[0]>a[0] and close(a[1],b[1])]
    if len(segments)==30:
        left,right,heights=map(_np.asarray,zip(*segments))
        if _np.allclose(right[:-1],left[1:]):
            candidates.append((_np.r_[left,right[-1]],heights))
assert candidates, 'Нужна гистограмма с 30 корзинами: допустимы столбцы, step, stepfilled и stairs.'
def _correct_histogram(edges,heights):
    if len(edges)!=31 or len(heights)!=30 or not _np.isfinite(edges).all() or not _np.isfinite(heights).all() or not (_np.diff(edges)>0).all():
        return False
    if (heights<0).any() or not _np.allclose(heights,_np.round(heights),rtol=0,atol=1e-7) or not close(heights.sum(),len(km)):
        return False
    eps=1e-7*max(1.,float(_np.abs(edges).max()))
    if km.min()<edges[0]-eps or km.max()>edges[-1]+eps:
        return False
    # Rendered edges can move by a floating-point ulp. Only samples on such an edge
    # may legitimately fall on either side; all other cumulative counts are exact.
    cumulative=_np.cumsum(heights)[:-1]
    return all(int((km<edge-eps).sum())<=count<=int((km<=edge+eps).sum()) for edge,count in zip(edges[1:-1],cumulative))
assert any(_correct_histogram(edges,heights) for edges,heights in candidates), 'Границы корзин — расстояния в км; высота каждой — число доставок с distance_km в её границах. Проверьте, не подставили ли amount или другую величину.'
assert ax.get_title()=='Расстояние, км', f'Заголовок: {ax.get_title()!r}.'
```

### hint
`fig, ax = plt.subplots()` — полотно; гистограмма — метод `ax.hist`.

### hint
`ax.hist(d["distance_km"], bins=30)` и `ax.set_title("Расстояние, км")`.

### solution
```python
import pandas as pd
import matplotlib.pyplot as plt

d = pd.read_csv("deliveries.csv")
fig, ax = plt.subplots(figsize=(8, 3.5))
ax.hist(d["distance_km"], bins=30)
ax.set_title("Расстояние, км")
```

## task: p90 | 90 % доставок | warmup

Оставьте доставки с временем от 1 до 299 минут и сохраните в `p90` квантиль 0.9 времени доставки, а в `p50` — медиану.

### starter
```python
import pandas as pd
d = pd.read_csv("deliveries.csv")

```

### check
```python
import pandas as _pd
a = _pd.read_csv('deliveries.csv')['actual_min']
t = a[a.between(1, 299)]
p50 = need('p50')
if close(p50, a.median()) and not close(p50, t.median()):
    raise AssertionError('p50 посчитан по всем данным, вместе с невозможными временами. Медиану считайте по отфильтрованным 1–299 минутам.')
assert close(p50, t.median()), f'p50 = {p50} не совпадает с медианой времени 1–299 минут. Проверьте фильтр between(1, 299) и что берёте median() (или quantile(0.5)).'
got = need('p90')
if close(got, a.quantile(0.9)) and not close(got, t.quantile(0.9)):
    raise AssertionError('p90 посчитан по всем данным. Сначала оставьте время от 1 до 299 минут.')
assert close(got, t.quantile(0.9)), f'p90 = {got} не совпадает с квантилем 0.9 времени 1–299 минут. Проверьте аргумент quantile: 0.9, а не 90.'
```

### hint
Сначала отфильтруйте время `between(1, 299)`, потом возьмите у получившегося столбца `quantile` — аргумент долей (0.9), не процентами.

### hint
`t = d.loc[d["actual_min"].between(1, 299), "actual_min"]`, затем `t.quantile(0.9)`; медиана — `t.median()` или `t.quantile(0.5)`.

### solution
```python
import pandas as pd
d = pd.read_csv("deliveries.csv")
t = d.loc[d["actual_min"].between(1, 299), "actual_min"]
p50 = t.median()
p90 = t.quantile(0.9)
```

## task: p-hist | Гистограмма суммы | warmup

Соберите программу, которая рисует гистограмму суммы заказа доставки.

### parsons
```python
import pandas as pd
import matplotlib.pyplot as plt
d = pd.read_csv("deliveries.csv")
fig, ax = plt.subplots(figsize=(8, 3))
ax.hist(d["amount"], bins=25)
ax.set_title("Сумма заказа, ₽")
```

### check
```python
ax = ax_of()
assert len(ax.patches) == 25, f'Столбцов {len(ax.patches)}, а нужно 25: гистограмма рисуется строкой ax.hist(...) после plt.subplots.'
assert ax.get_title() == 'Сумма заказа, ₽', f'Заголовок {ax.get_title()!r}: строка с set_title должна идти после plt.subplots.'
```

### hint
Полотно создаётся до рисования, заголовок — после.

### hint
Порядок: импорты → чтение `deliveries.csv` → `fig, ax = plt.subplots()` → `ax.hist(d["amount"], bins=...)` → `ax.set_title(...)`.

## task: five-min | Корзины по 5 минут | base

Нарисуйте гистограмму времени доставки (только от 1 до 299 минут) в диапазоне от 0 до 120 минут с корзинами по 5 минут. Подпишите ось X: «минут».

### starter
```python
import pandas as pd
import matplotlib.pyplot as plt

d = pd.read_csv("deliveries.csv")

```

### check
```python
# include-check: ch04_histograms.py
import pandas as _pd
a = _pd.read_csv('deliveries.csv')['actual_min']
counts, edges = _np.histogram(a[a.between(1, 299)], bins=24, range=(0,120))
ax = ax_of()
series = _histogram_series(ax, edges)
assert len(series) == 1 and _np.allclose(series[0][1], counts), 'Каждая корзина шириной 5 минут должна показывать своё число доставок.'
assert ax.get_xlabel() == 'минут', 'Укажите единицу времени на горизонтальной оси.'

```

### hint
Сначала отфильтруйте время: `t = d.loc[d["actual_min"].between(1, 299), "actual_min"]`.

### hint
`ax.hist(t, bins=24, range=(0, 120))` — 120 / 24 = 5 минут на корзину. Подпись — `ax.set_xlabel("минут")`.

### solution
```python
import pandas as pd
import matplotlib.pyplot as plt

d = pd.read_csv("deliveries.csv")
t = d.loc[d["actual_min"].between(1, 299), "actual_min"]
fig, ax = plt.subplots(figsize=(8, 3.5))
ax.hist(t, bins=24, range=(0, 120))
ax.set_xlabel("минут")
ax.set_title("Время доставки")
```

### explain
В корзине [30, 35) — 388 доставок. Заказ ровно за 30 минут попадает в неё. Если заменить у него 30 на 29, корзина [25, 30) вырастет на одну доставку, а [30, 35) уменьшится на одну.

## task: skew | Среднее против медианы | base

Сохраните в `mean_km` и `median_km` среднее и медиану расстояния (округлите до 2 знаков), а в `right_tail` — `True`, если среднее больше медианы (признак хвоста вправо).

### starter
```python
import pandas as pd
d = pd.read_csv("deliveries.csv")

```

### check
```python
import pandas as _pd
km = _pd.read_csv('deliveries.csv')['distance_km']
assert close(need('mean_km'), round(km.mean(), 2)), f'mean_km = {need("mean_km")}.'
assert close(need('median_km'), round(km.median(), 2)), f'median_km = {need("median_km")}.'
assert need('right_tail') == bool(km.mean() > km.median()), 'right_tail — результат сравнения среднего и медианы.'
```

### hint
`mean_km = round(d["distance_km"].mean(), 2)`, так же медиана.

### hint
`right_tail = mean_km > median_km`.

### solution
```python
import pandas as pd
d = pd.read_csv("deliveries.csv")
mean_km = round(d["distance_km"].mean(), 2)
median_km = round(d["distance_km"].median(), 2)
right_tail = mean_km > median_km
```

### explain
Среднее расстояние — 2.96 км, медиана — 2.5. Среднее больше: несколько дальних заказов тянут его вверх, а медиана на них не реагирует. Для отчёта «типичная доставка — 2.5 км» честнее, чем «в среднем 3 км».

## task: items | Позиции в заказе | base

Нарисуйте столбцы: сколько заказов с 1, 2, …, 6 позициями (по порядку числа позиций). В `share_1_2` сохраните долю заказов с одной или двумя позициями в процентах (1 знак).

### starter
```python
import pandas as pd
import matplotlib.pyplot as plt

d = pd.read_csv("deliveries.csv")

```

### check
```python
import pandas as _pd
it = _pd.read_csv('deliveries.csv')['items']
vc = it.value_counts().sort_index()
ax = ax_of()
assert [p.get_height() for p in ax.patches] == [float(v) for v in vc.values], 'Высоты — число заказов для 1, 2, …, 6 позиций по порядку. Нужны столбцы (bar), а не hist.'
assert close(need('share_1_2'), round(it.isin([1, 2]).mean() * 100, 1)), f'share_1_2 = {need("share_1_2")}.'
```

### hint
`d["items"].value_counts().sort_index()` и `ax.bar(...)`.

### hint
Доля: `d["items"].isin([1, 2]).mean() * 100`.

### solution
```python
import pandas as pd
import matplotlib.pyplot as plt

d = pd.read_csv("deliveries.csv")
counts = d["items"].value_counts().sort_index()
fig, ax = plt.subplots(figsize=(6, 3))
ax.bar(counts.index, counts.values)
ax.set_title("Позиций в заказе")
share_1_2 = round(d["items"].isin([1, 2]).mean() * 100, 1)
```

### explain
Одна или две позиции — 60 % заказов, дальше число заказов плавно падает: шесть позиций — лишь 94 случая. Столбцы по порядку числа позиций (а не по убыванию) сохраняют смысл шкалы: глаз видит «чем больше позиций, тем реже».

## task: vline | Линия медианы | base

Нарисуйте гистограмму времени доставки (от 1 до 299 минут, 40 корзин) и отметьте медиану вертикальной пунктирной линией (`linestyle="--"`).

### starter
```python
import pandas as pd
import matplotlib.pyplot as plt

d = pd.read_csv("deliveries.csv")
t = d.loc[d["actual_min"].between(1, 299), "actual_min"]

```

### check
```python
import pandas as _pd
a = _pd.read_csv('deliveries.csv')['actual_min']
med = a[a.between(1, 299)].median()
ax = ax_of()
assert len(ax.patches) == 40, f'Корзин {len(ax.patches)}, нужно 40.'
v = [l for l in ax.lines if len(set(l.get_xdata())) == 1]
assert v, 'Нет вертикальной линии: ax.axvline(...).'
assert close(float(v[0].get_xdata()[0]), med), f'Линия стоит на {v[0].get_xdata()[0]}, а должна — на медиане времени 1–299 минут: t.median() по отфильтрованным данным.'
assert v[0].get_linestyle() == '--', 'Линия должна быть пунктирной: linestyle="--".'
```

### hint
Сначала гистограмма: `ax.hist(t, bins=40)`, где `t` — время 1–299 минут.

### hint
`ax.axvline(t.median(), linestyle="--", color="red")`.

### solution
```python
import pandas as pd
import matplotlib.pyplot as plt

d = pd.read_csv("deliveries.csv")
t = d.loc[d["actual_min"].between(1, 299), "actual_min"]
fig, ax = plt.subplots(figsize=(8, 3.5))
ax.hist(t, bins=40)
ax.axvline(t.median(), linestyle="--", color="red")
ax.set_title("Время доставки и медиана")
```

### explain
Медиана — 33 минуты. Быстрее приехали 910 доставок, ещё 72 заняли ровно 33 минуты. Пунктир проходит через одну из корзин. Для точных счётчиков слева, на линии и справа сравните с 33 исходные значения.

## task: compare | Вело против авто | plus

Сравните распределения времени доставки у вело- и авто-курьеров (только время 1–299 минут): две гистограммы на одной оси, по 30 корзин в диапазоне 0–90 минут, `density=True`, `alpha=0.5`, с легендой («вело», «авто»). Сохраните в `medians` словарь «тип курьера → медиана времени» для этих двух типов.

### starter
```python
import pandas as pd
import matplotlib.pyplot as plt

d = pd.read_csv("deliveries.csv")
ok = d[d["actual_min"].between(1, 299)]

```

### check
```python
# include-check: ch04_histograms.py
import pandas as _pd
d = _pd.read_csv('deliveries.csv')
ok = d[d['actual_min'].between(1, 299)]
ax = ax_of()
legend = ax.get_legend()
labels = [t.get_text() for t in legend.get_texts()] if legend else []
assert sorted(labels) == ['авто', 'вело'], 'В легенде укажите обе группы: авто и вело.'
edges = _np.linspace(0, 90, 31)
series = _histogram_series(ax, edges)
assert len(series) == 2, 'На одной оси нужны два распределения по 30 интервалов.'
for handle, label in zip(legend.legend_handles, labels):
    expected = _np.histogram(ok.loc[ok['courier']==label, 'actual_min'], bins=edges, density=True)[0]
    color, hatch = _histogram_style(handle)
    matches = [artists for artists, heights in series if heights.shape==expected.shape and _np.allclose(heights, expected, atol=1e-7, rtol=0)
               and all(_np.allclose(_histogram_style(a)[0], color) and _histogram_style(a)[1]==hatch for a in artists)]
    assert matches, f'{label}: проверьте высоты плотности, интервалы 0–90 и соответствие легенды именно этой группе.'
    assert all(close(a.get_alpha(), .5) for a in matches[0]), 'Полупрозрачность обеих гистограмм — alpha=0.5.'
want = {c: ok.loc[ok['courier'] == c, 'actual_min'].median() for c in ('вело', 'авто')}
got = dict(need('medians'))
assert set(got) == set(want), f'Ключи medians: {sorted(got)} — нужны ровно "вело" и "авто".'
assert all(close(got[k], want[k]) for k in want), f'medians = {got}: медианы не совпадают. Считайте по ok (время 1–299 минут), отдельно для каждого типа курьера: ok.loc[ok["courier"] == c, "actual_min"].median().'
```

### hint
Как в примере раздела «Сравнить два распределения»: цикл по двум типам курьера, в каждом шаге — своя гистограмма на той же оси `ax` с подписью `label`, в конце `ax.legend()`.

### hint
Внутри цикла: `t = ok.loc[ok["courier"] == c, "actual_min"]` и `ax.hist(t, bins=30, range=(0, 90), density=True, alpha=0.5, label=c)`. Медиану той же `t` можно сразу положить в словарь.

### hint
```python static
medians = {}
fig, ax = plt.subplots(figsize=(8, 3.5))
for c in ["вело", "авто"]:
    t = ...
    ax.hist(t, bins=30, range=(0, 90), density=True, alpha=0.5, label=c)
    medians[c] = ...
ax.legend()
```

### solution
```python
import pandas as pd
import matplotlib.pyplot as plt

d = pd.read_csv("deliveries.csv")
ok = d[d["actual_min"].between(1, 299)]
medians = {}
fig, ax = plt.subplots(figsize=(8, 3.5))
for c in ["вело", "авто"]:
    t = ok.loc[ok["courier"] == c, "actual_min"]
    ax.hist(t, bins=30, range=(0, 90), density=True, alpha=0.5, label=c)
    medians[c] = t.median()
ax.legend()
ax.set_title("Время доставки: вело и авто")
```

### explain
Медианы почти равны — 32 минуты у вело и 31 у авто, а формы различаются: у авто хвост вправо длиннее (дальние заказы), у вело пик выше. `density=True` делает площадь каждой гистограммы равной 1 — без него группа с большим числом доставок выглядела бы «выше» просто из-за объёма.

## task: delay | Опоздание | star

Посчитайте опоздание `delay = actual_min − promised_min` (только доставки с временем 1–299 минут). Нарисуйте гистограмму опоздания с корзинами по 5 минут в диапазоне от −40 до 40 и отметьте ноль вертикальной линией. Сохраните в `late_pct` долю доставок, привезённых позже обещанного (`delay > 0`), в процентах с одним знаком.

### starter
```python
import pandas as pd
import matplotlib.pyplot as plt

d = pd.read_csv("deliveries.csv")

```

### check
```python
import pandas as _pd
d = _pd.read_csv('deliveries.csv')
ok = d[d['actual_min'].between(1, 299)]
dl = ok['actual_min'] - ok['promised_min']
ax = ax_of()
# include-check: ch04_histograms.py
counts, edges = _np.histogram(dl, bins=16, range=(-40, 40))
series = _histogram_series(ax, edges)
assert len(series) == 1 and _np.array_equal(series[0][1], counts), 'Проверьте число доставок в каждом интервале разницы actual_min − promised_min, от −40 до 40 минут.'
assert any(len(set(l.get_xdata())) == 1 and float(l.get_xdata()[0]) == 0 for l in ax.lines), 'Отметьте ноль: ax.axvline(0).'
lp = need('late_pct')
all_dl = d['actual_min'] - d['promised_min']
if close(lp, round((all_dl > 0).mean() * 100, 1)) and not close(lp, round((dl > 0).mean() * 100, 1)):
    raise AssertionError(f'late_pct = {lp} посчитан без фильтра: сначала оставьте доставки с временем 1–299 минут.')
assert close(lp, round((dl > 0).mean() * 100, 1)), f'late_pct = {lp}. Нужна доля delay > 0 (строго позже обещанного) среди доставок 1–299 минут, в процентах (× 100) с 1 знаком.'
```

### hint
Три шага: отфильтровать время 1–299, вычесть обещанное из фактического, нарисовать гистограмму с `range` и отметкой нуля (`ax.axvline`, как линия медианы в разделе «Форма распределения»).

### hint
`delay = ok["actual_min"] - ok["promised_min"]`. От −40 до 40 — 80 минут, по 5 минут — 16 корзин. Доля опозданий — среднее от условия `delay > 0`: `True` считается как 1, `False` — как 0.

### hint
```python static
ok = d[d["actual_min"].between(1, 299)]
delay = ...
fig, ax = plt.subplots(figsize=(8, 3.5))
ax.hist(delay, bins=16, range=(-40, 40))
ax.axvline(0, color="red")
late_pct = round(... * 100, 1)
```

### solution
```python
import pandas as pd
import matplotlib.pyplot as plt

d = pd.read_csv("deliveries.csv")
ok = d[d["actual_min"].between(1, 299)]
delay = ok["actual_min"] - ok["promised_min"]
fig, ax = plt.subplots(figsize=(8, 3.5))
ax.hist(delay, bins=16, range=(-40, 40))
ax.axvline(0, color="red")
ax.set_title("Фактическое время минус обещанное, мин")
late_pct = round((delay > 0).mean() * 100, 1)
```

### explain
На рисунке 1 839 доставок. Две задержки больше 40 минут остались за рамкой. Корзина [0, 5) включает 42 доставки ровно в обещанный срок. Для доли считайте строго положительное `delay` по всем 1 841 доставке с пригодным временем. Получится 441 опоздание (24.0 %).
