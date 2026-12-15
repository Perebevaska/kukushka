---
title: "Генераторы списков, zip, sorted"
lead: "Короткие записи для того, что вы уже умеете делать циклом: новый список одной строкой, параллельный обход двух списков и сортировка по любому признаку. Так пишут на Python в реальной работе."
recap:
  - "Генератор списка: `[round(p * 1.1) for p in prices]`; с фильтром: `[r for r in revenue if r > 50000]`."
  - "Генератор словаря: `{name: price for name, price in zip(names, prices)}`."
  - "`zip(a, b)` идёт по двум спискам сразу и выдаёт пары: `for r, o in zip(revenue, orders):`."
  - "`sorted(x, key=…)` сортирует по признаку: `key=len`, `key=lambda row: row[1]`. `max(d, key=d.get)` — ключ словаря с наибольшим значением."
  - "`sum(… for …)`, `any(…)`, `all(…)` — агрегаты прямо по выражению, без промежуточного списка."
---

## Новый список одной строкой

В уроке про циклы новый список строился так:

```python
prices = [210, 190, 260]
new_prices = []
for p in prices:
    new_prices.append(round(p * 1.1))
print(new_prices)
```

Для такого шаблона в Python есть короткая запись — **генератор списка** (*list comprehension*):

```python
prices = [210, 190, 260]
new_prices = [round(p * 1.1) for p in prices]
print(new_prices)
```

Читается справа налево: «для каждого `p` из `prices` — посчитай `round(p * 1.1)` — и собери в список». Результат тот же, но в одну строку и без пустого списка и `append`.

### С условием

В конец можно дописать фильтр `if`:

```python
revenue = [41200, 38900, 45100, 39800, 52300, 61700, 58400]
good_days = [r for r in revenue if r > 50000]
print(good_days)
```

::: sql
`[r for r in revenue if r > 50000]` — это `SELECT revenue FROM daily WHERE revenue > 50000`, а `[round(p * 1.1) for p in prices]` — `SELECT ROUND(price * 1.1) FROM menu`. Порядок частей похож: что выбрать — откуда — с каким условием.
:::

::: predict
```python static
print([x * 2 for x in [1, 2, 3] if x > 1])
```

- `[2, 4, 6]`
- [x] `[4, 6]`
- `[1, 4, 6]`

Почему: фильтр `if x > 1` отбрасывает 1, остаются 2 и 3, каждое умножается на 2.
:::

Бывает нужно не отбросить элементы, а подписать каждый по условию. Для этого есть выражение `A if условие else B` — «если… иначе» в одну строку. Оно ставится на место «что положить», в начало:

```python
profit = [1200, -300, 450]
labels = ["плюс" if x > 0 else "минус" for x in profit]
print(labels)
```

Это `CASE WHEN profit > 0 THEN 'плюс' ELSE 'минус' END`: ни один элемент не отбрасывается, в результате столько же значений, сколько в `profit`. Фильтр `if` без `else` стоит в конце, выбор значения `if … else` — в начале.

::: tip
Генератор списка хорош, когда помещается в одну понятную строку. Если внутри появляются вложенные условия и длинные выражения, обычный цикл читается легче — это не хуже.
:::

### Генератор словаря

Так же собирается словарь — в фигурных скобках, с двоеточием между ключом и значением:

```python
prices = {"Латте": 210, "Капучино": 190, "Раф": 260}
with_markup = {name: round(p * 1.1) for name, p in prices.items()}
print(with_markup)
```

### Разберём вместе: цикл → одна строка

Цикл, собирающий цены дешевле 250 ₽ с наценкой 10 %:

```python static
result = []
for p in prices:
    if p < 250:
        result.append(round(p * 1.1))
```

Генератор списка — те же три части, переставленные:

| часть | в цикле | в генераторе |
|---|---|---|
| что положить | `round(p * 1.1)` в `append` | **первым**: `round(p * 1.1)` |
| откуда брать | `for p in prices` | `for p in prices` |
| условие | `if p < 250:` | **последним**: `if p < 250` |

Итог: `[round(p * 1.1) for p in prices if p < 250]`.

::: figure comp-parts
Одинаковые цвета — одинаковые части. В генераторе «что положить» переезжает в начало, условие — в конец.
:::

Для `prices = [210, 190, 260, 150]`: 210 → 231, 190 → 209, 260 — пропущен условием, 150 → 165. Результат `[231, 209, 165]`.

