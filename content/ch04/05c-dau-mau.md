---
title: "Когорты в SQL и DAU/MAU: проверка и частота"
lead: "Матрицу удержания из прошлого урока проверяем вторым расчётом — SQL-запросом в DuckDB — и учимся находить, где два способа разошлись. Потом меряем, как часто гости с нами: DAU, WAU, MAU и sticky factor."
files: [preorders.csv, preorder_guests.csv]
recap:
  - "В SQL: CTE с `MIN(date)` по гостю, `date_trunc('month', …)`, `date_diff('month', …)`, `COUNT(DISTINCT guest_id)`. Сверяйте с pandas наборы ключей «когорта, месяц жизни», значения каждой ячейки и контрольные суммы."
  - "DAU, WAU, MAU — уникальные гости за день, неделю, месяц. Сумма DAU ≠ MAU. Sticky factor = средний DAU / MAU — какую долю месяца гость с нами."
---

Данные те же, что в уроке «Когорты и удержание»: `preorders.csv` — предзаказы в приложении «Зерна» за полгода (`order_id`, `guest_id`, `date`, `shop_id`, `amount`), `preorder_guests.csv` — справочник гостей с источником (`source`) и городом.

## То же в SQL: DuckDB и сверка с pandas

В работе когорты часто считают прямо в базе — SQL-запросом. DuckDB умеет выполнять SQL по таблице pandas (урок «SQL прямо по датафрейму — DuckDB» главы 2). Запрос ниже начинается с `WITH` — это CTE, именованный подзапрос; как он устроен и в каком порядке SQL выполняет части запроса, разобрано в уроке «Подзапросы, CTE и порядок выполнения SQL» главы 2. Логика та же: первая дата по гостю, месяц когорты, разница в месяцах, уникальные гости.

```python
import pandas as pd
import duckdb

raw = pd.read_csv("preorders.csv", parse_dates=["date"])
sql = duckdb.sql("""
    WITH f AS (                                  -- первый заказ каждого гостя
        SELECT guest_id, MIN(date) AS first
        FROM raw
        GROUP BY guest_id
    )
    SELECT date_trunc('month', f.first) AS cohort,
           date_diff('month', date_trunc('month', f.first),
                              date_trunc('month', r.date)) AS age,
           COUNT(DISTINCT r.guest_id) AS guests
    FROM raw AS r
    JOIN f USING (guest_id)
    GROUP BY 1, 2
    ORDER BY 1, 2
""").df()
sql.head(7)
```

Что здесь происходит:

- CTE `f` — по строке на гостя с датой первого заказа (как `groupby(...).min()` в pandas);
- `JOIN f USING (guest_id)` приклеивает эту дату к каждому заказу — это аналог `transform`;
- `date_trunc('month', …)` — первое число месяца; `date_diff('month', a, b)` — сколько границ месяцев между `a` и `b`. Обе даты обрезаны до месяца, поэтому получаются календарные месяцы, как в pandas;
- `COUNT(DISTINCT r.guest_id)` — уникальные гости, как `nunique`;
- результат — **длинная** таблица: строка на пару (когорта, месяц жизни). В широкую матрицу её разворачивает `pivot_table`.

::: note
DuckDB не понимает столбцы pandas типа `period[M]` и падает с ошибкой «Data type 'period[M]' not recognized». Поэтому в SQL мы передаём свежую таблицу `raw` только с исходными столбцами, а не `o` с колонкой `cohort`.
:::

::: sql
Первую дату можно взять и оконной функцией (урок «Оконные функции SQL: ранги, доли, соседние строки» главы 2): `MIN(date) OVER (PARTITION BY guest_id)` — тогда CTE и JOIN не нужны, дата появится прямо в каждой строке.
:::

### Сверка: два расчёта должны совпасть

Один и тот же показатель, посчитанный двумя независимыми способами, — лучшая проверка. Если цифры совпали до гостя, ошибки скорее всего нет ни там, ни там. Если не совпали — одна из реализаций считает не то, что вы думаете.

::: tip Аналогия
Вечером кассир сверяет деньги в ящике с отчётом кассы: два независимых счёта одной и той же выручки. Совпали до рубля — можно закрывать смену; разошлись — где-то ошибка, и искать её надо до того, как отчёт уйдёт дальше. Правда, у кассы «правильный» ответ один, а у когорт расхождение бывает и без ошибки в коде — если два расчёта по-разному понимают «месяц жизни».
:::

Чтобы сравнить, таблицы нужно привести к одному виду: у pandas индекс — `Period('2026-01')`, у DuckDB — дата `2026-01-01`; у pandas пустые ячейки `NaN` и дробные числа, у DuckDB ячеек просто нет.

```python
import pandas as pd
import duckdb

raw = pd.read_csv("preorders.csv", parse_dates=["date"])
o = raw.copy()
o["first"] = o.groupby("guest_id")["date"].transform("min")
o["cohort"] = o["first"].dt.to_period("M")
o["age"] = (o["date"].dt.year - o["first"].dt.year) * 12 + (o["date"].dt.month - o["first"].dt.month)
a = o.pivot_table(index="cohort", columns="age", values="guest_id", aggfunc="nunique", fill_value=0)
a.index = a.index.astype(str)                       # Period → '2026-01'

sql = duckdb.sql("""
    WITH f AS (SELECT guest_id, MIN(date) AS first FROM raw GROUP BY guest_id)
    SELECT date_trunc('month', f.first) AS cohort,
           date_diff('month', date_trunc('month', f.first), date_trunc('month', r.date)) AS age,
           COUNT(DISTINCT r.guest_id) AS guests
    FROM raw AS r JOIN f USING (guest_id)
    GROUP BY 1, 2
""").df()
b = sql.pivot(index="cohort", columns="age", values="guests").fillna(0)
b.index = b.index.strftime("%Y-%m")                 # дата → '2026-01'

diff = a.sub(b, fill_value=0)
print("одинаковые ключи:", set(a.index) == set(b.index) and set(a.columns) == set(b.columns))
print("ячеек с разницей:", int((diff != 0).sum().sum()))
print("гостей в месяце 0:", a[0].sum(), b[0].sum(), "| всего гостей:", raw["guest_id"].nunique())
```

