---
title: "Проект: почему доставка опаздывает"
lead: "Финал главы. Руководитель доставки просит выяснить, как часто опаздывают заказы и что стоит проверить в пилоте. Подготовьте блокнот с расчётами, графиками и выводами."
files: [deliveries.csv]
recap:
  - "Исследование начинается с вопроса и метрики, а заканчивается выводами с цифрами, размерами групп и ограничениями."
  - "Сначала масштаб проблемы (как часто и насколько), потом поиск факторов, потом проверка смешения."
  - "Каждую найденную связь проверяйте вторым способом: срез внутри групп, другой разрез времени."
  - "Рекомендации формулируйте как варианты с цифрами: решение принимает бизнес."
  - "По желанию оформите расчёты в функцию, чтобы пересчитывать отчёт за другой период."
  - "Свою закономерность доказывают так же, как заданную: группа условием, размер группы, доля в группе против доли вне её, проверка смешения, ограничение."
  - "Главный вывод с цифрой масштаба — в начало отчёта, сразу после цели; журнал очистки — ниже, в предобработке."
  - "Проект сдаётся блокнотом по шаблону: цель и главное → данные → предобработка → анализ → выводы; после каждого раздела — markdown-вывод; перед сдачей — Restart & Run All и `check_notebook.py`."
---

## Задача

> С осени мы возим кофе курьерами, и гости жалуются на опоздания. Разберитесь: насколько всё плохо, где и почему опаздываем и что можно сделать. Нужны цифры, а не ощущения.

Данные — `deliveries.csv`: все доставки за сентябрь–ноябрь.

## План

1. Очистить данные и записать, что убрали.
2. Масштаб: как часто и насколько опаздываем.
3. Какой признак сильнее всего связан с опозданиями.
4. Определить тип курьеров с наибольшей долей опозданий. Сопоставить группы при одинаковом обещании и проверить, какой срок выполним для выбранной группы.
5. Кофейня KZN-2: она медленнее сама по себе или из-за состава заказов.
6. Снег и динамика по неделям.
7. Что чувствует гость: оценки и опоздания.
8. **Ваш шаг:** две закономерности, которых нет в плане, — найти и доказать цифрами.
9. По желанию — отчёт одной функцией.

Соберите шаги 1–8 в блокнот-отчёт и выполните самопроверку.

::: quiz
Отчёт «почему доставка опаздывает» для руководителя. Что поставить в начало?

- [x] Главный вывод одной-двумя фразами и цифру масштаба проблемы
  > Руководитель читает начало. Детали, графики и журнал очистки — ниже, для тех, кто хочет проверить.
- [ ] Журнал очистки данных
  > Он нужен для доверия к цифрам, но не первым: журнал стоит в разделе «Предобработка», после главного вывода. Руководитель заглянет в него, когда захочет проверить цифры.
- [ ] Описание всех столбцов таблицы
  > Это справочная информация, а не ответ на вопрос.
- [ ] Все графики подряд, выводы в конце
  > Без вывода в начале читатель сам не поймёт, на что смотреть.
:::

## Разберём вместе: журнал очистки как часть отчёта

Шаг 1 кажется технической мелочью. Но когда руководитель прочитает главный вывод, первым делом он спросит: «а вы ничего не выбросили?» Ответ на этот вопрос — журнал очистки. В отчёте он стоит не первым, а в разделе «Предобработка», но готовить его нужно сразу. Посчитаем заранее, что получится:

1. В выгрузке **1 877** доставок.
2. У **25** доставок время не записано (`actual_min` пустой). Причину пропуска по этому полю установить нельзя.
3. У **11** время вне рабочего диапазона от 1 до 299 минут включительно. У шести время нулевое или отрицательное. Для пяти доставок от 735 до 1 281 минуты запросим время вручения. До сверки исключим эти строки из расчёта.
4. Остаётся 1 877 − 25 − 11 = **1 841** доставка — 98 % выгрузки.

::: figure clean-journal
Журнал очистки шага 1. Из 1 877 строк исключили 25 без времени и 11 со временем вне рабочего диапазона.
:::

Среди 1841 доставки с пригодным временем опоздала 441 (24.0 %); статус ещё 36 из 1877 неизвестен. Если все они вовремя, доля всей выгрузки 441/1877 = 23.5 %, если все опоздали — 477/1877 = 25.4 %. Это границы крайних сценариев, а не доверительный интервал. Малый общий процент исключений не гарантирует малой ошибки в сегменте: у авто границы 30/581–45/581 (5.2–7.7 %). Проверьте концентрацию потерь по группам.

Если все пять долгих доставок подтвердятся как реальные опоздания, верните их в числитель и знаменатель. При таком правиле получим 446/1846 вместо 441/1841.

::: warn Типичные ошибки проекта
- **Очистка без журнала.** Читатель не знает, на каких данных выводы.
- **Средняя вместо медианы для времени.** Хвост долгих доставок тянет среднее вверх.
- **Вывод про кофейню без учёта состава.** KZN-2 может быть медленной из-за доли пеших курьеров, а не сама по себе.
- **Неполные недели в динамике.** Первая и последняя неделя — «провалы», которых не было.
:::

Начиная со второго шага, перед задачей курс сам готовит таблицу `ok` — доставки с временем 1–299 минут и столбцами `late`, `delay`, `hour`.

::: tip
Это повторение всей главы и уроков «Аномалии и проверка на здравый смысл» и «Очистка целиком: функция и проверки» из главы 3. В подсказках указано, на какой урок опирается шаг.
:::

## Шаг 8 — ваш: найдите две закономерности сами

В шагах 2–7 вопросы задаёт курс. В настоящей работе их никто не задаёт: руководитель ждёт, что аналитик сам заметит то, о чём не спрашивали. Поэтому в шаге 8 подсказок по содержанию нет — только правила игры.

**Что искать.** Группу доставок, где доля опозданий заметно отличается от остальных. Группу задаёте условием `query` по признакам `distance_km`, `items`, `amount`, `hour`, `created` (например, день недели — `created.dt.dayofweek`). Курьер, погода, кофейня и обещание подробно разобраны в шагах 4–6 — их можно добавлять в условие только вместе с одним из этих признаков.

**Чего не брать.** `actual_min`, `delay`, `late` определяют, была ли доставка поздней. Оценку `rating` гость оставляет после доставки. Для своих срезов берите признаки, известные до её завершения.

**Когда находка засчитывается:**

1. в группе не меньше 50 доставок, и вне группы — тоже;
2. доля опозданий в группе отличается от доли вне группы хотя бы на 5 процентных пунктов;
3. у двух находок разные признаки из списка выше. Если сочетаете несколько, не повторяйте их во второй находке. `amount` и `items` считаются **одним** признаком «размер заказа». В этой выгрузке они тесно связаны: `ok[["amount", "items"]].corr()` даёт 0.95. Проверьте, насколько перекрываются выбранные группы. Например, в другой выгрузке 75 из 80 обращений через приложение попадают и в группу обращений со смартфонов. Такое сравнение почти повторяет предыдущий срез;
4. вывод записан по четырём частям из урока «EDA по плану: от вопроса к выводу»: наблюдение, цифра, размер группы, ограничение.


::: figure own-pattern
Путь своей находки: группа условием → размер не меньше 50 в группе и вне её → перепад от 5 п.п. → проверка смешения → вывод из четырёх частей.
:::

**Как искать.** Пройдите признаки по одному. По гистограмме и долям опозданий по корзинам (`pd.cut`) или по значениям выберите границу и объясните свой выбор. Посчитайте, сколько доставок из скольких опоздало внутри группы и вне её. Повторите сравнение внутри одного типа курьера, где в обеих группах есть наблюдения. Если результат изменился или в одной группе мало доставок, отразите это в ограничении.