```python
prices = [210, 190, 260, 150]
print([round(p * 1.1) for p in prices if p < 250])
```

Что получилось: генератор читается как фраза «округлённую цену с наценкой — для каждой цены — если она меньше 250». Если фраза не помещается в голове, лучше оставить обычный цикл: короткий код ценен, только пока он понятен.

{{practice: markup, filter}}

## zip: два списка параллельно

В уроке про циклы, чтобы идти по двум «параллельным» спискам, мы использовали `range(len(...))` и индексы. `zip` делает это проще — склеивает списки попарно:

```python
cities = ["Пермь", "Казань", "Тюмень"]
cups = [412, 538, 297]
for city, c in zip(cities, cups):
    print(city, c)
```

::: figure zip-pairs
Слева: `zip` берёт по элементу с каждой позиции и складывает в пару. Справа: если один список короче, лишние элементы длинного молча пропадают.
:::

`zip` отлично сочетается с генераторами:

```python
revenue = [41200, 38900, 45100]
orders = [130, 121, 140]
checks = [round(r / o) for r, o in zip(revenue, orders)]
print(checks)

names = ["Латте", "Раф"]
prices = [210, 260]
menu = dict(zip(names, prices))     # пары сразу в словарь
print(menu)
```

`dict(пары)` собирает словарь из пар «ключ, значение» — так же, как `set(список)` собирает множество.

::: warn
Если списки разной длины, `zip` молча остановится на самом коротком. Перед этим стоит убедиться, что длины совпадают.
:::

{{practice: p-zip, zip-print, dict-zip, moving}}

## Сортировка по признаку: key

До сих пор функции только вызывали — со скобками: `len("Раф")`. Но функцию можно и **передать** как значение — по имени, без скобок. Тогда её вызовет тот, кому её передали:

```python
f = len            # без скобок: f теперь — та же функция len
print(f("Раф"))    # вызываем через новое имя: 3
```

На этом построен параметр `key`. `sorted` умеет сортировать не только по самим значениям, но и по **признаку**: вы передаёте в `key` функцию (именем, без скобок), а `sorted` сама вызывает её для каждого элемента и сортирует по результатам:

```python
drinks = ["Раф", "Флэт уайт", "Латте", "Американо"]
print(sorted(drinks))            # обычный порядок строк Python
print(sorted(drinks, key=len))   # по длине названия
```

::: figure sort-key
`key=len` считает для каждого напитка признак — длину названия, — и сортирует напитки по этому числу.
:::

Для строк таблицы признак обычно — один из столбцов. Можно написать для него обычную функцию и передать её имя:

```python
def second(row):
    return row[1]

sales = [["Пермь", 84460], ["Казань", 106524], ["Тюмень", 63558]]
print(sorted(sales, key=second, reverse=True))
```

Заводить отдельную функцию ради одной сортировки неудобно, поэтому то же самое пишут прямо на месте, в одну строку — через `lambda`:

```python
sales = [["Пермь", 84460], ["Казань", 106524], ["Тюмень", 63558]]
by_revenue = sorted(sales, key=lambda row: row[1], reverse=True)
print(by_revenue)
```

`lambda row: row[1]` читается так: «функция, которая берёт `row` и возвращает `row[1]`». Это та же `second`, только без имени (поэтому `lambda` называют безымянной функцией) и без `return`: результат — выражение после двоеточия.

::: predict
```python static
print(sorted(["Раф", "Латте", "Мокко"], key=len))
```

- `['Латте', 'Мокко', 'Раф']`
- [x] `['Раф', 'Латте', 'Мокко']`
- `['Мокко', 'Латте', 'Раф']`

Почему: сортировка по длине: «Раф» — 3 буквы, «Латте» и «Мокко» — по 5. При равном признаке порядок сохраняется исходный.
:::

### Максимум по значению словаря

Частая задача — найти ключ с наибольшим значением. `max` тоже принимает `key`:

```python
counts = {"Латте": 41, "Раф": 23, "Флэт уайт": 44}
print(max(counts, key=counts.get))
```

`counts.get` — функция, которая по ключу возвращает значение. Значит, `max` сравнивает ключи по их значениям.

А отсортировать словарь по значениям — так:

```python
counts = {"Латте": 41, "Раф": 23, "Флэт уайт": 44, "Мокко": 12}
top = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)
print(top[:3])
```