Что здесь происходит:

- Для сверки числа гостей пустые ячейки временно заполняем нулями. Правило из предыдущего урока сохраняется для удержания: будущий месяц остаётся `NaN`;
- в SQL на пару «когорта, месяц жизни» приходится одна строка. `pivot` развернёт таблицу без повторной агрегации и сообщит об ошибке, если ключ повторится;
- индексы приводим к строке `'2026-01'`: `astype(str)` для `Period`, `strftime("%Y-%m")` для дат;
- `a.sub(b, fill_value=0)` вычитает значения с одинаковыми ключами, даже если строки или столбцы стоят в разном порядке. Ключи сверяем отдельно: лишний столбец с одними нулями дал бы нулевую разницу;
- **контрольная сумма**: в месяце 0 каждый гость считается ровно один раз, поэтому сумма столбца 0 обязана равняться числу гостей — 2 210.

Как читать: совпали все шесть когорт и все шесть месяцев жизни, разница ноль во всех ячейках, контрольные суммы сошлись.

::: figure cohort-reconcile
Схема сверки: две независимые цепочки, pandas и SQL, приводятся к одному виду. Сверяем ключи, разницу по ячейкам и контрольную сумму месяца 0.
:::

::: warn Типичные ошибки
- **`a.equals(b)` вернул `False` — «расчёты разошлись».** Часто расходятся только типы: `float` против `int`, `Period` против даты в индексе. Сначала приведите к одному виду, потом сравнивайте значения.
- **`a - b` без `fill_value`.** Если у `b` есть лишний месяц жизни, которого нет у `a`, обычное вычитание даёт в этом столбце `NaN` во **всех** ячейках. Дальше два симптома, оба неверные:
  - `(a - b).fillna(0)` — `NaN` стали нулями, и настоящие расхождения в лишнем столбце **спрятались**: разниц меньше, чем на самом деле;
  - `(a - b != 0)` — `NaN != 0` даёт `True`, и **каждая** ячейка лишнего столбца засчитывается как разница, даже та, где у `b` ноль: разниц больше, чем на самом деле.

  Исправление одно: `a.sub(b, fill_value=0)` — недостающий столбец считается нулями, и разница честная.
- **`COUNT(*)` вместо `COUNT(DISTINCT guest_id)`.** Получится число заказов, а не гостей, — удержание выйдет больше 100 %.
- **Разные определения месяца.** `date_diff('day', …) // 30` в SQL и календарные месяцы в pandas дают разные матрицы; сверка это поймает — и это не ошибка кода, а разное понимание «месяца жизни». Договоритесь об одном.
:::

{{practice: duckdb-ret, reconcile}}

## DAU, WAU, MAU и sticky factor

Сначала восстановите календарь наблюдения: `pd.date_range("2026-01-01", "2026-06-30")`. Полностью наблюдавшийся день без покупок имеет DAU=0 и входит в среднее. День, отсутствующий из-за сбоя источника, нельзя автоматически считать нулевым. Полнота недели определяется семью наблюдавшимися календарными датами, а не семью датами с покупками.

Удержание отвечает на вопрос «возвращаются ли гости». Второй частый вопрос — **как часто** они с нами. Для него считают активную аудиторию:

- **DAU** (daily active users) — сколько разных гостей сделали хотя бы один предзаказ за день;
- **WAU** (weekly) — за неделю;
- **MAU** (monthly) — за месяц.

Главное слово — **разных**. Гость, который заказывал пять дней подряд, в DAU посчитан пять раз (по разу в каждом дне), а в WAU — один. И внутри дня гость считается один раз: 26 июня было 191 предзаказ, но 180 разных гостей — у кого-то утренний и дневной кофе.

### Игрушечный пример руками

Неделя, четыре гостя:

| день | пн | вт | ср | чт | пт | сб | вс |
|---|---|---|---|---|---|---|---|
| кто заказал | A, B | A | A, C | A | A, B | — | D |
| DAU | 2 | 1 | 2 | 1 | 2 | 0 | 1 |

1. Сумма DAU за неделю — 9, а **WAU — 4** (A, B, C, D): сумма дневных счётчиков считает A пять раз.
2. Средний DAU — 9 / 7 ≈ 1.29.
3. **Sticky factor** (липкость) = средний DAU / WAU = 1.29 / 4 ≈ **32 %**: в среднем гость был с нами примерно 32 % дней недели — около двух дней из семи. Чаще считают по месяцу: средний DAU / MAU.

$$\text{sticky} = \frac{\overline{DAU}}{MAU}$$

Здесь $\overline{DAU}$ — средний DAU за дни месяца, $MAU$ — число разных гостей за этот месяц. 100 % — все гости месяца заказывают каждый день; 3 % — в среднем гость заходит раз в месяц.

::: figure dau-wau
Та же неделя: DAU считают по каждому дню, WAU — разных гостей за всю неделю. Сумма дневных счётчиков 9, разных гостей 4; липкость — средний DAU, делённый на WAU.
:::