::: note Что проверит курс
Проверка пересчитает размер и доли для каждой группы по условию `query` и проверит, что поле «вывод» содержит текст. Содержание вывода сверьте по четырём частям при самопроверке блокнота.
:::

## Сдайте проект блокнотом

Шаги в браузере проверяются по одному. Но руководителю нужен один документ, который открывается, перезапускается и читается сверху вниз, — блокнот-отчёт. Соберите в нём весь проект.

::: figure project-report-main
Разделы шаблона сверху вниз и самопроверка перед сдачей. Главный вывод стоит сразу после цели, журнал очистки — ниже, в предобработке.
:::

1. **Скачайте** [шаблон отчёта о доставках](../notebooks/ch04-project-template.ipynb) и сохраните как `delivery_delays.ipynb`. Положите [deliveries.csv](../data/deliveries.csv) в `data/` рядом с блокнотом или в `../data/`. В распакованном курсе можно работать из `site/notebooks/`. Первая ячейка загружает выбранный файл и показывает, где нашла его. Для другого периода поменяйте `DELIVERIES_FILE` в этой ячейке.
2. **Раздел «Цель»** — вопрос руководителя одной фразой, метрика (доля доставок позже обещанного) и сразу под ними абзац **«Главное»**: 2–3 фразы с масштабом и группой, где сосредоточены нарушения. Укажите число опозданий, знаменатель, границы доли для всей выгрузки и результат для выбранной группы при одном обещании. Для каждого предложенного срока назовите тип курьера, прежнее обещание и сколько доставок из этой подгруппы попало бы в новый срок. Например: «Для [тип] с прежним обещанием [X] минут проверим [Y] минут: в прошлой выгрузке уложились бы [n] из [N]». Если предлагаете срок и для другой подгруппы, пересчитайте для неё оба числа. Абзац пишут в конце работы и ставят первым.
3. **Разделы «Данные» и «Предобработка»** — загрузка и журнал очистки из шага 1 таблицей.
4. **Раздел «Анализ»** — по подразделу на каждый шаг 2–8: код, график с заголовком-выводом, под ним markdown-вывод с цифрами. В подписях и выводах используйте числа из переменных. Например, после расчёта можно вывести `display(Markdown(f"В группе {len(group)} доставок."))`, где `group` — отобранные вами строки.
5. **Раздел «Выводы и рекомендации»** — все находки по порядку важности, включая ваши две, затем варианты действий с цифрами и ограничения. Для пилота назовите группу и оба срока, покажите, сколько из скольких прошлых доставок уложились бы в новый срок. В плане будущего пилота предусмотрите две метрики: своевременность среди доставленных заказов и конверсию среди всех гостей, увидевших обещание, включая отказавшихся от заказа. В `deliveries.csv` есть только доставки. Для конверсии потребуются показы срока и сведения о том, кто оформил заказ.
6. **Самопроверка.** **Kernel → Restart Kernel and Run All Cells**, сохраните блокнот с выводами. Скачайте [check_notebook.py](../notebooks/check_notebook.py) — положите его рядом с блокнотом и запустите в терминале:

   ```sh
   uv run python check_notebook.py delivery_delays.ipynb
   ```

   Скрипт выполнит блокнот с чистого ядра. Полученные при проверке выводы он в ваш файл не запишет. В сообщениях ищите, что исправить: ошибки при запуске, абсолютные пути, закомментированный код, разделы без вывода. Запускайте, пока список не станет пустым. Если переменные названы как в шагах и у вас есть архив курса, `uv run python check_notebook.py delivery_delays.ipynb --project ch04/09-project --course ПАПКА_КУРСА` сверит и числа с эталонами шагов (`ПАПКА_КУРСА` — путь к архиву; если блокнот лежит внутри него, `--course` можно не писать). Без архива пропустите этот шаг: числа вы уже сверили в задачах на сайте.

::: note Сделайте в своём блокноте
1. Пройдите шаги 1–8 в браузере. Функция `delivery_report` из шага 9 по желанию.
2. Перенесите решения в шаблон. Для каждого шага добавьте подраздел с выводом.
3. Перечитайте только markdown-ячейки: понятен ли из них весь отчёт без кода? Видны ли в начале главный вывод и цифра масштаба?
4. Restart & Run All и `check_notebook.py` — до чистого результата.
:::

Для самостоятельной сдачи достаточно локального блокнота. По желанию попросите коллегу запустить его и сверить выводы. Публикация тоже по желанию.

## Практика

## task: clean | Шаг 1. Очистка и журнал | base

Загрузите `deliveries.csv` (`created` — датой) и оставьте доставки с временем от 1 до 299 минут в `ok`. Добавьте столбцы `late` (опоздание: факт больше обещанного), `delay` (факт минус обещанное) и `hour` (час заказа). Соберите журнал `log` — словарь:

- `"всего"` — строк в выгрузке;
- `"без времени"` — с пустым `actual_min`;
- `"невозможное время"` — с заполненным временем вне 1–299 минут. Это прежний ключ журнала для всех значений вне рабочего диапазона, в том числе долгих доставок, которые требуют сверки;
- `"осталось"` — строк в `ok`.

### starter
```python
import pandas as pd
```

### check
```python
import pandas as _pd
d = _pd.read_csv('deliveries.csv', parse_dates=['created'])
o = need('ok', _pd.DataFrame)
assert len(o) == d['actual_min'].between(1, 299).sum(), f'В ok {len(o)} строк — оставьте время 1–299.'
for c in ('late', 'delay', 'hour'):
    assert c in o.columns, f'В ok нет столбца {c}.'
assert (o['late'] == (o['actual_min'] > o['promised_min'])).all(), 'late — actual_min > promised_min.'
assert (o['hour'] == o['created'].dt.hour).all(), 'hour — час из created (created должен быть датой).'
want = {'всего': len(d), 'без времени': int(d['actual_min'].isna().sum()),
        'невозможное время': int((d['actual_min'].notna() & ~d['actual_min'].between(1, 299)).sum()),
        'осталось': int(d['actual_min'].between(1, 299).sum())}
got = dict(need('log'))
assert got == want, f'log = {got}, а нужно {want}.'
assert (o['delay'] == o['actual_min'] - o['promised_min']).all(), 'delay = actual_min - promised_min: положительное значение — опоздание.'

_want = d[d['actual_min'].between(1,299)].copy()
assert 'delivery_id' in o.columns and o['delivery_id'].is_unique, 'Сохраните уникальный delivery_id каждой доставки.'
assert set(o['delivery_id'])==set(_want['delivery_id']), 'В ok нужны все исходные доставки со временем 1–299 минут.'
_got = o.set_index('delivery_id').reindex(_want['delivery_id'])
_ref = _want.set_index('delivery_id')
for _col in _ref.columns:
    assert _col in _got.columns, f'Из ok пропал исходный столбец {_col}.'
    _a, _b = _got[_col], _ref[_col]
    assert ((_a == _b) | (_a.isna() & _b.isna())).all(), f'Исходные значения {_col} изменились. В этом шаге отбираем строки, затем добавляем late, delay и hour.'
```

### hint
Уроки «Аномалии и проверка на здравый смысл» и «Очистка целиком: функция и проверки» (глава 3): маска `d["actual_min"].between(1, 299)`; пропуски она тоже отбрасывает.

### hint
Для ключа `"невозможное время"` найдите заполненные значения вне рабочего диапазона: `d["actual_min"].notna() & ~d["actual_min"].between(1, 299)`.