::: sql
`sorted(..., key=lambda row: row[1], reverse=True)[:3]` — это `ORDER BY revenue DESC LIMIT 3`.
:::

Ключом может быть и кортеж — так записывают сортировку по нескольким полям. Кортежи сравниваются по первому элементу, а при равенстве — по второму. Минус перед числом разворачивает порядок только для этого поля:

```python
counts = {"Латте": 41, "Раф": 8, "Флэт уайт": 8, "Мокко": 12}
print(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))
```

Это `ORDER BY count DESC, name ASC`: Раф и Флэт уайт продали поровну, и Python сравнивает их названия. В Python при таком сравнении «Ё» стоит перед «А».

::: quiz
`counts = {"Латте": 345, "Раф": 120, "Капучино": 365}`. Что вернёт `max(counts)` без `key`?

- [x] `"Раф"`
  > Цикл по словарю идёт по ключам, и `max` сравнивает названия как строки. Среди этих трёх ключей последним идёт «Раф».
- [ ] `"Капучино"`
  > Чтобы сравнить по количеству, нужно `max(counts, key=counts.get)`.
- [ ] `365`
  > `max` от словаря работает с ключами, а не со значениями. Максимум значений — `max(counts.values())`.
- [ ] Ошибку: словари сравнивать нельзя
  > Сравниваются не словари, а их ключи-строки, и это допустимо.
:::

Коварство в том, что `max(counts)` без `key` иногда случайно даёт верный ответ: в `{"Латте": 41, "Флэт уайт": 44}` ключ «Флэт уайт» окажется последним и по количеству, и при сравнении названий. На других данных ответ окажется неверным, и такую ошибку трудно заметить.

{{practice: ranking, top-key, top3}}

## sum, any, all по выражению

Сумму можно посчитать прямо по выражению — без промежуточного списка:

```python
sales = [["Пермь", 412, 205], ["Казань", 538, 198], ["Казань", 301, 210]]
kazan = sum(c * p for city, c, p in sales if city == "Казань")
print(kazan)
```

Это тот же генератор, только без квадратных скобок: внутри скобок вызова функции их можно опустить — Python считает значения на лету, не собирая список целиком.

`any` отвечает «есть ли хоть один», `all` — «все ли»:

```python
profit = [12000, 8300, -1500, 9100]
print(any(x < 0 for x in profit))     # был ли убыточный день
print(all(x > 0 for x in profit))     # все ли дни в плюсе
```

::: sql
`any(...)` — как `EXISTS (SELECT … WHERE …)`.
:::

::: warn Типичные ошибки
- **Условие не на месте.** Фильтр `if` — в конце генератора: `[x for x in profit if x > 0]`. Запись `if ... else` перед `for` — это не фильтр, а выбор значения для каждого элемента, как в примере с подписями «плюс» и «минус».
- **`zip` списков разной длины.** Лишние элементы длинного списка молча отбрасываются.
- **`sort(key=...)` без функции.** `key` принимает функцию: `key=len`, `key=lambda r: r[1]` — без скобок вызова.
- **`max(counts)` у словаря.** Для словаря с названиями напитков без `key` вернёт максимальный **ключ** при сравнении строк Python. Для сравнения количества нужен `key=counts.get`.
:::

{{practice: any-all}}

## Практика

## task: markup | Наценка одной строкой | warmup

Сделайте `new_prices` — цены с наценкой 10 %, округлённые до целого, — одним генератором списка.

Тренажёр подставит и другие цены. Например, из 199 ₽ после наценки получится 218,90 ₽, а после округления — 219 ₽.

### starter
```python
prices = [210, 190, 260, 150]

```

### check
```python
import ast

assert need('new_prices') == [231, 209, 286, 165], f'new_prices = {need("new_prices")}.'
# Запоминаем результаты включений до возможных изменений списка в цикле.
_made = []
def _capture(values):
    _made.append(values.copy())
    return values

class _Track(ast.NodeTransformer):
    def visit_ListComp(self, node):
        self.generic_visit(node)
        call = ast.Call(func=ast.Name(id='_dsc_capture_list', ctx=ast.Load()),
                        args=[node], keywords=[])
        return ast.copy_location(call, node)

_tree = _Track().visit(ast.parse(_code))
exec(compile(ast.fix_missing_locations(_tree), '<markup>', 'exec'),
     {'_dsc_capture_list': _capture, '__name__': '__main__'})
assert need('new_prices') in _made, (
    'Соберите new_prices генератором списка [… for … in …].')
_other = rerun_with(prices=[199, 162, 241, 150]).get('new_prices')
assert _other == [219, 178, 265, 165], (
    'На цене 199 ₽ после наценки получается 218,90 ₽. Проверьте, как вы округляете до целого.')
```