::: predict
```python static
days = [{"A", "B"}, {"A"}, {"A", "C"}, {"A"}, {"A", "B"}, set(), {"D"}]
print(sum(len(d) for d in days), len(set().union(*days)))
```

- `9 9`
- [x] `9 4`
- `4 4`

Почему: первое число — сумма дневных счётчиков, второе — размер объединения всех множеств, то есть разных гостей за неделю. `*days` передаёт все множества списка в `union` как отдельные аргументы — как если бы их перечислили через запятую. Сумма DAU не равна WAU.
:::

На реальных данных — по календарным месяцам:

```python
import pandas as pd
o = pd.read_csv("preorders.csv", parse_dates=["date"])

days = pd.date_range("2026-01-01", "2026-06-30")                   # границы полной выгрузки
dau = o.groupby("date")["guest_id"].nunique().reindex(days, fill_value=0)
month = o["date"].dt.to_period("M")
mau = o.groupby(month)["guest_id"].nunique()                         # гостей за месяц
dau_avg = dau.groupby(dau.index.to_period("M")).mean()               # средний DAU месяца

monthly = pd.DataFrame({"dau": dau_avg.round(1), "mau": mau})
monthly["sticky"] = (monthly["dau"] / monthly["mau"] * 100).round(1)
print(monthly)
print(dau.groupby(dau.index.dayofweek).mean().round(1))              # 0 — понедельник

wau = o.groupby(o["date"].dt.to_period("W"))["guest_id"].nunique()  # гостей за неделю
print(wau.tail(4))
```

Что здесь происходит:

- `groupby("date")["guest_id"].nunique()` — DAU: уникальные гости в каждый день, Series с датой в индексе. Полный календарь включает и наблюдавшиеся дни без заказов, их DAU равен нулю;
- MAU считаем **по заказам**, а не суммой DAU: `groupby(month)["guest_id"].nunique()`;
- WAU — так же, но по неделе: `to_period("W")` превращает дату в неделю с понедельника по воскресенье (`2026-06-22/2026-06-28`);
- средний DAU месяца — `dau.groupby(dau.index.to_period("M")).mean()`. Это новый приём, он разобран ниже на трёх днях;
- `dau.index.dayofweek` — номер дня недели для каждой даты индекса: 0 — понедельник, 6 — воскресенье. Группировка по нему даёт средний DAU по дням недели.

**Группировка Series по её собственному индексу.** У `dau` дата — не столбец, а индекс, и группировать нужно не по самой дате, а по её месяцу — столбца с месяцем в `dau` нет. Но в `groupby` можно передать не имя столбца, а **готовый список меток** той же длины: какой месяц у каждого дня. Его и даёт `dau.index.to_period("M")`:

```python
import pandas as pd
dau = pd.Series([2, 1, 3], index=pd.to_datetime(["2026-01-30", "2026-01-31", "2026-02-01"]))
print(list(dau.index.to_period("M").astype(str)))   # месяц каждого дня
dau.groupby(dau.index.to_period("M")).mean()
```

Метки — `['2026-01', '2026-01', '2026-02']`: два январских дня и один февральский. Дальше всё как с обычным столбцом в `groupby`: январь — (2 + 1) / 2 = 1.5, февраль — 3.0. Так же работает `dau.groupby(dau.index.dayofweek)`: метки — номера дней недели.

Как читать: sticky factor вырос с 8.6 % в январе до 14.5 % в июне — активный гость июня заказывал в среднем в 4.4 дня из 30. У месяцев разный состав гостей. Например, в январе база только набиралась и у пришедших в конце месяца было мало дней для повторных заказов. В будни DAU около 110, в выходные — 42–44: выгрузка показывает недельный ритм заказов. О занятии гостя и цели его поездки полей нет. WAU в полных неделях июня — 455–499 гостей, а в последней строке всего 249: от недели 29 июня – 5 июля в выгрузке только два дня (об этом — в типичных ошибках ниже).

::: deep Скользящий MAU
Календарный MAU прыгает в начале месяца. Продуктовые команды часто считают **скользящий** MAU — уникальные гости за последние 28 или 30 дней на каждый день. Тогда sticky = DAU / MAU28 можно рисовать линией по дням.

```python
import pandas as pd
o = pd.read_csv("preorders.csv", parse_dates=["date"])
days = pd.date_range("2026-06-01", "2026-06-30")
mau28 = pd.Series(
    [o.loc[o["date"].between(d - pd.Timedelta(days=27), d), "guest_id"].nunique() for d in days],
    index=days,
)
dau = o.groupby("date")["guest_id"].nunique().reindex(days, fill_value=0)
print((dau / mau28 * 100).round(1).describe())
```
:::

::: warn Типичные ошибки
- **MAU = сумма DAU.** Сумма считает постоянного гостя по разу на каждый день; MAU — уникальные гости за месяц, его считают по исходным заказам.
- **Неполная неделя или месяц.** Последняя неделя июня (29–30 июня) с двумя днями даст WAU вдвое ниже соседних — это не падение (урок «Динамика во времени»).
- **Sticky в первый месяц запуска.** У зарегистрировавшихся в конце месяца мало дней для заказа. При сравнении месяцев проверьте, сколько пришло новых гостей.
- **Активность без определения.** «Открыл приложение» и «сделал заказ» — разные DAU. Пишите в отчёте, что считается активностью.
:::

{{practice: dau-max, sticky, wau-full, sticky-city}}

## Практика

## task: duckdb-ret | Когорты в DuckDB | base

Напишите SQL-запрос в DuckDB к таблице `raw` и сохраните результат в `sql` (DataFrame). В длинной таблице нужны `cohort` (первое число месяца первого заказа), `age` (номер календарного месяца жизни) и `guests` (число разных гостей). Оставьте по одной строке на каждую пару «когорта, месяц жизни» с заказами.