### solution
```python
import pandas as pd
d = pd.read_csv("deliveries.csv", parse_dates=["created"])
ok = d[d["actual_min"].between(1, 299)].copy()
ok["late"] = ok["actual_min"] > ok["promised_min"]
ok["delay"] = ok["actual_min"] - ok["promised_min"]
ok["hour"] = ok["created"].dt.hour
log = {
    "всего": len(d),
    "без времени": d["actual_min"].isna().sum(),
    "невозможное время": (d["actual_min"].notna() & ~d["actual_min"].between(1, 299)).sum(),
    "осталось": len(ok),
}
log
```

### explain
Из 1 877 строк исключены 25 без времени и 11 со временем вне рабочего диапазона. На оставшихся 1 841 строках опоздала 441 доставка. Среди всех 1 877 доставок доля нарушений могла составить от 23.5 % до 25.4 %, в зависимости от исходов 36 исключённых. Для вывода по одному курьеру пересчитайте границы в его группе.

## task: scale | Шаг 2. Масштаб проблемы | base

Таблица `ok` уже готова (`late`, `delay`, `hour`). Сохраните:

- `late_pct` — долю опозданий, % (1 знак);
- `late_median` — медиану опоздания **среди опоздавших** доставок, мин;
- `p90_late` — квантиль 0.9 опоздания среди опоздавших.

Нарисуйте гистограмму `delay` от −40 до 40 минут с корзинами по 5 минут и линией на нуле.

### setup
```python
import pandas as _pd0
import math as _m0
def _ref_ok(raw=None):
    d = _pd0.read_csv('deliveries.csv', parse_dates=['created']) if raw is None else raw.copy()
    o = d[d['actual_min'].between(1, 299)].copy()
    o['late'] = o['actual_min'] > o['promised_min']
    o['delay'] = o['actual_min'] - o['promised_min']
    o['hour'] = o['created'].dt.hour
    return o
ok = _ref_ok()
```

### starter
```python
import pandas as pd
import matplotlib.pyplot as plt
# ok — доставки с правдоподобным временем, есть late, delay, hour
ok.head(3)
```

### check
```python
import pandas as _pd
o = _ref_ok()
assert close(need('late_pct'), round(o['late'].mean() * 100, 1)), f'late_pct = {need("late_pct")}.'
lt = o.loc[o['late'], 'delay']
assert close(need('late_median'), lt.median()), f'late_median = {need("late_median")}, а нужно {lt.median()} (только опоздавшие).'
assert close(need('p90_late'), lt.quantile(0.9)), f'p90_late = {need("p90_late")}.'
ax = ax_of()
assert len(ax.patches) == 16, 'Гистограмма: bins=16, range=(-40, 40).'
assert any(len(set(l.get_xdata())) == 1 and float(l.get_xdata()[0]) == 0 for l in ax.lines), 'Отметьте ноль: ax.axvline(0).'
import numpy as _np
_counts, _edges = _np.histogram(o['delay'], bins=16, range=(-40, 40))
assert all(close(p.get_x(), x) and close(p.get_width(), w) and close(p.get_height(), n) for p, x, w, n in zip(ax.patches, _edges[:-1], _np.diff(_edges), _counts)), 'Гистограмма должна показывать распределение actual_min - promised_min с bins=16, range=(-40,40).'

```

### hint
Урок «Распределения и гистограммы»: квантили и гистограмма опоздания. Опоздавшие — `ok.loc[ok["late"], "delay"]`.

### hint
Медиана и квантиль 0.9 опоздания среди опоздавших — `late_delay.median()` и `late_delay.quantile(0.9)`.

### solution
```python
import pandas as pd
import matplotlib.pyplot as plt
late_pct = round(ok["late"].mean() * 100, 1)
late_delay = ok.loc[ok["late"], "delay"]
late_median = late_delay.median()
p90_late = late_delay.quantile(0.9)

fig, ax = plt.subplots(figsize=(8, 3.5))
ax.hist(ok["delay"], bins=16, range=(-40, 40), color="lightgray")
ax.axvline(0, color="tab:red")
ax.set_title(f"Опаздывает {late_pct} % доставок, обычно на {late_median:.0f} мин")
ax.set_xlabel("опоздание, мин")
```

### explain
Каждая четвёртая доставка опаздывает, но в основном ненадолго: половина опозданий — несколько минут. Длинный хвост — это редкие, но самые неприятные для гостя случаи. Обе цифры стоит дать в отчёте: «как часто» и «насколько».

## task: factors | Шаг 3. Где опаздывают | base

Сравните признаки `courier`, `weather`, `shop_id`, `items`, `hour` по разбросу доли опозданий между группами (только группы от 50 доставок), как в уроке «EDA по плану: от вопроса к выводу». Сохраните `ranking` (Series, процентные пункты, 1 знак, по убыванию) и `top_factor` — признак с наибольшим разбросом. Покажите долю опозданий в каждой категории `top_factor` столбцами от нуля по убыванию. Подпишите категории на оси и процент у каждого столбца. По желанию добавьте число опозданий и доставок в скобках, например «25.0 % (5 / 20)».

### setup
```python
import pandas as _pd0
import math as _m0
def _ref_ok(raw=None):
    d = _pd0.read_csv('deliveries.csv', parse_dates=['created']) if raw is None else raw.copy()
    o = d[d['actual_min'].between(1, 299)].copy()
    o['late'] = o['actual_min'] > o['promised_min']
    o['delay'] = o['actual_min'] - o['promised_min']
    o['hour'] = o['created'].dt.hour
    return o
ok = _ref_ok()
```

### starter
```python
import pandas as pd
import matplotlib.pyplot as plt
```

### check
```python
import re as _re
import pandas as _pd
o = _ref_ok()
w = {}
for by in ['courier', 'weather', 'shop_id', 'items', 'hour']:
    g = o.groupby(by)['late'].agg(['mean', 'size'])
    g = g[g['size'] >= 50]
    w[by] = round((g['mean'].max() - g['mean'].min()) * 100, 1)
w = _pd.Series(w).sort_values(ascending=False)
r = need('ranking', _pd.Series)
assert r.index.is_unique and set(r.index) == set(w.index) and r.is_monotonic_decreasing, 'В ranking нужны все пять признаков ровно по одному разу, по убыванию разброса.'
assert all(close(r[k], w[k]) for k in w.index), f'ranking = {r.to_dict()}, а нужно {w.to_dict()}.'
assert need('top_factor') == w.index[0], f'top_factor = {need("top_factor")!r}.'
# include-check: ch04_bars.py
ax = ax_of()
by_category = o.groupby(w.index[0])['late'].agg(['mean', 'sum', 'size'])
by_category.index = by_category.index.astype(str)
want = by_category['mean'] * 100
visible = _check_category_bars(ax, want.to_dict(), value_atol=0.05)
heights = [value for _, value in visible]
assert heights == sorted(heights, reverse=True), 'Расположите столбцы по убыванию доли опозданий слева направо.'
labels = []
for text in ax.texts:
    match = _re.fullmatch(r'(\d+)(?:[.,](\d+))?\s*%?(?:\s*\(\s*(\d+)\s*/\s*(\d+)\s*\))?', text.get_text().strip())
    if not text.get_visible() or not match:
        continue
    integer, fraction, late, n = match.groups()
    value = float(f'{integer}.{fraction or "0"}')
    tolerance = 0.5 * 10 ** -len(fraction or '') + 1e-7
    x = text.get_transform().transform(text.get_position())[0]
    labels.append((x, value, tolerance, late, n))
boxes = sorted((bar.get_window_extent() for bar in ax.patches), key=lambda box: box.xmin + box.xmax)
for (category, height), box in zip(visible, boxes):
    matching = [(value, tolerance, late, n)
                for x, value, tolerance, late, n in labels if box.xmin <= x <= box.xmax]
    assert any(close(value, height, tolerance) for value, tolerance, _, _ in matching), f'Подпишите процент у столбца «{category}».'
    for value, tolerance, late, n in matching:
        if late is not None:
            assert close(value, height, tolerance), f'Сверьте процент в подписи «{category}».'
            assert int(late) == by_category.loc[category, 'sum'] and int(n) == by_category.loc[category, 'size'], f'Сверьте число опозданий и общее число доставок для категории «{category}».'
```