### hint
Схема: `[выражение for элемент in список]`.

### hint
`new_prices = [round(p * 1.1) for p in prices]`.

### solution
```python
prices = [210, 190, 260, 150]
new_prices = [round(p * 1.1) for p in prices]
```

## task: filter | Фильтр одной строкой | warmup

Отберите в `small` чеки меньше 300 рублей генератором с условием.

### starter
```python
checks = [450, 120, 320, 275, 610, 90, 300]

```

### check
```python
assert need('small') == [120, 275, 90], f'small = {need("small")}. 300 — уже не меньше 300.'
import ast
assert any(isinstance(node, ast.ListComp) and any(gen.ifs for gen in node.generators)
           for node in ast.walk(ast.parse(_code))), 'Соберите список генератором с условием: [значение for ... if ...].'
assert rerun_with(checks=[300, 299.5, 25, 310]).get('small') == [299.5, 25], 'Проверьте отбор на других чеках: 299.5 и 25 меньше 300, ровно 300 уже за границей.'
```

### hint
Условие ставится в конце: `[элемент for элемент in список if условие]`.

### hint
`small = [c for c in checks if c < 300]`.

### solution
```python
checks = [450, 120, 320, 275, 610, 90, 300]
small = [c for c in checks if c < 300]
```

## task: p-zip | Соберите расчёт через zip | warmup

Соберите программу, которая выводит средние чеки по дням: `[317, 321]`.

### parsons
```python
revenue = [41200, 38900]
orders = [130, 121]
checks = [round(r / o) for r, o in zip(revenue, orders)]
print(checks)
```

### check
```python
assert _lines == ['[317, 321]'], f'Должно вывестись [317, 321]. Сейчас: {_lines}'
```

### hint
Списки должны существовать до строки, в которой их склеивает `zip`.

### hint
`zip(revenue, orders)` выдаёт пары; в генераторе — `round(r / o)` для каждой пары.

## task: zip-print | Город и чашки | warmup

С помощью `zip` выведите строки вида `Пермь: 412`.

### starter
```python
cities = ["Пермь", "Казань", "Тюмень"]
cups = [412, 538, 297]

```

### check
```python
assert _lines == ['Пермь: 412', 'Казань: 538', 'Тюмень: 297'], f'Сейчас: {_lines}'
assert calls('zip'), 'Используйте zip.'
```

### hint
`zip` идёт по двум спискам «в ногу» и выдаёт пары.

### hint
`for city, c in zip(cities, cups): print(f"{city}: {c}")`.

### solution
```python
cities = ["Пермь", "Казань", "Тюмень"]
cups = [412, 538, 297]
for city, c in zip(cities, cups):
    print(f"{city}: {c}")
```

## task: dict-zip | Меню из двух списков | base

Соберите словарь `menu` «название → цена» из двух списков. Позиции дешевле 160 рублей в меню не включайте.

### starter
```python
names = ["Латте", "Капучино", "Американо", "Раф", "Эспрессо"]
prices = [210, 190, 150, 260, 120]

```

### check
```python
assert need('menu') == {'Латте': 210, 'Капучино': 190, 'Раф': 260}, f'menu = {need("menu")}.'
```

### hint
«Дешевле 160 — не включать» значит «включать, если цена не меньше 160».

### hint
Генератор словаря с условием: `{n: p for n, p in zip(names, prices) if p >= 160}`.

### solution
```python
names = ["Латте", "Капучино", "Американо", "Раф", "Эспрессо"]
prices = [210, 190, 150, 260, 120]
menu = {n: p for n, p in zip(names, prices) if p >= 160}
```

### explain
В меню — латте, капучино и раф; американо (150) и эспрессо (120) не прошли. Генератор словаря с `zip` — самый короткий путь от двух параллельных списков к справочнику.

## task: ranking | Рейтинг городов | base

С помощью `sorted` расположите строки по выручке от большей к меньшей. Сохраните в `ranking` только названия городов в этом порядке.

### starter
```python
sales = [["Пермь", 84460], ["Казань", 106524], ["Тюмень", 63558], ["Уфа", 68985]]

```