Разверните `sql` в `wide`: индекс — когорта, столбцы — номера месяцев жизни, в ячейках — значения `guests` для этих ключей. Подойдут `pivot` и `pivot_table`. В матрице числа гостей ячейки без пары из `sql` можно оставить пустыми или заполнить нулями.

### starter
```python
import pandas as pd
import duckdb
raw = pd.read_csv("preorders.csv", parse_dates=["date"])
sql = duckdb.sql("""
    -- 1) CTE f: первая дата заказа каждого гостя
    -- 2) заказы + f, группировка по когорте и месяцу жизни
""").df()
```

### check
```python
import pandas as _pd
r = _pd.read_csv('preorders.csv', parse_dates=['date'])
f = r.groupby('guest_id')['date'].transform('min')
r['cohort'] = f.dt.to_period('M').astype(str)
r['age'] = (r['date'].dt.year - f.dt.year) * 12 + (r['date'].dt.month - f.dt.month)
w = r.groupby(['cohort', 'age'])['guest_id'].nunique()
assert 'duckdb' in _code and any(calls(method) for method in ('sql', 'query', 'execute')), 'Выполните SQL-запрос через DuckDB и сохраните результат в sql.'
s = need('sql', _pd.DataFrame).copy()
assert s.columns.is_unique, 'У каждого столбца sql должно быть своё имя.'
for c in ('cohort', 'age', 'guests'):
    assert c in s.columns, f'В sql нет столбца {c}: дайте ему имя через AS {c}.'
cohort_dates = _pd.to_datetime(s['cohort'].astype(str), format='ISO8601', errors='coerce')
assert cohort_dates.eq(cohort_dates.dt.to_period('M').dt.to_timestamp()).all(), 'В sql столбец cohort должен содержать первое число месяца первого заказа.'
s['cohort'] = cohort_dates.dt.strftime('%Y-%m')
guests = s.set_index(['cohort', 'age'])['guests']
assert guests.index.is_unique, 'В sql повторяется пара (когорта, месяц жизни). Проверьте столбцы в GROUP BY.'
assert set(guests.index) == set(w.index), 'Сверьте пары (когорта, месяц жизни) в sql. Возраст считайте через date_diff(\'month\', …).'
assert guests.reindex(w.index).eq(w).fillna(False).all(), 'В sql для каждой пары нужно число разных гостей. Используйте COUNT(DISTINCT r.guest_id).'

expected = w.unstack(fill_value=0)
wd = need('wide', _pd.DataFrame).copy()
wd.index = _pd.to_datetime(wd.index.astype(str), format='ISO8601', errors='coerce').strftime('%Y-%m')
assert wd.index.is_unique and set(wd.index) == set(expected.index), 'В строках wide нужна каждая когорта из sql ровно один раз.'
assert wd.columns.is_unique and set(wd.columns) == set(expected.columns), 'В столбцах wide нужны номера месяцев жизни из sql.'
wd = wd.reindex(index=expected.index, columns=expected.columns).fillna(0)
assert wd.eq(expected).all().all(), 'Значения wide должны совпадать с guests из sql для каждой пары (когорта, месяц жизни). Проверьте index, columns и values при развороте.'
```

### hint
Начните с `WITH f AS (SELECT guest_id, MIN(date) AS first FROM raw GROUP BY guest_id)`. После CTE `f` соедините заказы с первой датой: `FROM raw AS r JOIN f USING (guest_id)`, сгруппируйте по когорте и месяцу жизни.

### hint
`date_trunc('month', f.first) AS cohort`, `date_diff('month', date_trunc('month', f.first), date_trunc('month', r.date)) AS age`, `COUNT(DISTINCT r.guest_id) AS guests`, `GROUP BY 1, 2`.

### hint
Матрица — `wide = sql.pivot(index="cohort", columns="age", values="guests")`. Этот способ сохранит значения каждой пары и проверит, что пары уникальны.

### solution
```python
import pandas as pd
import duckdb
raw = pd.read_csv("preorders.csv", parse_dates=["date"])
sql = duckdb.sql("""
    WITH f AS (
        SELECT guest_id, MIN(date) AS first FROM raw GROUP BY guest_id
    )
    SELECT date_trunc('month', f.first) AS cohort,
           date_diff('month', date_trunc('month', f.first), date_trunc('month', r.date)) AS age,
           COUNT(DISTINCT r.guest_id) AS guests
    FROM raw AS r
    JOIN f USING (guest_id)
    GROUP BY 1, 2
    ORDER BY 1, 2
""").df()
wide = sql.pivot(index="cohort", columns="age", values="guests")
wide
```

### explain
Запрос — та же логика, что в pandas, только по шагам SQL: CTE даёт первую дату гостя, JOIN приклеивает её к заказам, `date_diff` по обрезанным до месяца датам — календарный месяц жизни, `COUNT(DISTINCT)` — гости. В длинной таблице 21 строка: 6 + 5 + 4 + 3 + 2 + 1 — треугольник матрицы, «развёрнутый» в список. Частая ошибка — `COUNT(*)`: он посчитает заказы, и гость с десятью заказами в месяце даст десять «удержанных».

## task: reconcile | Сверка нашла расхождение | plus

Коллега прислал свой запрос: месяц жизни у него — `date_diff('day', f.first, r.date) // 30`. Сверьте его результат с матрицей pandas `a` (уже посчитана, индекс — строки `'2026-01'`, пустые ячейки — 0):