### hint
Урок «EDA по плану: от вопроса к выводу», задача «Какой признак важнее» — тот же цикл.

### hint
Для графика: `t = (ok.groupby(top_factor)["late"].mean() * 100).sort_values(ascending=False)`.

### solution
```python
import pandas as pd
import matplotlib.pyplot as plt
spread = {}
for by in ["courier", "weather", "shop_id", "items", "hour"]:
    g = ok.groupby(by)["late"].agg(["mean", "size"])
    g = g[g["size"] >= 50]
    spread[by] = round((g["mean"].max() - g["mean"].min()) * 100, 1)
ranking = pd.Series(spread).sort_values(ascending=False)
top_factor = ranking.index[0]

t = (ok.groupby(top_factor)["late"].mean() * 100).sort_values(ascending=False)
fig, ax = plt.subplots(figsize=(5, 3))
bars = ax.bar(t.index, t.values, color=["tab:red"] + ["lightgray"] * (len(t) - 1))
ax.bar_label(bars, fmt="%.1f")
ax.set_ylabel("опозданий, %")
ax.set_title(f"Главный фактор — {top_factor}")
ranking
```

### explain
Тип курьера лидирует с огромным отрывом — разброс около 69 п.п., дальше позиции, час, погода и кофейня (13–22 п.п.). Подписи значений на столбцах превращают график в готовый слайд: «пешие опаздывают в 5–6 раз чаще вело и в 14 раз чаще машин».

## task: walkers | Шаг 4. Кому пересмотреть обещание | plus

Начните с результата шага 3. У какого типа курьеров самая высокая доля опозданий? При равной доле выберите первое название по алфавиту. В этом шаге вы исследуете эту группу. Если расчёт выполняете отдельно, получите доли снова из `ok`. Имена выходных переменных `walk_p80`, `walk45_km` и `walk45_min` оставлены для совместимости с блокнотом.

1. Постройте `pv` — долю опозданий (%) по `promised_min` (строки) и `courier` (столбцы). Округлять не обязательно: проверка примет и точные значения, и округлённые до 1 знака.
2. Сравните типы курьеров внутри каждой строки `pv`. Сохраняется ли разрыв при одном обещании? Для выбранной группы с обещанием 30 минут посчитайте `walk_p80` — 80-й процентиль фактического времени.
3. Сохраните `fair_promise` — это время, округлённое **вверх** до кратного 5 минут (например, 37 → 40). Покажите, сколько доставок из скольких уложились бы в новый срок. Посчитайте обе доли на одной подгруппе с прежним обещанием 30 минут.
4. Для той же группы с обещанием 45 минут сохраните `walk45_km` и `walk45_min` — медианы расстояния и фактического времени. Как состав маршрутов помогает прочитать таблицу?

### setup
```python
import pandas as _pd0
import math as _m0
def _ref_ok(raw=None):
    d = _pd0.read_csv('deliveries.csv', parse_dates=['created']) if raw is None else raw.copy()
    o = d[d['actual_min'].between(1, 299)].copy()
    o['late'] = o['actual_min'] > o['promised_min']
    o['delay'] = o['actual_min'] - o['promised_min']
    o['hour'] = o['created'].dt.hour
    return o
ok = _ref_ok()
```

### starter
```python
import pandas as pd
import math
```

### check
```python
import pandas as _pd
o = _ref_ok()
pv = o.pivot_table(index='promised_min', columns='courier', values='late', aggfunc='mean') * 100
p = need('pv', _pd.DataFrame)
assert p.shape == pv.shape, f'Форма pv {p.shape}, а нужно {pv.shape}: строки — promised_min (30, 45, 60), столбцы — courier.'
assert p.index.is_unique and p.columns.is_unique and set(p.index) == set(pv.index) and set(p.columns) == set(pv.columns), 'Проверьте подписи строк (обещания) и столбцов (типы курьеров).'
_a = p.loc[pv.index, pv.columns].fillna(-1).values.ravel()
_b = pv.fillna(-1).values.ravel()
if any(b > 0 for b in _b) and all(close(a * 100, b, 0.051) for a, b in zip(_a, _b) if b >= 0):
    raise AssertionError('В pv доли от 0 до 1, а нужны проценты: умножьте на 100.')
assert all(close(a, b, 0.051) for a, b in zip(_a, _b)), 'Значения pv не совпадают. Нужна доля опозданий (aggfunc="mean" по late) × 100; строки — promised_min, столбцы — courier.'
group = o.groupby('courier', sort=True)['late'].mean().idxmax()
w = o[(o['courier'] == group) & (o['promised_min'] == 30)]['actual_min'].quantile(0.8)
assert close(need('walk_p80'), w), f'walk_p80 = {need("walk_p80")}, а нужно {w}.'
assert need('fair_promise') == int(_m0.ceil(w / 5) * 5), f'fair_promise = {need("fair_promise")}, а нужно {int(_m0.ceil(w / 5) * 5)}.'
w45 = o[(o['courier'] == group) & (o['promised_min'] == 45)]
assert close(need('walk45_km'), w45['distance_km'].median()), f'walk45_km = {need("walk45_km")}: медиана distance_km для {group} с обещанием 45 минут.'
assert close(need('walk45_min'), w45['actual_min'].median()), f'walk45_min = {need("walk45_min")}: медиана actual_min для {group} с обещанием 45 минут.'
```

### hint
Урок «Срезы: сравниваем группы» — срез по двум признакам сводной таблицей. Для `walk_p80` сначала выберите тип курьера с максимальной долей опозданий и отберите его заказы с обещанием 30 минут, потом возьмите квантиль 0.8 их `actual_min`.

### hint
`ok.pivot_table(index="promised_min", columns="courier", values="late", aggfunc="mean") * 100`. Округление вверх до 5: `math.ceil(x / 5) * 5`.

### hint
```python static
pv = ok.pivot_table(index="promised_min", columns="courier", values="late", aggfunc="mean") * 100
group = ok.groupby("courier", sort=True)["late"].mean().idxmax()
walk30 = ok[(ok["courier"] == group) & (ok["promised_min"] == ...)]
walk_p80 = walk30["actual_min"].quantile(...)
fair_promise = math.ceil(walk_p80 / 5) * 5
walk45 = ok[(ok["courier"] == group) & (ok["promised_min"] == 45)]
walk45_km = walk45["distance_km"].median()
```

### solution
```python
import pandas as pd
import math
pv = ok.pivot_table(index="promised_min", columns="courier", values="late", aggfunc="mean") * 100
group = ok.groupby("courier", sort=True)["late"].mean().idxmax()
walk30 = ok[(ok["courier"] == group) & (ok["promised_min"] == 30)]
walk_p80 = walk30["actual_min"].quantile(0.8)
fair_promise = math.ceil(walk_p80 / 5) * 5
walk30_total = len(walk30)
on_time_old = walk30["actual_min"].le(30).sum()
on_time_new = walk30["actual_min"].le(fair_promise).sum()
walk45 = ok[(ok["courier"] == group) & (ok["promised_min"] == 45)]
walk45_km = walk45["distance_km"].median()
walk45_min = walk45["actual_min"].median()
print(walk_p80, fair_promise, walk45_km, walk45_min)
print(f"Срок 30 минут: {on_time_old} из {walk30_total}; срок {fair_promise} минут: {on_time_new} из {walk30_total}.")
pv.round(1)
```