### check
```python
assert need('ranking') == ['Казань', 'Пермь', 'Уфа', 'Тюмень'], f'ranking = {need("ranking")}.'
assert calls('sorted'), 'Используйте sorted с key.'
```

### hint
`key` говорит `sorted`, по чему сравнивать строки: по выручке — второму элементу. `key` — это функция, а не выражение: `key=row[1]` не сработает, нужно `key=lambda row: row[1]`.

### hint
Сначала `sorted(sales, key=lambda row: row[1], reverse=True)`, потом генератор `[row[0] for row in …]`.

### solution
```python
sales = [["Пермь", 84460], ["Казань", 106524], ["Тюмень", 63558], ["Уфа", 68985]]
ranking = [row[0] for row in sorted(sales, key=lambda row: row[1], reverse=True)]
```

### explain
Рейтинг: Казань, Пермь, Уфа, Тюмень. `lambda row: row[1]` — маленькая функция «взять выручку из строки»; `sorted` вызывает её для каждой строки, чтобы понять, что с чем сравнивать.

## task: top-key | Хит продаж | base

Найдите в `top` самый продаваемый напиток **одной строкой** через `max` с `key`.

### starter
```python
counts = {"Латте": 41, "Раф": 23, "Капучино": 37, "Флэт уайт": 44, "Мокко": 12}

```

### check
```python
assert need('top') == 'Флэт уайт', f'top = {need("top")!r}.'
import ast as _ast
assert any(isinstance(_n, _ast.Call) and
           ((isinstance(_n.func, _ast.Name) and _n.func.id == 'max') or
            (isinstance(_n.func, _ast.Attribute) and _n.func.attr == 'max')) and
           any(_kw.arg in ('key', None) for _kw in _n.keywords)
           for _n in _ast.walk(_ast.parse(_code))), 'Используйте max с аргументом key, который сравнивает количества заказов.'
for _counts in [{'Айс': 17, 'Матча-латте': 1, 'Ямс': 2}, {'Ямс': 2, 'Айс': 17, 'Матча-латте': 1}, {'Раф': 9, 'Чай': 3, 'Какао': 21}]:
    _expected = max(_counts, key=_counts.get)
    _other = rerun_with(counts=_counts)
    assert _other.get('top') == _expected, 'На другом словаре top должен содержать напиток с наибольшим количеством заказов. Сравнивайте значения, а не названия или их длину.'
```

### hint
`max` по словарю перебирает ключи; `key=counts.get` говорит сравнивать их значения.

### hint
`top = max(counts, key=counts.get)`.

### solution
```python
counts = {"Латте": 41, "Раф": 23, "Капучино": 37, "Флэт уайт": 44, "Мокко": 12}
top = max(counts, key=counts.get)
```

### explain
Хит — флэт уайт (44). Это та самая ловушка из теории: `max(counts)` без `key` здесь случайно дал бы тот же ответ, потому что «Флэт уайт» идёт последним при сравнении названий в этом словаре.

## task: any-all | Есть ли проблемы | base

Сохраните в `has_loss` ответ «был ли хоть один убыточный день (прибыль меньше нуля)», а в `all_plan` — «во все ли дни прибыль была не меньше 5000». Используйте `any` и `all`.

### starter
```python
profit = [12000, 8300, -1500, 9100, 4800]

```

### check
```python
assert need('has_loss') is True, f'has_loss = {need("has_loss")!r}.'
assert need('all_plan') is False, f'all_plan = {need("all_plan")!r}.'
assert calls('any') and calls('all'), 'Используйте any и all.'
```

### hint
`any` — «хотя бы один True», `all` — «все True».

### hint
`any(x < 0 for x in profit)`, `all(x >= 5000 for x in profit)`.

### solution
```python
profit = [12000, 8300, -1500, 9100, 4800]
has_loss = any(x < 0 for x in profit)
all_plan = all(x >= 5000 for x in profit)
```

### explain
Убыточный день был (−1 500), и не во все дни прибыль ≥ 5 000 (4 800 в последний). `any`/`all` останавливаются, как только ответ ясен, — на длинных списках это экономит время.

## task: top3 | Тройка лидеров | plus

Получите `top3` — список из трёх пар `(напиток, количество)` с наибольшими продажами, по убыванию.

### starter
```python
counts = {"Латте": 41, "Раф": 23, "Капучино": 37, "Флэт уайт": 44, "Мокко": 12}

```