1. Разверните результат коллеги в `b`. В индексе нужны месяцы когорт вида `'2026-01'`, в столбцах — исходные номера месяцев жизни из запроса коллеги. Для сравнения заполните пустые ячейки нулями.
2. Сохраните `n_diff` — число ячеек, где `a` и `b` расходятся (с выравниванием и `fill_value=0`).
3. Сохраните `extra_cols` — список месяцев жизни, которые есть в `b`, но нет в `a`.

### setup
```python
import pandas as _pd0
_r0 = _pd0.read_csv('preorders.csv', parse_dates=['date'])
_f0 = _r0.groupby('guest_id')['date'].transform('min')
_r0['cohort'] = _f0.dt.to_period('M')
_r0['age'] = (_r0['date'].dt.year - _f0.dt.year) * 12 + (_r0['date'].dt.month - _f0.dt.month)
a = _r0.pivot_table(index='cohort', columns='age', values='guest_id', aggfunc='nunique', fill_value=0)
a.index = a.index.astype(str)
```

### starter
```python
import pandas as pd
import duckdb
raw = pd.read_csv("preorders.csv", parse_dates=["date"])
theirs = duckdb.sql("""
    WITH f AS (SELECT guest_id, MIN(date) AS first FROM raw GROUP BY guest_id)
    SELECT date_trunc('month', f.first) AS cohort,
           date_diff('day', f.first, r.date) // 30 AS age,
           COUNT(DISTINCT r.guest_id) AS guests
    FROM raw AS r JOIN f USING (guest_id)
    GROUP BY 1, 2
""").df()
# a — матрица pandas с календарными месяцами
```

### check
```python
import pandas as _pd
import duckdb as _dk
raw0 = _pd.read_csv('preorders.csv', parse_dates=['date'])
t = _dk.sql("""
    WITH f AS (SELECT guest_id, MIN(date) AS first FROM raw0 GROUP BY guest_id)
    SELECT date_trunc('month', f.first) AS cohort, date_diff('day', f.first, r.date) // 30 AS age,
           COUNT(DISTINCT r.guest_id) AS guests
    FROM raw0 AS r JOIN f USING (guest_id) GROUP BY 1, 2
""").df()
bw = t.pivot_table(index='cohort', columns='age', values='guests', fill_value=0)
bw.index = bw.index.strftime('%Y-%m')
dw = a.sub(bw, fill_value=0)
bb = need('b', _pd.DataFrame).copy()
bb.index = _pd.to_datetime(bb.index.astype(str), format='ISO8601', errors='coerce').strftime('%Y-%m')
assert bb.index.is_unique and set(bb.index) == set(bw.index), 'В индексе b нужен каждый месяц когорты из запроса коллеги ровно один раз. Используйте strftime("%Y-%m").'
assert bb.columns.is_unique and set(bb.columns) == set(bw.columns), 'В столбцах b сохраните исходные номера месяцев жизни из результата коллеги.'
bb = bb.reindex(index=bw.index, columns=bw.columns).fillna(0)
assert bb.eq(bw).all().all(), 'Для каждой пары (когорта, месяц жизни) в b сохраните число гостей из запроса коллеги.'
nd = int((dw != 0).sum().sum())
got = need('n_diff')
extra = ', '.join(str(int(c)) for c in bw.columns if c not in a.columns)
if got == int((a - bw).fillna(0).ne(0).sum().sum()) and got != nd:
    raise AssertionError(f'n_diff = {got}, а ячеек с разницей {nd}: вы спрятали расхождения. Обычное a - b даёт NaN в столбце {extra}, которого нет у a, а fillna(0) превращает эти NaN в «нет разницы». Используйте a.sub(b, fill_value=0).')
if got == int((a - bw).ne(0).sum().sum()) and got != nd:
    raise AssertionError(f'n_diff = {got}, а ячеек с разницей {nd}: вы посчитали NaN как разницу. В столбце {extra} у a нет значений, a - b даёт там NaN, а NaN != 0 — это True, поэтому засчиталась каждая ячейка столбца, даже где у b ноль. Используйте a.sub(b, fill_value=0).')
assert got == nd, f'n_diff = {got}, а ячеек с разницей {nd}. Считайте по diff = a.sub(b, fill_value=0): (diff != 0).sum().sum().'
assert sorted(need('extra_cols')) == sorted(c for c in bw.columns if c not in a.columns), 'В extra_cols сохраните исходные номера столбцов, которые есть только в b.'
```

### hint
Шаги те же, что в разделе «Сверка: два расчёта должны совпасть»: развернуть длинную таблицу в матрицу, привести индекс к строкам `'2026-01'`, вычесть с выравниванием и посчитать ненулевые ячейки.

### hint
`b = theirs.pivot_table(index="cohort", columns="age", values="guests", aggfunc="sum", fill_value=0)`, затем `b.index = b.index.strftime("%Y-%m")`. Вычитание — `a.sub(b, fill_value=0)`, а не `a - b`: у `b` есть столбец, которого нет у `a`.

### hint
```python
diff = a.sub(b, fill_value=0)
n_diff = int((diff != 0).sum().sum())
extra_cols = [c for c in b.columns if c not in ...]
```

### solution
```python
import pandas as pd
import duckdb
raw = pd.read_csv("preorders.csv", parse_dates=["date"])
theirs = duckdb.sql("""
    WITH f AS (SELECT guest_id, MIN(date) AS first FROM raw GROUP BY guest_id)
    SELECT date_trunc('month', f.first) AS cohort,
           date_diff('day', f.first, r.date) // 30 AS age,
           COUNT(DISTINCT r.guest_id) AS guests
    FROM raw AS r JOIN f USING (guest_id)
    GROUP BY 1, 2
""").df()
b = theirs.pivot_table(index="cohort", columns="age", values="guests", aggfunc="sum", fill_value=0)
b.index = b.index.strftime("%Y-%m")
diff = a.sub(b, fill_value=0)
n_diff = int((diff != 0).sum().sum())
extra_cols = [c for c in b.columns if c not in a.columns]
print(diff)
```