### explain
При обещаниях 30 и 45 минут доля опозданий у пеших выше, чем у вело и авто. Для сравнения при 60 минутах пеших доставок в выборке нет. При обещании 30 минут опаздывают 69.7 % пеших доставок (317), а у вело — 24.4 %. В этих прошлых доставках 258 из 317 пеших уложились бы в обещание 40 минут. Изменение обещания улучшает соблюдение срока при тех же фактических минутах; скорость курьера оно не меняет. На будущее нужно проверить сопоставимость маршрутов и влияние нового обещания на выбор клиента.

Обратите внимание на строку 45 минут: у пеших там опозданий ещё больше — 89.5 % (86 доставок). Это не ошибка в таблице. Обещание зависит от расстояния: при 45 минутах медианное расстояние у пеших — 3 км (`walk45_km`; при 30 минутах — 1.2 км), и везут они такие заказы около 60 минут (`walk45_min` = 59.5). Из 86 пеших доставок с обещанием 45 минут вовремя приехали 9. Часть этих 45 минут могла уйти на сборку и ожидание выдачи.

У руководителя два разных решения. Пилот обещания 40 минут можно сравнить с действующими 30 минутами на сходных маршрутах. Посчитайте своевременность среди доставленных и конверсию среди всех гостей, увидевших срок, включая отказавшихся. Отдельно можно проверить передачу дальних заказов другому транспорту. За порогом 1.5 км опоздали 97 из 106 пеших доставок, на более коротких маршрутах — 201 из 297. Для такого пилота нужны свободная ёмкость транспорта и данные о загрузке смен. Сравните фактические минуты и стоимость доставки с обычным назначением, проверьте также, сохранилось ли качество на маршрутах, откуда перевели курьеров.

Если руководитель предлагает перебросить курьеров, сначала сравните обещанные сроки, фактические минуты и загрузку на похожих маршрутах и сменах в разные недели. Более высокая доля опозданий сама по себе не показывает нехватку курьеров. Если очередь растёт в сопоставимых сменах, проверьте перераспределение на части смен, сохранив контрольные. До пилота договоритесь, какое снижение общей доли опозданий по обеим группам оправдает изменение и при каком росте отмен, затрат или опозданий в отдающей группе вернёте прежнее расписание.

## task: kzn2 | Шаг 5. Кофейня KZN-2 | plus

KZN-2 опаздывает чаще остальных. Может, дело в составе курьеров или расстояниях? Сравните медиану фактического времени в KZN-2 и в остальных кофейнях **внутри каждого типа курьера**. Сохраните `kzn2_gap` — словарь «тип курьера → медиана KZN-2 минус медиана остальных, мин», и `same_distance` — словарь «тип курьера → медиана расстояния KZN-2 минус медиана остальных, км (1 знак)».

### setup
```python
import pandas as _pd0
import math as _m0
def _ref_ok(raw=None):
    d = _pd0.read_csv('deliveries.csv', parse_dates=['created']) if raw is None else raw.copy()
    o = d[d['actual_min'].between(1, 299)].copy()
    o['late'] = o['actual_min'] > o['promised_min']
    o['delay'] = o['actual_min'] - o['promised_min']
    o['hour'] = o['created'].dt.hour
    return o
ok = _ref_ok()
```

### starter
```python
import pandas as pd
ok["kzn2"] = ok["shop_id"] == "KZN-2"
```

### check
```python
import pandas as _pd
o = _ref_ok()
o['kzn2'] = o['shop_id'] == 'KZN-2'
m = o.pivot_table(index='courier', columns='kzn2', values='actual_min', aggfunc='median')
k = o.pivot_table(index='courier', columns='kzn2', values='distance_km', aggfunc='median')
want = (m[True] - m[False]).to_dict()
wd = (k[True] - k[False]).round(1).to_dict()
got = dict(need('kzn2_gap'))
assert set(got) == set(want) and all(close(got[c], want[c]) for c in want), f'kzn2_gap = {got}, а нужно {want}.'
gd = dict(need('same_distance'))
assert set(gd) == set(wd) and all(close(gd[c], wd[c]) for c in wd), f'same_distance = {gd}, а нужно {wd}.'
```

### hint
Срез по двум признакам — урок «Срезы: сравниваем группы». Нужны две сводные таблицы с одинаковыми строками (тип курьера) и столбцами (`kzn2`): медиана времени и медиана расстояния. Ответ — разница столбцов `True` и `False`.

### hint
Время: `ok.pivot_table(index="courier", columns="kzn2", values="actual_min", aggfunc="median")`. Для `same_distance` — то же с `values="distance_km"`. Столбцы называются `True` и `False`.

### hint
```python static
m = ok.pivot_table(index="courier", columns="kzn2", values="actual_min", aggfunc="median")
k = ok.pivot_table(index="courier", columns="kzn2", values=..., aggfunc="median")
kzn2_gap = (m[True] - m[False]).to_dict()
same_distance = (k[True] - k[...]).round(1).to_dict()
```
Для вывода, в ответ не входит: состав курьеров — `pd.crosstab(ok["kzn2"], ok["courier"], normalize="index")`.

### solution
```python
import pandas as pd
ok["kzn2"] = ok["shop_id"] == "KZN-2"
m = ok.pivot_table(index="courier", columns="kzn2", values="actual_min", aggfunc="median")
k = ok.pivot_table(index="courier", columns="kzn2", values="distance_km", aggfunc="median")
kzn2_gap = (m[True] - m[False]).to_dict()
same_distance = (k[True] - k[False]).round(1).to_dict()
kzn2_gap
```

### explain
У всех типов курьеров KZN-2 медленнее: авто на 6 минут, вело на 4, пешие на 4.5. Расстояния при этом те же (разница 0.1 км или нуль), и состав курьеров тоже: и в KZN-2, и в остальных кофейнях 31 % авто, 47 % вело и 22 % пеших (`crosstab` из подсказки). Уже проверенные различия состава и медиан расстояния этого разрыва не объяснили; оставшиеся причины ещё неизвестны. Гипотеза — время сборки. Запросите отдельные метки готовности, выдачи и доставки, сравните смены и маршруты; одного среза недостаточно, чтобы установить причину.

## task: weekly | Шаг 6. Снег и недели | plus

Посчитайте долю опозданий и долю доставок в снег по полным неделям. Неделя входит в расчёт, если в каждый из семи дней с понедельника по воскресенье есть доставки с временем 1–299 минут. Для каждой такой недели считайте долю по всем её доставкам. Используйте `resample("W")` по `created`.

Сохраните таблицу `weeks` с датами воскресений в индексе и процентами в столбцах `late_pct` и `snow_pct`. Можно оставить точные значения или округлить до 1 знака. В `r_weeks` сохраните корреляцию долей, рассчитанную до округления таблицы, с 2 знаками. Покажите обе доли на одном графике с датами по оси X и легендой «Опоздания» и «Снег». Подойдут и подписи `late_pct` и `snow_pct`.

Если полных недель нет, оставьте `weeks` пустой с теми же столбцами и индексом дат, запишите `float("nan")` в `r_weeks` и поясните в отчёте, что сравнение за этот период недоступно. Если полная неделя одна, отметьте её точками. Для вычисления корреляции нужно не менее двух недель и изменение обеих долей.

### setup
```python
import pandas as _pd0
import math as _m0
def _ref_ok(raw=None):
    d = _pd0.read_csv('deliveries.csv', parse_dates=['created']) if raw is None else raw.copy()
    o = d[d['actual_min'].between(1, 299)].copy()
    o['late'] = o['actual_min'] > o['promised_min']
    o['delay'] = o['actual_min'] - o['promised_min']
    o['hour'] = o['created'].dt.hour
    return o
ok = _ref_ok()
```