### check
```python
t = need('top3')
assert [tuple(x) for x in t] == [('Флэт уайт', 44), ('Латте', 41), ('Капучино', 37)], f'top3 = {t}.'
```

### hint
`counts.items()` даёт пары. Отсортируйте их по второму элементу пары по убыванию и возьмите первые три.

### hint
`sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[:3]`.

### solution
```python
counts = {"Латте": 41, "Раф": 23, "Капучино": 37, "Флэт уайт": 44, "Мокко": 12}
top3 = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[:3]
```

### explain
Тройка: флэт уайт (44), латте (41), капучино (37). Пары «ключ, значение» сортируются целиком, поэтому название не теряется — в отличие от сортировки одних чисел.

## task: moving | Скользящее среднее | star

Скользящее среднее за 3 дня сглаживает колебания: для каждого дня, начиная с третьего, это среднее его выручки и двух предыдущих дней. Постройте `ma3` одним генератором списка, округлив до целого.

Решение должно работать со списком `revenue` любой длины. Например, с восьмым днём в `ma3` появится ещё одно среднее. Тренажёр проверит решение на списке другой длины.

### starter
```python
revenue = [41200, 38900, 45100, 39800, 52300, 61700, 58400]

```

### check
```python
import ast as _ast

def _averages(days):
    return [round(sum(days[i:i + 3]) / 3) for i in range(len(days) - 2)]

_days = need('revenue')
_expected = _averages(_days)
assert need('ma3') == _expected, f'ma3 = {need("ma3")!r}. Ожидается {_expected!r}.'
_made = []

def _capture(values):
    _made.append((values, values.copy()))
    return values

class _Track(_ast.NodeTransformer):
    def visit_ListComp(self, node):
        self.generic_visit(node)
        call = _ast.Call(func=_ast.Name(id='_dsc_capture_list', ctx=_ast.Load()),
                         args=[node], keywords=[])
        return _ast.copy_location(call, node)

_tree = _Track().visit(_ast.parse(_code))
_env = {'_dsc_capture_list': _capture, '__name__': '__main__'}
exec(compile(_ast.fix_missing_locations(_tree), '<moving>', 'exec'), _env)
_ma3 = _env.get('ma3')
assert any(_ma3 is values and _ma3 == original for values, original in _made), (
    'Соберите ma3 одним генератором списка [… for … in …].')

_probe = [41200, 38900, 45100, 39800, 52300, 61700, 58400]
if len(_days) != len(_probe) + 1:
    _probe.append(90000)
_expected = _averages(_probe)
_other = rerun_with(revenue=_probe).get('ma3')
assert _other == _expected, (
    f'Для списка из {len(_probe)} дней ma3 = {_other!r}. Ожидается {_expected!r}. '
    'Для каждого полного окна нужно одно среднее. Проверьте, где заканчивается перебор дней.')
```

### hint
Окно из трёх дней, заканчивающееся на дне `i`, — это срез `revenue[i - 2:i + 1]`.

### hint
`[round(sum(revenue[i - 2:i + 1]) / 3) for i in range(2, len(revenue))]`

### solution
```python
revenue = [41200, 38900, 45100, 39800, 52300, 61700, 58400]
ma3 = [round(sum(revenue[i - 2:i + 1]) / 3) for i in range(2, len(revenue))]
```

### explain
В Python первый результат появляется для третьего дня. Оконная функция SQL вычисляет среднее и по **неполной** рамке в начале таблицы. Сравните первые три строки после округления:

| День | Выручка | SQL: среднее по доступным дням | Python: среднее за три дня |
|---|---:|---:|---:|
| 1 | 41 200 | 41 200 | — |
| 2 | 38 900 | 40 050 | — |
| 3 | 45 100 | 41 733 | 41 733 |

Чтобы получить тот же ряд, в SQL посчитайте число строк в каждом окне, а во внешнем запросе оставьте только полные окна. Здесь в таблице `daily` по одной записи на каждый день, пропусков в выручке нет.

```sql
SELECT day, ROUND(mean_revenue) AS ma3
FROM (
    SELECT day, AVG(revenue) OVER w AS mean_revenue, COUNT(*) OVER w AS n
    FROM daily
    WINDOW w AS (ORDER BY day ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)
) AS windows
WHERE n = 3
ORDER BY day;
```

Для тех же значений в pandas результат даёт `s.rolling(3).mean().dropna().round()`, где `s` — выручка в порядке дней.