### explain
Расходятся 17 ячеек, а у коллеги есть лишний «месяц» 6: 30-дневные периоды не совпадают с календарными месяцами. Гость, который впервые заказал 28 января и вернулся 2 марта, у нас в месяце 2, а у коллеги — в периоде 1. Столбец 0 совпал полностью: размеры когорт оба расчёта считают одинаково, поэтому контрольная сумма (2 210 гостей) сошлась бы, а ошибку определений нашла только поячеечная сверка. Код здесь ни у кого не сломан — разное определение. Решение: договориться об одном и написать его в отчёте.

Почему `a.sub(b, fill_value=0)`, а не `a - b`. У `a` нет столбца 6, поэтому `a - b` даёт в нём `NaN` во всех шести ячейках, хотя у `b` там только одно ненулевое число (1 гость январской когорты). Дальше легко ошибиться в обе стороны:

- `(a - b).fillna(0)` и затем `!= 0` — 16 вместо 17: единственное расхождение в столбце 6 спряталось;
- `(a - b != 0)` — 22 вместо 17: `NaN != 0` даёт `True`, и засчитались все шесть ячеек столбца 6, включая пять нулевых у `b`.

С `fill_value=0` недостающий столбец `a` считается нулями, и разница честная: 17.

## task: dau-max | Самый активный день | warmup

Посчитайте `dau` — число разных гостей с предзаказом в каждый день с 1 января по 30 июня 2026 года (Series, индекс — календарная дата). Если в наблюдавшийся день заказов нет, DAU этого дня равен 0. Сохраните в `best_day` дату с наибольшим DAU, а в `best_dau` — сам этот DAU.

### starter
```python
import pandas as pd
o = pd.read_csv("preorders.csv", parse_dates=["date"])

```

### check
```python
import pandas as _pd
r = _pd.read_csv('preorders.csv', parse_dates=['date'])
calendar = _pd.date_range('2026-01-01', '2026-06-30')
w = r.groupby('date')['guest_id'].nunique().reindex(calendar, fill_value=0)
s = need('dau', _pd.Series).copy()
s.index = _pd.to_datetime(s.index.astype(str), format='ISO8601', errors='coerce')
assert s.index.is_unique and set(s.index) == set(w.index), 'В индексе dau нужна каждая дата календаря с 1 января по 30 июня ровно один раз. Включите дни без заказов.'
s = s.reindex(w.index)
if s.eq(r.groupby('date').size().reindex(calendar, fill_value=0)).fillna(False).all():
    raise AssertionError('В dau — число заказов в день, а нужно число разных гостей: nunique вместо size.')
for day, expected in w.items():
    v = s.at[day]
    assert close(v, expected), f'{day.date()}: в dau {v}, ожидается {expected}. Считайте разных гостей по этой дате.'
best = _pd.to_datetime(str(need('best_day')), format='ISO8601', errors='coerce')
assert w.get(best) == w.max(), 'В best_day сохраните дату с наибольшим DAU. Её даёт dau.idxmax().'
assert close(need('best_dau'), w.max()), 'В best_dau сохраните наибольшее число разных гостей за день. Его даёт dau.max().'
```

### hint
DAU — уникальные гости за день: `o.groupby("date")["guest_id"].nunique()`. Восстановите календарь с `reindex(pd.date_range("2026-01-01", "2026-06-30"), fill_value=0)`.

### hint
Дата максимума — `dau.idxmax()`, сам максимум — `dau.max()`.

### solution
```python
import pandas as pd
o = pd.read_csv("preorders.csv", parse_dates=["date"])
calendar = pd.date_range("2026-01-01", "2026-06-30")
dau = o.groupby("date")["guest_id"].nunique().reindex(calendar, fill_value=0)
best_day = dau.idxmax()
best_dau = dau.max()
print(best_day.date(), best_dau)
```

## task: sticky | Липкость по месяцам | base

Соберите таблицу `monthly` с месяцем в индексе и тремя столбцами:

- `dau` — средний DAU по всем календарным дням месяца, включая нулевые дни, округлённый до одного знака;
- `mau` — число разных гостей за месяц;
- `sticky` — средний DAU / MAU × 100, округлённый до одного знака. Для деления подходит и точный средний DAU, и значение из столбца `dau`.

Сохраните `best_month` — месяц с наибольшей липкостью строкой вида `"2026-01"` (подойдёт и `Period`, который вернёт `idxmax()`).

### starter
```python
import pandas as pd
o = pd.read_csv("preorders.csv", parse_dates=["date"])

```