### starter
```python
import pandas as pd
import matplotlib.pyplot as plt
ok["snow"] = ok["weather"] == "снег"
```

### check
```python
import pandas as _pd
o = _ref_ok()
o['snow'] = o['weather'] == 'снег'
s = o.set_index(_pd.DatetimeIndex(o['created']))
weekly = s.resample('W')
days = weekly['late'].apply(lambda x: x.index.normalize().nunique())
w = weekly[['late', 'snow']].mean().loc[days == 7] * 100
w.columns = ['late_pct', 'snow_pct']
t = need('weeks', _pd.DataFrame)
assert list(t.columns) == list(w.columns), 'Нужны столбцы late_pct и snow_pct.'
assert t.index.equals(w.index), 'В индексе weeks нужны воскресенья по возрастанию. Оставьте недели с доставками во все семь дней.'
if (w['late_pct'] > 0).any() and all(close(a * 100, b, 0.051) for a, b in zip(t['late_pct'], w['late_pct'])):
    raise AssertionError('В weeks доли от 0 до 1, а нужны проценты: умножьте на 100.')
assert all(close(a, b, 0.051) for a, b in zip(t['late_pct'], w['late_pct'])), 'late_pct — доля опозданий среди всех доставок недели, в процентах.'
assert all(close(a, b, 0.051) for a, b in zip(t['snow_pct'], w['snow_pct'])), 'snow_pct — доля доставок в снег среди всех доставок недели, в процентах.'
expected_r = w['late_pct'].corr(w['snow_pct']) if w.nunique().gt(1).all() else float('nan')
got_r = need('r_weeks')
assert _pd.isna(got_r) if _pd.isna(expected_r) else close(got_r, round(expected_r, 2)), 'r_weeks — корреляция двух недельных долей до округления, 2 знака. Если корреляция не определена, сохраните NaN.'

# include-check: ch04_time_lines.py
if not w.empty:
    aliases = {
        'late_pct': ('Опоздания', 'опоздания', 'Доля опозданий', 'доля опозданий'),
        'snow_pct': ('Снег', 'снег', 'Доля снега', 'доля снега', 'Доля доставок в снег', 'доля доставок в снег'),
    }
    lines = _check_named_time_lines(ax_of(), t, aliases=aliases)
    if len(w) == 1:
        assert all(line.get_marker() not in (None, '', 'None', ' ') for line in lines.values()), 'Обозначьте точки обеих долей маркерами.'
```

### hint
В задаче «Опоздания по полным неделям» сначала считали число разных календарных дат в каждой неделе. Отберите недели с семью датами. Среднее от `True/False` по всем доставкам недели даёт долю.

### hint
`s = ok.set_index("created")`. Число дней можно посчитать через `s.resample("D")["late"].mean().resample("W").count()`. Для долей используйте `s.resample("W")[["late", "snow"]].mean()` и отберите строки с семью днями.

### hint
```python static
s = ok.set_index("created")
share = s.resample("W")[["late", "snow"]].mean()
days = s.resample("D")["late"].mean().resample("W").count()
weeks = share.loc[days == ...] * 100
weeks.columns = ["late_pct", "snow_pct"]
r_weeks = float("nan")
if weeks.nunique().gt(1).all():
    r_weeks = round(weeks["late_pct"].corr(weeks[...]), 2)
if not weeks.empty:
    fig, ax = plt.subplots(figsize=(9, 3.5))
    weeks.plot(ax=ax, marker="o")
```

### solution
```python
import pandas as pd
import matplotlib.pyplot as plt
ok["snow"] = ok["weather"] == "снег"
s = ok.set_index("created")
share = s.resample("W")[["late", "snow"]].mean()
days = s.resample("D")["late"].mean().resample("W").count()
weeks = share.loc[days == 7] * 100
weeks.columns = ["late_pct", "snow_pct"]
r_weeks = float("nan")
if weeks.nunique().gt(1).all():
    r_weeks = round(weeks["late_pct"].corr(weeks["snow_pct"]), 2)

if not weeks.empty:
    fig, ax = plt.subplots(figsize=(9, 3.5))
    weeks.rename(columns={"late_pct": "Опоздания", "snow_pct": "Снег"}).plot(ax=ax, marker="o")
    ax.set_ylabel("%")
    ax.set_title("Опоздания и снег по полным неделям")
else:
    print("В выбранном периоде нет недель с доставками во все семь дней.")
```

### explain
В осенней выгрузке 12 полных недель. Снег был только в ноябре, а доля курьеров и загрузка могли меняться одновременно с погодой. Сопоставьте динамику со срезами из урока «EDA по плану: от вопроса к выводу». Там внутри каждого типа курьера в снег опаздывают чаще. Оба расчёта сделаны на тех же доставках.

## task: ratings | Шаг 7. Что чувствует гость | base

Сравните доставки вовремя и доставки с опозданием **больше 10 минут**. В каждой группе считайте показатели среди тех, кто оставил оценку. Сохраните средние оценки `rating_on_time` и `rating_late10` (2 знака). В `low_share_late10` сохраните долю оценок 3 и ниже среди всех оставленных оценок сильно опоздавших доставок, % (1 знак).

### setup
```python
import pandas as _pd0
import math as _m0
def _ref_ok(raw=None):
    d = _pd0.read_csv('deliveries.csv', parse_dates=['created']) if raw is None else raw.copy()
    o = d[d['actual_min'].between(1, 299)].copy()
    o['late'] = o['actual_min'] > o['promised_min']
    o['delay'] = o['actual_min'] - o['promised_min']
    o['hour'] = o['created'].dt.hour
    return o
ok = _ref_ok()
```

### starter
```python
import pandas as pd
```

### check
```python
import pandas as _pd
o = _ref_ok()
a = o.loc[~o['late'], 'rating'].mean()
b = o.loc[o['delay'] > 10, 'rating']
assert close(need('rating_on_time'), round(a, 2)), f'rating_on_time = {need("rating_on_time")}.'
assert close(need('rating_late10'), round(b.mean(), 2)), f'rating_late10 = {need("rating_late10")}.'
assert close(need('low_share_late10'), round((b.dropna() <= 3).mean() * 100, 1)), f'low_share_late10 = {need("low_share_late10")} — доля среди поставленных оценок (без пропусков).'
```

### hint
Маски: вовремя — `~ok["late"]`, сильно опоздали — `ok["delay"] > 10`.

### hint
Доля низких — среди поставленных оценок: сначала `dropna()`, потом `(r <= 3).mean()`.

### solution
```python
import pandas as pd
rating_on_time = round(ok.loc[~ok["late"], "rating"].mean(), 2)
r10 = ok.loc[ok["delay"] > 10, "rating"]
rating_late10 = round(r10.mean(), 2)
low_share_late10 = round((r10.dropna() <= 3).mean() * 100, 1)
```

### explain
Вовремя средняя оценка 4.77, при опоздании больше 10 минут — 2.80. Среди ответивших на сильно задержанные доставки низкую оценку поставили 53 из 75 (70.7 %), но сильно задержанных доставок всего 130: ещё 55 без ответа. Доля низких среди всех 130 при крайних сценариях лежит от 53/130 до 108/130 (40.8–83.1 %). Подпись графика должна называть знаменатель «среди оставивших оценку». Молчание остальных не означает высокую оценку.

## task: own | Шаг 8. Две закономерности сами | plus

Найдите две группы доставок, где доля опозданий отличается от остальных, по правилам из раздела «Шаг 8 — ваш» выше. Таблица `ok` готова (`late`, `delay`, `hour`). Запишите находки в `findings` — список из двух словарей:

- `"группа"` — выбранное вами условие для `ok.query(...)`;
- `"n"` — сколько доставок в группе;
- `"late_pct"` — доля опозданий в группе, % (1 знак);
- `"остальные_pct"` — доля опозданий вне группы, % (1 знак);
- `"вывод"` — текст из четырёх частей: наблюдение, цифра, размер групп, ограничение. Запишите, что изменилось при сравнении внутри сопоставимых групп.

### setup
```python
import pandas as _pd0
import math as _m0
def _ref_ok(raw=None):
    d = _pd0.read_csv('deliveries.csv', parse_dates=['created']) if raw is None else raw.copy()
    o = d[d['actual_min'].between(1, 299)].copy()
    o['late'] = o['actual_min'] > o['promised_min']
    o['delay'] = o['actual_min'] - o['promised_min']
    o['hour'] = o['created'].dt.hour
    return o
ok = _ref_ok()
```

### starter
```python
import pandas as pd
# ok — доставки 1–299 минут: есть late, delay, hour
# Исследуйте признаки distance_km, items, amount, hour, created — найдите перепады.
# amount и items — один признак «размер заказа»: для двух находок возьмите разные.

findings = [
    {"группа": "...", "n": 0, "late_pct": 0.0, "остальные_pct": 0.0, "вывод": "..."},
    {"группа": "...", "n": 0, "late_pct": 0.0, "остальные_pct": 0.0, "вывод": "..."},
]
```

### check
```python
import re as _re
o = _ref_ok()
F = need('findings', list)
assert len(F) == 2, f'Находок {len(F)}, а нужно ровно две.'
allowed = {'distance_km', 'items', 'amount', 'hour', 'created'}
same = {'amount': 'items'}   # сумма и число позиций — один признак «размер заказа» (корреляция 0.95)
banned = {'actual_min', 'delay', 'late', 'rating'}
used, _raw = [], []
for i, f in enumerate(F, 1):
    for k in ('группа', 'n', 'late_pct', 'остальные_pct', 'вывод'):
        assert k in f, f'В находке {i} нет ключа «{k}».'
    q = str(f['группа'])
    words = set(_re.findall(r'[A-Za-z_]+', q))
    assert not (words & banned), f'Находка {i}: в условии {sorted(words & banned)} — эти признаки известны после доставки. Выберите признак для сравнения из distance_km, items, amount, hour, created.'
    feats = words & allowed
    assert feats, f'Находка {i}: в условии нет нового признака — нужен хотя бы один из distance_km, items, amount, hour, created.'
    try:
        a = o.query(q)
    except Exception as e:
        raise AssertionError(f'Находка {i}: ok.query({q!r}) падает с ошибкой {type(e).__name__}. Проверьте условие в своём коде.')
    rest = o.drop(a.index)
    assert len(a) >= 50 and len(rest) >= 50, f'Находка {i}: в группе {len(a)} доставок, вне её {len(rest)} — нужно не меньше 50 и там, и там.'
    assert int(f['n']) == len(a), f'Находка {i}: n = {f["n"]}, а по условию {len(a)} доставок.'
    lp, rp = a['late'].mean() * 100, rest['late'].mean() * 100
    assert close(f['late_pct'], round(lp, 1), 0.051), f'Находка {i}: late_pct = {f["late_pct"]}, а по условию {lp:.1f}.'
    assert close(f['остальные_pct'], round(rp, 1), 0.051), f'Находка {i}: остальные_pct = {f["остальные_pct"]}, а вне группы {rp:.1f}.'
    assert abs(lp - rp) >= 5, f'Находка {i}: разница {abs(lp - rp):.1f} п.п. — меньше 5, это ещё не закономерность.'
    text = f['вывод']
    assert isinstance(text, str) and text.strip(), f'Находка {i}: заполните текст в поле «вывод».'
    _raw.append(feats)
    used.append({same.get(x, x) for x in feats})
assert not (_raw[0] & _raw[1]), f'Обе находки используют {sorted(_raw[0] & _raw[1])}: возьмите для второй другой признак.'
assert not (used[0] & used[1]), 'Обе находки — про размер заказа: amount и items почти один признак (корреляция 0.95, большие заказы дороже). Для второй находки возьмите другой признак: distance_km, hour или created.'
```

### hint
Посмотрите на распределение выбранного числового признака и задайте границы корзин. Сравните доли и число доставок через `ok.groupby(pd.cut(ok[feature], edges), observed=True)["late"].agg(["mean", "size"])`, где `feature` — имя выбранного столбца, а `edges` — ваши границы. День недели можно получить через `ok["created"].dt.dayofweek` (0 — понедельник, 6 — воскресенье).

### hint
Нашли перепад — опишите группу условием и посчитайте: `a = ok.query(q)`, `rest = ok.drop(a.index)`, затем `len(a)`, `a["late"].mean() * 100`, `rest["late"].mean() * 100`. Удобно завернуть это в функцию.

### hint
Перед выводом группируйте по типу курьера и признаку попадания в свой срез: `ok.assign(g=ok.index.isin(a.index)).groupby(["courier", "g"])["late"].agg(["sum", "size", "mean"])`. В каждой строке теперь есть число опозданий, число доставок и доля. Если внутри типа курьера меняется знак или размер разницы, укажите, какие сравнения поддерживают данные.

### solution
```python
findings = []
for q, about, limit in [
    ("created.dt.dayofweek == 5", "в субботу доставки",
     "Ограничение: суббот за осень 13, а день выбран после просмотра всех семи — разница может быть случайной, проверить на зиме."),
    ("items >= 5", "большие заказы (5–6 позиций)",
     "Ограничение: только осень; причину (сборка или дорога) данные не различают; amount >= 1000 даёт почти ту же группу."),
]:
    selected = ok.query(q)
    outside = ok.drop(selected.index)
    lp = round(selected["late"].mean() * 100, 1)
    rp = round(outside["late"].mean() * 100, 1)
    findings.append({
        "группа": q, "n": len(selected), "late_pct": lp, "остальные_pct": rp,
        "вывод": (f"{about.capitalize()} опаздывают в {lp} % случаев "
                  f"({selected['late'].sum()} из {len(selected)}) против {rp} % у остальных "
                  f"({outside['late'].sum()} из {len(outside)}). {limit}"),
    })
    by_courier = (ok.assign(in_group=ok.index.isin(selected.index))
                  .groupby(["courier", "in_group"])["late"].agg(["sum", "size", "mean"]))
    print(q, "→", findings[-1]["вывод"])
    print(by_courier)
```

### explain
Эталон нашёл две закономерности: одну там, куда план не смотрел совсем (день недели), другую — в признаке, который шаг 3 видел только одной цифрой разброса (число позиций).

1. **Суббота.** В субботу опаздывают реже: 18.6 % против 25.0 % (301 и 1 540 доставок). Разница держится внутри каждого типа курьера: у вело 9.8 % против 13.5 %, у пеших 64.6 % против 75.7 %. Ограничение важное: дней недели семь, и, перебрав все, «особенный» день легко найти случайно. Не случайна ли разница, научимся проверять в главе «Статистика и проверка гипотез».
2. **Большие заказы.** Заказы из 5–6 позиций опаздывают в 38.2 % случаев против 22.0 % (225 и 1 616 доставок), тоже внутри каждого типа курьера: у вело 26.3 % против 11.3 %. В шаге 3 число позиций было лишь цифрой разброса, здесь — конкретная группа с проверкой смешения. Группа `amount >= 1000` (37.8 % против 21.4 %) — та же находка: в неё попадают 212 из 225 больших заказов. Поэтому второй находкой она не засчитывается.