### check
```python
import pandas as _pd
r = _pd.read_csv('preorders.csv', parse_dates=['date'])
dau = r.groupby('date')['guest_id'].nunique().reindex(_pd.date_range('2026-01-01', '2026-06-30'), fill_value=0)
dau_avg = dau.groupby(dau.index.to_period('M')).mean()
da = dau_avg.round(1)
mau = r.groupby(r['date'].dt.to_period('M'))['guest_id'].nunique()
st = (da / mau * 100).round(1)
st_precise = (dau_avg / mau * 100).round(1)

def _months(index):
    return _pd.to_datetime(index.astype(str), format='ISO8601', errors='coerce').to_period('M')

m = need('monthly', _pd.DataFrame).copy()
assert m.columns.is_unique, 'У каждого столбца monthly должно быть своё имя.'
for c in ('dau', 'mau', 'sticky'):
    assert c in m.columns, f'В monthly нет столбца {c}.'
m.index = _months(m.index)
assert m.index.is_unique and set(m.index) == set(da.index), 'В индексе monthly нужен каждый месяц с 2026-01 по 2026-06 ровно один раз.'
m = m.reindex(da.index)
sum_dau = dau.groupby(dau.index.to_period('M')).sum()
if m['mau'].eq(sum_dau).fillna(False).all():
    raise AssertionError('В mau получилась сумма DAU. Посчитайте разных гостей за месяц по исходным заказам.')
for month in da.index:
    row = m.loc[month]
    assert close(row['mau'], mau[month]), f'{month}: в mau {row["mau"]}, ожидается {mau[month]} разных гостей за месяц.'
    assert close(row['dau'], da[month], 0.051), f'{month}: в dau {row["dau"]}, ожидается {da[month]}. Возьмите среднее по всем календарным дням месяца.'
    assert close(row['sticky'], st[month], 0.051) or close(row['sticky'], st_precise[month], 0.051), f'{month}: проверьте sticky — средний DAU делится на MAU того же месяца и умножается на 100.'
best = _months(_pd.Index([need('best_month')]))[0]
sticky_values = _pd.to_numeric(m['sticky']).round(1)
assert sticky_values.get(best) == sticky_values.max(), 'В best_month сохраните месяц с наибольшей липкостью в monthly.'
```

### hint
DAU — `o.groupby("date")["guest_id"].nunique()`, затем `dau = dau.reindex(pd.date_range("2026-01-01", "2026-06-30"), fill_value=0)`. Средний за месяц — `dau.groupby(dau.index.to_period("M")).mean()`.

### hint
MAU — по заказам, а не по DAU: `o.groupby(o["date"].dt.to_period("M"))["guest_id"].nunique()`.

### hint
`monthly = pd.DataFrame({"dau": ..., "mau": ...})`, затем `monthly["sticky"] = (monthly["dau"] / monthly["mau"] * 100).round(1)`; лучший — `str(monthly["sticky"].idxmax())`.

### solution
```python
import pandas as pd
o = pd.read_csv("preorders.csv", parse_dates=["date"])
dau = o.groupby("date")["guest_id"].nunique().reindex(pd.date_range("2026-01-01", "2026-06-30"), fill_value=0)
dau_avg = dau.groupby(dau.index.to_period("M")).mean()
mau = o.groupby(o["date"].dt.to_period("M"))["guest_id"].nunique()
monthly = pd.DataFrame({"dau": dau_avg.round(1), "mau": mau})
monthly["sticky"] = (monthly["dau"] / monthly["mau"] * 100).round(1)
best_month = str(monthly["sticky"].idxmax())
monthly
```

### explain
Липкость выросла с 8.6 % в январе до 14.5 % в июне: средний гость месяца в июне заказывал около четырёх дней из тридцати. В марте и июне MAU составил 939 и 874, средний DAU — 99.4 и 127.0. Чтобы выяснить, стали ли прежние гости заказывать чаще, сравните дни заказов одной и той же группы за сопоставимые периоды. Если бы MAU посчитали суммой DAU, в январе вышло бы 885 вместо 330: постоянный гость посчитался бы по разу за каждый свой день, и липкость стала бы бессмысленной.

## task: wau-full | WAU только по полным неделям | base

На краях выгрузки недели неполные: первая неделя (29 декабря – 4 января) захватывает только 4 дня, последняя (29 июня – 5 июля) — 2. Соберите таблицу `weekly` (индекс — неделя `to_period("W")`) со столбцами `wau` — разные гости за неделю и `days` — сколько календарных дат периода наблюдения попало в неделю (включая полностью наблюдавшиеся дни без предзаказов). Оставьте в `full` только строки, где `days == 7`. Сохраните `n_full` — число полных недель и `min_wau` — наименьший WAU среди них.

### starter
```python
import pandas as pd
o = pd.read_csv("preorders.csv", parse_dates=["date"])
week = o["date"].dt.to_period("W")

```

### check
```python
import pandas as _pd
r = _pd.read_csv('preorders.csv', parse_dates=['date'])
g = r.groupby(r['date'].dt.to_period('W'))
_calendar = _pd.date_range('2026-01-01', '2026-06-30')
_days = _pd.Series(1, index=_calendar).groupby(_calendar.to_period('W')).sum()
w = _pd.DataFrame({'wau': g['guest_id'].nunique().reindex(_days.index, fill_value=0), 'days': _days})
wf = w[w['days'] == 7]
wk = need('weekly', _pd.DataFrame)
def _verify_weeks(table, expected):
    assert {'wau','days'} <= set(table.columns), 'Сохраните в таблице столбцы wau и days.'
    indexed = table.copy()
    indexed.index = indexed.index.astype(str)
    target = expected.copy()
    target.index = target.index.astype(str)
    assert indexed.index.is_unique and set(indexed.index)==set(target.index), 'Сверьте ключи недель по календарю периода наблюдения.'
    indexed = indexed.reindex(target.index)
    assert indexed['days'].eq(target['days']).all(), 'days — число календарных дней наблюдения в неделе. Используйте календарь с 1 января по 30 июня, включая даты без заказов.'
    assert indexed['wau'].eq(target['wau']).all(), 'wau — число разных гостей за эту неделю. Для недели без заказов укажите 0.'
_verify_weeks(wk, w)
_verify_weeks(need('full', _pd.DataFrame), wf)
assert need('n_full') == len(wf), 'n_full — число недель, в которых наблюдались все семь дней.'
assert need('min_wau') == wf['wau'].min(), 'min_wau — наименьший WAU среди полных недель.'

```