На маршрутах короче 1.5 км опоздали 184 из 351 доставки (52.4 %), на остальных — 257 из 1 490 (17.2 %). В короткой группе 268 из 351 доставок пешие. Внутри типа курьера картина меняется: у вело 6 из 54 против 107 из 818, у пеших 175 из 268 против 123 из 135, а у авто 3 из 29 против 27 из 537. Для вело и пеших знак разницы меняется, у авто коротких доставок всего 29. Общая доля описывает смешанные группы, поэтому для решения о маршрутах сравните больше сходных поездок внутри каждого типа транспорта.

## task: report | Шаг 9. Отчёт одной функцией | star

Дополнительный шаг по желанию.

Напишите `delivery_report(raw)`: принимает **сырую** выгрузку (DataFrame с `created`-датой), сама чистит её (время 1–299) и возвращает словарь:

- `"late_pct"` — доля опозданий, % (1 знак);
- `"worst_courier"` — тип курьера с наибольшей долей опозданий на переданных данных (при равенстве — первое название по алфавиту, как в шаге 4);
- `"worst_shop"` — кофейня с наибольшей долей опозданий (при равенстве — первый код по алфавиту);
- `"peak_hours"` — отсортированный список часов, где доля опозданий больше 25 % (только часы, где не меньше 50 доставок);
- `"fair_promise"` — порог для группы `worst_courier` среди её доставок с обещанием 30 минут. Возьмите 80-й процентиль фактического времени и округлите вверх до кратного 5.

Функция должна работать на любом периоде — например, только на ноябре. Если у выбранного типа курьера в переданном периоде не было доставок с обещанием 30 минут, верните для `fair_promise` значение `None` и поясните, что подгруппа отсутствует. Это отсутствие данных для расчёта, а не нулевое время доставки. При полностью пустом пригодном периоде верните `late_pct=None`, `worst_courier=None`, `worst_shop=None`, `peak_hours=[]`, `fair_promise=None`.

### setup
```python
import pandas as _pd0
import math as _m0
def _ref_ok(raw=None):
    d = _pd0.read_csv('deliveries.csv', parse_dates=['created']) if raw is None else raw.copy()
    o = d[d['actual_min'].between(1, 299)].copy()
    o['late'] = o['actual_min'] > o['promised_min']
    o['delay'] = o['actual_min'] - o['promised_min']
    o['hour'] = o['created'].dt.hour
    return o
```

### starter
```python
import pandas as pd
import math

def delivery_report(raw):
    ...

raw = pd.read_csv("deliveries.csv", parse_dates=["created"])
delivery_report(raw)
```

### check
```python
import pandas as _pd
raw = _pd.read_csv('deliveries.csv', parse_dates=['created'])
f = need('delivery_report')
# У небольших выборок меняется лидер, есть ничья и группа без обещания 30 минут.
def _sample(couriers, promises, times):
    return _pd.DataFrame({
        'delivery_id': [f'T-{i}' for i in range(len(couriers))],
        'created': _pd.date_range('2026-11-01 09:00', periods=len(couriers), freq='h'),
        'shop_id': 'TEST', 'courier': couriers, 'distance_km': 2.0, 'weather': 'ясно',
        'items': 1, 'amount': 250, 'promised_min': promises, 'actual_min': times, 'rating': 4,
    })
_other = _sample(['авто','авто','вело','пеший'], [30,30,30,30], [46,53,28,23])
_tie = _sample(['вело','авто','пеший'], [30,30,30], [35,51,29])
_no30 = _sample(['авто','авто','пеший'], [45,45,30], [58,63,29])
for part, name in ((raw, 'вся осень'), (raw[raw['created'].dt.month == 11], 'ноябрь'),
                   (raw[raw['created'].dt.date == _pd.Timestamp('2026-10-07').date()], '7 октября'),
                   (_other, 'другой состав доставок'), (_tie, 'равные доли'),
                   (_no30, 'у лидера нет обещания 30 минут'), (raw.iloc[:0], 'пустой период')):
    o = _ref_ok(part)
    h = o.groupby('hour')['late'].agg(['mean', 'size'])
    leader = o.groupby('courier', sort=True)['late'].mean().idxmax() if len(o) else None
    w = o.loc[o['courier'].eq(leader) & o['promised_min'].eq(30), 'actual_min'].quantile(0.8)
    want = {'late_pct': round(o['late'].mean() * 100, 1) if len(o) else None,
            'worst_courier': leader,
            'worst_shop': o.groupby('shop_id', sort=True)['late'].mean().idxmax() if len(o) else None,
            'peak_hours': [int(x) for x in h[(h['size'] >= 50) & (h['mean'] > 0.25)].index],
            'fair_promise': int(_m0.ceil(w / 5) * 5) if _pd.notna(w) else None}
    got = f(part.copy())
    assert isinstance(got, dict) and set(got) == set(want), 'delivery_report должна возвращать словарь с пятью показателями.'
    for key, value in want.items():
        actual = got[key]
        assert (actual is None if value is None else list(actual) == value if key == 'peak_hours' else close(actual, value, 0.051) if key == 'late_pct' else actual == value), f'{name}, {key}: у вас {actual!r}, нужно {value!r}.'

```

### hint
Внутри — шаги 1–4 этого проекта, только вместо готовой `ok` — очистка параметра `raw`.

### hint
Часы пик: `h = ok.groupby("hour")["late"].agg(["mean", "size"])`, затем маска `(h["size"] >= 50) & (h["mean"] > 0.25)`.

### solution
```python
import pandas as pd
import math

def delivery_report(raw):
    ok = raw[raw["actual_min"].between(1, 299)].copy()
    ok["late"] = ok["actual_min"] > ok["promised_min"]
    ok["hour"] = ok["created"].dt.hour
    h = ok.groupby("hour")["late"].agg(["mean", "size"])
    leader = ok.groupby("courier", sort=True)["late"].mean().idxmax() if len(ok) else None
    selected30 = ok[(ok["courier"] == leader) & (ok["promised_min"] == 30)]
    return {
        "late_pct": round(ok["late"].mean() * 100, 1) if len(ok) else None,
        "worst_courier": leader,
        "worst_shop": ok.groupby("shop_id")["late"].mean().idxmax() if len(ok) else None,
        "peak_hours": sorted(h[(h["size"] >= 50) & (h["mean"] > 0.25)].index),
        "fair_promise": math.ceil(selected30["actual_min"].quantile(0.8) / 5) * 5 if len(selected30) else None,
    }

raw = pd.read_csv("deliveries.csv", parse_dates=["created"])
delivery_report(raw)
```

### explain
Из 1 841 доставки с пригодным временем опоздала 441 (24.0 %). В этой выгрузке самая высокая доля опозданий у пеших курьеров. Из их доставок с обещанием 30 минут вовремя приехало меньше трети. При обещании 45 минут медианное расстояние составило 3 км, а доля опозданий — 89,5 %.

Предложение руководителю — проверить обещание 40 минут для пеших заказов с исходным сроком 30 минут. На прежних маршрутах в этот срок уложились бы 258 из 317. В пилоте заранее задайте цель своевременности, например 80 %, и допустимые потери конверсии и маржи относительно группы с прежним обещанием. Считайте маржу на гостя, увидевшего срок, с учётом стоимости доставки. Если цель не достигнута или потери превысили согласованные пределы, сохраните обычное обещание.

Для KZN-2 запросите метки готовности и выдачи, чтобы проверить гипотезу о сборке. При задержках свыше 10 минут гости оставили 75 оценок на 130 доставок, средний балл по отзывам — 2.80. Следующая глава — статистика: научимся проверять, не случайны ли такие различия.