### hint
`wau` — уникальные гости по `o["date"].dt.to_period("W")`. Для `days` создайте отдельную Series единиц на `pd.date_range("2026-01-01", "2026-06-30")`, сгруппируйте её по неделям индекса и суммируйте: нулевой день покупок тоже наблюдался. Сведите оба ряда по ключу недели.

### hint
`full = weekly[weekly["days"] == 7]`, `n_full = len(full)`, `min_wau = full["wau"].min()`.

### solution
```python
import pandas as pd
o = pd.read_csv("preorders.csv", parse_dates=["date"])
week = o["date"].dt.to_period("W")
g = o.groupby(week)
calendar = pd.date_range("2026-01-01", "2026-06-30")
days = pd.Series(1, index=calendar).groupby(calendar.to_period("W")).sum()
weekly = pd.DataFrame({"wau": g["guest_id"].nunique().reindex(days.index, fill_value=0), "days": days})
full = weekly[weekly["days"] == 7]
n_full = len(full)
min_wau = full["wau"].min()
print(n_full, min_wau)
weekly.head(3)
```

### explain
Недель в выгрузке 27, полных — 25. Отброшены первая (4 дня, WAU 41) и последняя (2 дня, WAU 249). Наименьший WAU полной недели — 79 (5–11 января): база только набиралась. Если бы считали `days` через `size()`, получили бы число заказов, и условие `== 7` не выполнилось бы ни разу. Тот же приём — сначала проверить, сколько дней в периоде, — работает для месяцев и кварталов.

## task: sticky-city | Липкость по городам | star

Город гостя — в справочнике `preorder_guests.csv` (столбец `city`). Посчитайте липкость **июня 2026** по каждому городу: средний DAU за 30 дней июня (DAU — разные гости **этого города** в день. Выгрузка за июнь полная, день без заказов даёт ноль) делить на MAU июня этого города, × 100, округлить до 1 знака. Сохраните Series `city_sticky` (индекс — город) и `best_city` — город с наибольшей липкостью.

### starter
```python
import pandas as pd
o = pd.read_csv("preorders.csv", parse_dates=["date"])
guests = pd.read_csv("preorder_guests.csv")

```

### check
```python
import pandas as _pd
r = _pd.read_csv('preorders.csv', parse_dates=['date']).merge(_pd.read_csv('preorder_guests.csv'), on='guest_id')
j = r[r['date'].dt.to_period('M') == _pd.Period('2026-06', 'M')]
t = j.pivot_table(index='date', columns='city', values='guest_id', aggfunc='nunique').reindex(_pd.date_range('2026-06-01','2026-06-30')).fillna(0)
mau = j.groupby('city')['guest_id'].nunique()
w = (t.mean() / mau * 100).round(1)
s = need('city_sticky', _pd.Series)
assert s.index.is_unique, 'Каждый город должен встречаться в city_sticky ровно один раз.'
got = {str(k): float(v) for k, v in s.items()}
assert set(got) == set(w.index), f'Города в city_sticky: {sorted(got)}, а нужно {sorted(w.index)}.'
dau_all = j.groupby('date')['guest_id'].nunique().mean()
if all(close(got[c], dau_all / mau[c] * 100, 0.06) for c in got):
    raise AssertionError('Средний DAU взят по всей сети. Нужен DAU гостей своего города: nunique по паре (дата, город).')
for c in w.index:
    assert close(got[c], float(w[c]), 0.051), f'У {c} получилось {got[c]}, ожидалось {float(w[c])}: средний за дни июня DAU города / MAU города × 100.'
assert str(need('best_city')) == str(w.idxmax()), f'best_city = {need("best_city")!r}.'
```

### hint
Сначала `merge` заказов со справочником по `guest_id`, затем фильтр июня: `o["date"].dt.to_period("M") == "2026-06"`. DAU по городам удобно получить сводной: `pivot_table(index="date", columns="city", values="guest_id", aggfunc="nunique")` — строка на день, столбец на город.

### hint
Восстановите все 30 дат июня через `.reindex(pd.date_range("2026-06-01", "2026-06-30"))`. Заполните нулями пустые пары «дата, город» и возьмите `.mean()` по каждому столбцу. MAU — `groupby("city")["guest_id"].nunique()`. Делите Series на Series: pandas выровняет их по городам.

### solution
```python
import pandas as pd
o = pd.read_csv("preorders.csv", parse_dates=["date"])
guests = pd.read_csv("preorder_guests.csv")
j = o.merge(guests, on="guest_id")
j = j[j["date"].dt.to_period("M") == "2026-06"]
dau = j.pivot_table(index="date", columns="city", values="guest_id", aggfunc="nunique")
days = pd.date_range("2026-06-01", "2026-06-30")
dau = dau.reindex(days).fillna(0)
mau = j.groupby("city")["guest_id"].nunique()
city_sticky = (dau.mean() / mau * 100).round(1)
best_city = city_sticky.idxmax()
print(mau)
city_sticky
```

### explain
Пермь — 15.3 %, Казань и Тюмень — по 13.9 %: пермский гость июня заказывал в среднем около 4.6 дня из 30, казанский — около 4.2. Разница 1.4 п.п. небольшая, а MAU Тюмени — всего 87 гостей против 391–396 в Казани и Перми, так что её цифра шатается сильнее остальных. Ловушка задачи — взять общий DAU сети и делить на MAU города: общий средний DAU июня — 127 гостей, и у Тюмени выйдет 146 %, у Казани — 32.5 %. Больше 100 % — явный знак ошибки. Для честного сравнения городов числитель и знаменатель должны считаться по одним и тем же гостям.
