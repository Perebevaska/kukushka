---
title: "Проект: три месяца продаж"
lead: "Финал главы. Сеть кофеен просит разобрать осень. Вместо «посчитаем всё подряд» мы заранее формулируем шесть гипотез, решаем, какая цифра подтвердит или опровергнет каждую, и проверяем их на pandas — с проверкой на каждом шаге. В конце — таблица вердиктов и проект, сданный блокнотом по шаблону."
files: [orders_3m.csv, shops.csv, menu.csv]
recap:
  - "Сначала гипотезы и правила решения, потом расчёт: «гипотеза → метрика → порог → вердикт». Порог назначают до того, как увидели цифру."
  - "После присоединения каждого справочника сверьте по `shop_id` число заказов и выручку с исходным CSV в SQL. Проверьте заказы без пары."
  - "Помесячные KPI — `groupby` по `dt.to_period(\"M\")` с именованными агрегатами; рост раскладывают на заказы × средний чек."
  - "Сравнения «до и после» и «одни против других» — это группировка по признаку и доля/разница в процентах. Совпадение во времени — ещё не причина."
  - "Сводная таблица «день недели × час» — быстрый способ найти пики нагрузки."
  - "«Не подтвердилась» — тоже результат: о нём пишут в выводе так же честно, как о находках."
  - "Проект сдаётся блокнотом по шаблону: разделы по гипотезам, markdown-вывод после каждого, общий вывод; перед сдачей — Restart & Run All и `check_notebook.py`."
---

## Задача

> Подведи итоги осени по сети: динамику по месяцам, сравнение городов и кофеен с учётом их размера, продажи сезонного напитка (он появился в ноябре), разницу между гостями с картой и без, часы пик и маржу по категориям. В конце — короткая сводка ключевых цифр.

Данные — те же три файла: заказы `orders_3m.csv`, кофейни `shops.csv`, меню `menu.csv`.

## Гипотезы вместо «посчитаем всё»

Зачем: запрос звучит как список из шести тем. Можно посчитать по каждой десяток таблиц — и утонуть в них. Аналитик поступает иначе: превращает каждую тему в **гипотезу** — утверждение, которое данные могут подтвердить или опровергнуть, — и заранее решает, какая цифра это покажет.

::: tip Аналогия
Гипотеза с порогом — как ставка до начала матча: «наши выиграют с разницей в два гола». Если сформулировать ставку после матча, она всегда «сыграет». Так и с данными: порог, придуманный после того, как увидели цифру, подгоняется под цифру. В анализе «проигранная ставка» — не потеря, а полноценный результат.
:::

Хорошая гипотеза состоит из трёх частей:

1. **Утверждение** — конкретное и проверяемое: «гости с картой тратят за заказ больше», а не «карта — это хорошо».
2. **Метрика** — какое число её проверяет: разница среднего чека с картой и без, в процентах.
3. **Правило решения** — порог, назначенный заранее: «подтвердилась, если разница не меньше 5 %».

Игрушечный пример. Гипотеза: «гости с картой тратят больше». Порог — 5 %. Пусть средний чек с картой 315 ₽, без карты — 300 ₽. Разница: (315 − 300) / 300 = 0.05, то есть 5 % — ровно на пороге, гипотеза подтвердилась. При 309 ₽ разница была бы 3 % — «не подтвердилась», хотя чек с картой и выше. Порог 5 % — договорённость о том, какая наблюдаемая разница интересна бизнесу. Он не проверяет случайность и не измеряет действие карты. Даже при разнице 7 % подтвердится лишь описание двух групп заказов: карту могли выбрать гости с другим исходным чеком. Для измерения изменения после выдачи карты потребуется отдельное сравнение, например эксперимент из главы 5.

::: figure hypothesis-flow
Гипотеза как цепочка из пяти шагов. Первые три записывают в блокнот до расчёта, поэтому вердикт следует из правила, а не из впечатления от цифры. Внизу — игрушечный пример: при чеке 315 ₽ гипотеза подтвердилась, при 309 ₽ — нет.
:::

Шесть гипотез проекта и правила решения:

| | гипотеза | шаг | метрика | подтвердилась, если |
|---|---|---|---|---|
| H1 | Сеть растёт: каждый месяц выручка выше предыдущего | 2 | рост выручки месяц к месяцу | оба прироста больше 0 |
| H2 | Среди самых вместительных кофеен есть лидер по выручке | 3 | множества лидеров по местам и по выручке | у множеств есть общая кофейня |
| H3 | Рост ноября дал сезонный напиток | 4 | доля напитка в выручке ноября, изменение чека | наблюдением не проверить — см. ниже |
| H4 | Гости с картой тратят за заказ больше | 5 | разница среднего чека, % | разница не меньше 5 % |
| H5 | Пик нагрузки — утро выходных | 6 | клетка «день × час» с максимумом заказов | суббота или воскресенье, до 12:00 |
| H6 | «Не кофе» выгоднее кофе по марже | 7 | разница маржи, процентные пункты | «не кофе» выше на 3 п. п. и больше |

H3 спрашивает о **причине**. Данные покажут долю напитка в выручке ноября и изменение чека. Чтобы оценить вклад напитка в это изменение, понадобится отдельное сравнение. Её вердикт в проекте — «не опровергнута, нужен эксперимент» (глава 5). Остальные пять проверяются правилом, и в шаге 8 вы соберёте по ним таблицу вердиктов.

::: quiz
Какая формулировка — проверяемая гипотеза для этого проекта?

- [x] «Средний чек заказов с картой лояльности минимум на 5 % выше, чем без карты»
  > Есть метрика (средний чек), сравнение (с картой против без) и порог (5 %). По данным можно однозначно сказать «да» или «нет».
- [ ] «Карта лояльности полезна для сети»
  > «Полезна» — не метрика. Непонятно, какое число подтвердит или опровергнет такое утверждение.
- [ ] «Посмотрим, как ведут себя гости с картой»
  > Это тема исследования, а не гипотеза: в ней нет утверждения, которое могло бы оказаться ложным.
- [ ] «Гости с картой лучше»
  > Лучше по чему — по чеку, частоте, марже? Без метрики и порога любой результат можно истолковать как подтверждение.
:::

::: quiz
Выручка в ноябре выросла. Какой вопрос нужно задать первым, прежде чем хвалить кофейни?

- [x] Из чего сложился рост: больше заказов, выше средний чек или новые позиции и кофейни?
  > Сравните число заказов и средний чек. Измерьте долю сезонного напитка в выручке ноября. Чтобы оценить вклад напитка в прирост, понадобится отдельное сравнение.
- [ ] Какая кофейня заработала больше всех?
  > Полезная цифра, но она не объясняет, откуда взялся рост сети.
- [ ] Можно ли округлить выручку до тысяч?
  > Оформление важно, но сначала смысл.
- [ ] Сколько строк в выгрузке?
  > Объём данных проверяют при загрузке, причину роста он не объясняет.
:::

## Разберём вместе: из чего сложился рост ноября

Шаг 2 покажет, что выручка ноября выросла к октябрю на 9.6 %. Директор спросит: «за счёт чего?» Выручка = число заказов × средний чек, поэтому рост раскладывается на два множителя:

| | октябрь | ноябрь | изменение |
|---|---|---|---|
| заказов | 700 | 738 | 738 / 700 = **1.054** (+5.4 %) |
| средний чек, ₽ | 333.9 | 347.2 | 347.2 / 333.9 = **1.040** (+4.0 %) |
| выручка, ₽ | 233 756 | 256 198 | 1.054 × 1.040 ≈ **1.096** (+9.6 %) |

::: figure growth-decomp
Выручка — это площадь прямоугольника «заказы × средний чек». Октябрь — серый прямоугольник, ноябрь — он же с двумя полосами и уголком. Полоса справа — рубли от новых заказов, полоса сверху — от подорожания чека, уголок — от обоих сразу. Вместе они дают 22 442 ₽ прироста.
:::

1. Примерно половина роста — больше заказов, половина — дороже чек.
2. Рост чека совпал с появлением сезонного напитка — он стоит дороже обычного (шаг 4 покажет его долю: около 16 % выручки ноября).
3. Но совпадение во времени — не доказательство: в ноябре и без нового напитка мог вырасти спрос на крупные стаканы. Поэтому H3 и получает вердикт «нужен эксперимент» (глава 5).

Что получилось: одно число «+9.6 %» превратилось в два понятных рычага. Такая декомпозиция — одна строка кода на шаге 2, а вывод для директора становится содержательным.

::: warn Типичные ошибки проекта
- **Порог придумали после расчёта.** «Разница 2.4 % — ну, это заметно» — так подтверждается любая гипотеза. Правило решения записывают в блокнот до расчёта.
- **«Не подтвердилась» выкинули из отчёта.** В отчёте сохраните наблюдаемую разницу и границу вывода. Непройденный описательный порог сам по себе не решает, стоит ли запускать акцию.
- **Не проверили строки после соединения.** Дубль в справочнике размножит заказы и выручку.
- **Сравнение кофеен.** Общая выручка отвечает на вопрос, сколько принесла точка. Выручка на место помогает сравнить продажи точек разной вместимости. В обе суммы входят зал, доставка и заказы навынос.
- **Эффект сезонного напитка = вся разница ноября.** Ноябрь отличается от октября не только меню.
- **Средний чек гостей без карты как «средний гость».** Без карты — это заказы, а не гости: один человек может быть и там, и там.
:::

## Сдайте проект блокнотом

Пройдите шаги 1–8 в тренажёре, затем соберите отчёт в Jupyter. Начиная со второго шага, тренажёр каждый раз сам собирает `full`. В своём блокноте соберите её один раз и используйте для всех расчётов. Шаг 9 со звездой — по желанию.

1. **Подготовьте файлы.** Скачайте [шаблон проекта](../notebooks/ch02-project-template.ipynb) в папку из [урока про uv и Jupyter](08-jupyter.html) и сохраните как `autumn.ipynb`. Положите три CSV в `data/` рядом с блокнотом. Добавьте `import duckdb` к остальным импортам в первой кодовой ячейке и выполните её. В разделе «Данные» используйте `DATA = data_folder("orders_3m.csv", "shops.csv", "menu.csv")` и прочитайте файлы, например `pd.read_csv(DATA / "shops.csv")`.
2. **Проверьте два соединения.**
   - Возьмите SQL-итог из исходного `orders_3m.csv` по [примеру сверки](07-duckdb.html#сверка-итогов-по-кодам-кофеен). В блокноте прочитайте файл как `raw_sql = duckdb.read_csv(str(DATA / "orders_3m.csv"))` и укажите в запросе `FROM raw_sql`.
   - Соедините заказы сначала с кофейнями по `shop_id`, затем с меню по `drink`. После каждого соединения сравните с SQL число заказов и выручку по каждому `shop_id`. Для поиска заказов без пары можно добавить к соединениям `indicator="shop_match"` и `indicator="menu_match"` и выбрать строки со значением `"left_only"`.
   - Сразу после кода загрузки и сверки в разделе «Данные» напишите короткий вывод в Markdown-ячейке, до следующего заголовка. Например, «В выгрузке 2 089 строк и 2 089 уникальных `order_id`. Значит, в исходной таблице число строк даёт число заказов». Если есть пропуски или изменились итоги после соединения, укажите, какие ключи требуют проверки. Если вы вынесли сверку в отдельный раздел, завершите каждый раздел своим выводом. Можно вывести текст из кода, как в пункте 4.
3. **Рассчитайте метрики.** В цели запишите шесть гипотез и правила решения. В анализе сделайте по разделу `##` на гипотезу, например `## 4.1. H1: сеть растёт`, и используйте проверенную `full` для расчётов шагов 2–7. В разделе H2 добавьте сравнение городов из шага 3. Замените пометки ✎ своим текстом.
4. **Запишите вывод под каждым расчётом.** Сверьте показатель с правилом, например «H4 не подтвердилась. Чек с картой выше на 2,4 %, порог — 5 %». Для H3 приведите наблюдение из шага 4 и поясните, зачем нужен эксперимент. Можно написать вывод в Markdown-ячейке. Чтобы числа в тексте обновлялись при запуске, добавьте `from IPython.display import Markdown, display` в первую кодовую ячейку, соберите текст с рассчитанными числами в строку `conclusion` и покажите её через `display(Markdown(conclusion))` после расчёта.

   Сверьте и знак изменения. Если чек снизился, фраза «чек вырос на −4 %» запутает читателя. Когда `check_change` уже выражено в процентах, запись `f"Изменение среднего чека {check_change:+.1f}%"` подойдёт и при росте, и при снижении.
5. **Соберите общий вывод.** Покажите таблицу с шестью строками H1–H6 из шага 8. Кратко напишите, что сделали, что нашли и что предлагаете.
6. **Запустите блокнот с нуля.** Выберите **Kernel → Restart Kernel and Run All Cells** и сохраните выводы. Найдите H1–H6 в отчёте. Для каждой строки проверьте, где рассчитана метрика, по какому правилу сделан вывод и совпадают ли числа. В сравнении городов найдите обоих лидеров и проверьте, какие места вошли в знаменатель. Затем положите [check_notebook.py](../notebooks/check_notebook.py) рядом с блокнотом и запустите в терминале из папки проекта:

   ```sh
   uv run python check_notebook.py autumn.ipynb
   ```

   Скрипт проверит запуск и структуру отчёта. Если появится раздел «Надо исправить», устраните указанные проблемы и повторите запуск.

7. **Передайте отчёт для повторного запуска.** В следующих уроках сохраните блокнот и README в Git. Затем [повторите запуск по README в чистой папке](10b-git-github.html#воспроизведите-отчёт-по-readme). После этой проверки можно опубликовать проект на GitHub.

::: deep Необязательно: сверка чисел с эталонами
Из скачанного архива курса можно дополнительно сверить результаты шагов. Используйте имена переменных из тренажёра и запустите:

```sh
uv run python check_notebook.py autumn.ipynb --project ch02/09-project --course ПАПКА_КУРСА
```

`ПАПКА_КУРСА` — путь к распакованному архиву, например `~/Downloads/ds-course`. Если скрипт пишет «частично проверено», откройте указанный шаг в блокноте и проверьте отмеченный расчёт или вывод вручную. Для шага 8 убедитесь, что читатель видит все шесть строк H1–H6. На сайте достаточно самопроверки из шагов 6–7.
:::

::: figure project-flow
Путь проекта целиком: три файла соединяются в `full` (шаг 1), по ней проверяются шесть гипотез (шаги 2–7), из результатов собираются вердикты и сводка (шаги 8–9). Затем всё переносится в блокнот по шаблону и проходит самопроверку.
:::

::: tip
Это повторение всей главы. В подсказках указано, на какой урок опирается шаг. Если что-то забылось — шпаргалка в шапке и поиск (<kbd class="mod">Ctrl</kbd>+<kbd>K</kbd>).
:::

## Практика

Два заказа на 2 и 3 чашки — это **2 заказа и 5 чашек**. В `monthly.orders` и сводной нагрузки считаем заказы, в выручке — рубли. После соединения проверьте не только длину, но и соответствие `shop_id → city, seats` и `drink → category, cost_s`: столько же строк может остаться и при ошибочном ключе.

## task: load | Шаг 1. Загрузка и соединение | base

Загрузите три файла (у заказов `datetime` — сразу датой), присоедините к заказам кофейни по `shop_id` и меню по `drink`. Сохраните все заказы, даже если в справочнике нет пары. Если любой из справочников содержит повтор ключа, остановите расчёт с ошибкой. В `merge` эти правила задают `how="left"` и `validate="many_to_one"`. Результат — `full`. Сохраните `same_rows = True`, если строк столько же, сколько заказов.

### starter
```python
import pandas as pd

```

### check
```python
import pandas as _pd
# include-check: ch02_table.py
# include-check: ch02_csv_replay.py
_orders = _pd.read_csv('orders_3m.csv', parse_dates=['datetime'])
_shops = _pd.read_csv('shops.csv')
_menu = _pd.read_csv('menu.csv')

def _check_join(actual, same_rows, orders, shops, menu, context):
    expected = orders.merge(shops, on='shop_id', how='left').merge(menu, on='drink', how='left')
    assert isinstance(actual, _pd.DataFrame), f'{context}: нужна таблица full.'
    assert len(actual) == len(orders), f'{context}: в full {len(actual)} строк, а заказов {len(orders)}. Левое соединение сохраняет заказ даже при отсутствии пары.'
    assert 'datetime' in actual and _pd.api.types.is_datetime64_any_dtype(actual['datetime']), 'datetime должен быть датой: parse_dates=["datetime"].'
    for column in expected.columns:
        assert column in actual, f'В full нет столбца {column}. Проверьте загрузку и соединение обеих таблиц.'
    _check_table(actual[expected.columns].set_index('order_id'), expected.set_index('order_id'), context)
    assert same_rows == True, 'same_rows должно быть True, если число строк сохранилось.'

_check_join(need('full', _pd.DataFrame), need('same_rows'), _orders, _shops, _menu, 'full')
_sample = _orders.iloc[:2].copy()
_sample.loc[_sample.index[0], 'shop_id'] = 'UNKNOWN-SHOP'
_sample.loc[_sample.index[-1], 'drink'] = 'неизвестный напиток'
_files = {'orders_3m.csv': _sample, 'shops.csv': _shops.iloc[::-1], 'menu.csv': _menu.iloc[::-1]}
_result = _replay_csv(_code, _files)
_check_join(_result.get('full'), _result.get('same_rows'), _sample, _shops, _menu, 'Проверка с отсутствующими ключами')
_files['orders_3m.csv'] = _orders.iloc[:2]
_duplicate_probe = """
try:
    exec(_submission)
except (ValueError, RuntimeError, AssertionError):
    _duplicate_rejected = True
else:
    _duplicate_rejected = False
"""
for _name, _key, _directory in [('shops.csv', 'shop_id', _shops), ('menu.csv', 'drink', _menu)]:
    _changed = {**_files, _name: _pd.concat([_directory, _directory.iloc[:1]], ignore_index=True)}
    _result = _replay_csv(_duplicate_probe, _changed, _submission=_code)
    assert _result['_duplicate_rejected'], f'В {_name} повторился ключ {_key}, а код продолжил расчёт. Проверьте уникальность ключа перед соединением или задайте validate="many_to_one".'
```

### hint
Уроки «Соединения: JOIN и ловушка дублей» и «Даты и время»: `pd.read_csv(..., parse_dates=["datetime"])`, затем два `merge` подряд.

### hint
`full = df.merge(shops, on="shop_id", how="left", validate="many_to_one").merge(menu, on="drink", how="left", validate="many_to_one")`; `same_rows = len(full) == len(df)`.

### solution
```python
import pandas as pd
orders = pd.read_csv("orders_3m.csv", parse_dates=["datetime"])
shops = pd.read_csv("shops.csv")
menu = pd.read_csv("menu.csv")
full = (orders.merge(shops, on="shop_id", how="left", validate="many_to_one")
              .merge(menu, on="drink", how="left", validate="many_to_one"))
same_rows = len(full) == len(orders)
```

### explain
Число строк сохранилось, а `validate="many_to_one"` отдельно проверил уникальность ключей в обоих справочниках. Совпадение числа строк не говорит, что для каждого заказа нашлась пара. Для проверки совпадений можно добавить `indicator=True` к каждому соединению по очереди.

## task: monthly | Шаг 2. KPI по месяцам | base

Гипотеза H1: выручка растёт каждый месяц. Соберите `monthly` — таблицу по месяцам (`dt.to_period("M")`) со столбцами `revenue`, `orders`, `avg_check` (округлите до 1 знака) и `clients` (разных гостей с картой). Сохраните `nov_vs_oct` — рост выручки ноября к октябрю в процентах с одним знаком.

### setup
```python
import pandas as _pd0
full = (_pd0.read_csv("orders_3m.csv", parse_dates=["datetime"])
          .merge(_pd0.read_csv("shops.csv"), on="shop_id", how="left", validate="many_to_one")
          .merge(_pd0.read_csv("menu.csv"), on="drink", how="left", validate="many_to_one"))
```

### starter
```python
import pandas as pd
# full уже собрана: заказы + справочник кофеен + меню, datetime — дата
full.head(3)
```

### check
```python
import pandas as _pd
_f = (_pd.read_csv("orders_3m.csv", parse_dates=["datetime"])
        .merge(_pd.read_csv("shops.csv"), on="shop_id").merge(_pd.read_csv("menu.csv"), on="drink"))
m = need('monthly', _pd.DataFrame)
assert list(m.columns) == ['revenue', 'orders', 'avg_check', 'clients'], f'Столбцы: {list(m.columns)}.'
g = _f.groupby(_f['datetime'].dt.to_period('M'))

_w = g.agg(revenue=('amount','sum'), orders=('order_id','count'), avg_check=('amount','mean'), clients=('client_id','nunique'))
_w['avg_check'] = _w['avg_check'].round(1)
try:
    _a = m.copy()
    _a.index = _pd.PeriodIndex(_a.index, freq='M')
except (ValueError, TypeError):
    assert False, 'Индекс monthly должен содержать календарные месяцы, например 2026-09.'
assert _a.index.is_unique and set(_a.index) == set(_w.index), 'Календарные ключи monthly не совпадают: нужны сентябрь, октябрь и ноябрь 2026.'
_a = _a.reindex(_w.index)
for _key in _w.index:
    for _col in _w.columns:
        assert close(_a.loc[_key, _col], _w.loc[_key, _col], 0.051), f'{_key}, {_col}: у вас {_a.loc[_key, _col]}, нужно {_w.loc[_key, _col]}. orders — число заказов, а не чашек.'
r = _w['revenue']
assert close(need('nov_vs_oct'), round((r.loc['2026-11'] - r.loc['2026-10']) / r.loc['2026-10'] * 100, 1)), 'Пересчитайте рост ноября относительно октября.'

```

### hint
Урок «Группировки: GROUP BY и HAVING» (agg с именами) и урок «Даты и время» (`to_period`): `full.groupby(full["datetime"].dt.to_period("M")).agg(...)`.

### hint
Разных гостей — `clients=("client_id", "nunique")`: пустые номера `nunique` не считает.

### hint
Выручка ноября и октября — `monthly["revenue"].iloc[2]` и `.iloc[1]`.

### solution
```python
import pandas as pd
monthly = full.groupby(full["datetime"].dt.to_period("M")).agg(
    revenue=("amount", "sum"),
    orders=("order_id", "count"),
    avg_check=("amount", "mean"),
    clients=("client_id", "nunique"),
)
monthly["avg_check"] = monthly["avg_check"].round(1)
r = monthly["revenue"]
nov_vs_oct = round((r.iloc[2] - r.iloc[1]) / r.iloc[1] * 100, 1)
monthly
```

### explain
Выручка: 220 тыс. в сентябре, 234 тыс. в октябре, 256 тыс. в ноябре; прирост +6.1 % и +9.6 % — оба больше нуля, **H1 подтвердилась**. Число активных карт почти не меняется (201–214), но состав гостей мог смениться. В сентябре активны A и B, в октябре B и C: число равно двум, а C появился впервые в наблюдаемом периоде. Добавьте анонимный заказ — и общее число людей по картам уже не восстановить. Поэтому рост выручки разлагается на заказы и чек, а привлечение новых людей эта таблица не устанавливает. Типичная ошибка — делить на ноябрь, а не на октябрь: база роста — прошлый период.

## task: shops | Шаг 3. Кофейни с учётом размера | base

Сначала прикиньте без кода: у кофейни А 10 мест и выручка 600 ₽, у Б — 30 мест и 900 ₽. Кто лидирует по рублям, а кто по рублям на место? Затем перейдите к осенней выгрузке.

Гипотеза H2: среди самых вместительных кофеен есть лидер по общей выручке. Для проверки гипотезы и сравнения точек разного размера нужны два расчёта:

- **вердикт H2** выносится по правилу из таблицы гипотез: пересекаются ли множества кофеен с максимальным числом мест и с максимальной выручкой. При ничьих учитывайте всех лидеров. Само правило вы примените в шаге 8, а здесь посчитайте `leader_by_revenue`;
- **выручка на место** `per_seat` — общая выручка всех каналов за осень, делённая на число мест. Дополнительный заказ с доставкой увеличит эту величину даже при пустом зале. Чтобы оценить загрузку зала, нужно знать, сколько времени места были заняты и сколько времени они были доступны.

Соберите `by_shop` — таблицу по кофейням (`shop_id` в индексе) со столбцами `city`, `revenue`, `seats`, `per_seat` (выручка на место, округлить до целого), отсортированную по `per_seat` по убыванию. В осенней выгрузке у каждого показателя один лидер. Сохраните два кода кофейни строками: `leader` — по выручке на место, `leader_by_revenue` — по общей выручке.

В блокноте сгруппируйте `by_shop` по `city`. В `by_shop` каждая кофейня с заказами учтена один раз, поэтому для каждого города можно отдельно сложить `revenue` и `seats`. Поделите выручку города на сумму мест и сравните лидеров по выручке и выручке на место. Отдельно отметьте точки из справочника без заказов.

### setup
```python
import pandas as _pd0
full = (_pd0.read_csv("orders_3m.csv", parse_dates=["datetime"])
          .merge(_pd0.read_csv("shops.csv"), on="shop_id", how="left", validate="many_to_one")
          .merge(_pd0.read_csv("menu.csv"), on="drink", how="left", validate="many_to_one"))
```

### starter
```python
import pandas as pd
# full уже собрана: заказы + справочник кофеен + меню, datetime — дата
full.head(3)
```

### check
```python
import pandas as _pd
_f = (_pd.read_csv("orders_3m.csv", parse_dates=["datetime"])
        .merge(_pd.read_csv("shops.csv"), on="shop_id").merge(_pd.read_csv("menu.csv"), on="drink"))
b = need('by_shop', _pd.DataFrame)
assert list(b.columns) == ['city', 'revenue', 'seats', 'per_seat'], f'Столбцы: {list(b.columns)}.'

g = _f.groupby('shop_id').agg(city=('city','first'), revenue=('amount','sum'), seats=('seats','first'))
g['per_seat'] = (g['revenue'] / g['seats']).round()
assert b.index.is_unique and set(b.index) == set(g.index), 'Проверьте множество shop_id.'
for _id in g.index:
    for _col in g.columns:
        _v = b.loc[_id, _col]; _want = g.loc[_id, _col]
        assert (_v == _want if _col == 'city' else close(_v, _want, 0.051)), f'{_id}, {_col}: неверное значение.'
assert b['per_seat'].is_monotonic_decreasing, 'Сортировка по per_seat должна быть по убыванию.'
assert need('leader') in set(g.index[g['per_seat'] == g['per_seat'].max()]), 'leader должен быть одним из лидеров по выручке на место.'
assert need('leader_by_revenue') in set(g.index[g['revenue'] == g['revenue'].max()]), 'leader_by_revenue должен быть одним из лидеров по выручке.'

```

### hint
Город и места у кофейни одни на все её заказы: в `agg` берите `("city", "first")` и `("seats", "first")`.

### hint
Затем `by_shop["per_seat"] = (by_shop["revenue"] / by_shop["seats"]).round()` и сортировка.

### solution
```python
import pandas as pd
by_shop = full.groupby("shop_id").agg(
    city=("city", "first"),
    revenue=("amount", "sum"),
    seats=("seats", "first"),
)
by_shop["per_seat"] = (by_shop["revenue"] / by_shop["seats"]).round()
by_shop = by_shop.sort_values("per_seat", ascending=False)
leader = by_shop.index[0]
leader_by_revenue = by_shop["revenue"].idxmax()
by_shop
```

### explain
Самая большая кофейня — KZN-1 (30 мест), а лидер и по выручке, и по выручке на место — PRM-1 (24 места, 7 757 ₽ на место): **H2 не подтвердилась**. Это опровергает наше узкое правило о совпадении лидеров, но не доказывает отсутствие связи размера и выручки по всем точкам; почему впереди PRM-1 (она старейшая в сети, открыта в 2021 году) — вопрос для новой гипотезы. На других данных лидеры по выручке и по выручке на место часто расходятся — поэтому считаем обе метрики, а какая важнее, зависит от вопроса бизнеса.

Среди городов с заказами по общей выручке впереди Казань (279 705 ₽), а по выручке на место — Пермь (261 540 ₽ / 40 мест = 6 538,5 ₽ на место). У Казани 48 мест и 5 827,2 ₽ на место. В показателе учтены все каналы продаж. В выгрузке нет заказов EKB-1, причину нужно уточнить по источнику.

## task: seasonal | Шаг 4. Сезонный напиток | base

Гипотеза H3: рост ноября дал сезонный напиток. Напиток появился в ноябре. Посчитайте `seasonal_share` — его долю в выручке ноября (в процентах, 1 знак) и `check_change` — изменение среднего чека ноября к октябрю в процентах (1 знак).

### setup
```python
import pandas as _pd0
full = (_pd0.read_csv("orders_3m.csv", parse_dates=["datetime"])
          .merge(_pd0.read_csv("shops.csv"), on="shop_id", how="left", validate="many_to_one")
          .merge(_pd0.read_csv("menu.csv"), on="drink", how="left", validate="many_to_one"))
```

### starter
```python
import pandas as pd
# full уже собрана: заказы + справочник кофеен + меню, datetime — дата
full.head(3)
```

### check
```python
import pandas as _pd
_f = (_pd.read_csv("orders_3m.csv", parse_dates=["datetime"])
        .merge(_pd.read_csv("shops.csv"), on="shop_id").merge(_pd.read_csv("menu.csv"), on="drink"))
nov = _f[_f['datetime'].dt.month == 11]; octo = _f[_f['datetime'].dt.month == 10]
assert close(need('seasonal_share'), round(nov[nov['drink'] == 'Сезонный']['amount'].sum() / nov['amount'].sum() * 100, 1)), f'seasonal_share = {need("seasonal_share")}. Посмотрите уникальные значения drink в ноябре и проверьте, что маска выбирает строки нужного напитка.'
assert close(need('check_change'), round((nov['amount'].mean() - octo['amount'].mean()) / octo['amount'].mean() * 100, 1)), f'check_change = {need("check_change")}.' 
```

### hint
Урок «Даты и время»: отберите ноябрь и октябрь по `dt.month`.

### hint
Если после фильтра получился пустой срез, посмотрите `nov["drink"].unique()` и сверьте название в маске. Доля — выручка напитка в ноябре, делённая на всю выручку ноября.

### solution
```python
import pandas as pd
nov = full[full["datetime"].dt.month == 11]
oct_ = full[full["datetime"].dt.month == 10]
seasonal_share = round(nov.loc[nov["drink"] == "Сезонный", "amount"].sum() / nov["amount"].sum() * 100, 1)
check_change = round((nov["amount"].mean() - oct_["amount"].mean()) / oct_["amount"].mean() * 100, 1)
```

### explain
Сезонный напиток — 15.6 % выручки ноября, средний чек вырос на 4 %. Новинка заметна, но часть её продаж могла «переехать» с других напитков: чтобы понять, сколько она добавила сверху, нужно смотреть, упали ли продажи остального меню. Вердикт по H3 — **не опровергнута, нужен эксперимент**: данные показывают совпадение во времени, но не причину.

## task: loyalty | Шаг 5. Гости с картой и без | base

Гипотеза H4: гости с картой тратят за заказ больше (порог — 5 %). Посчитайте `avg_card` и `avg_no_card` — средний чек заказов с картой лояльности и без (1 знак), и `diff_pct` — на сколько процентов чек с картой выше (или ниже) чека без карты, с одним знаком. Сохраните точность исходных расчётов для вердикта в шаге 8, а для показа округлите результаты до одного знака.

### setup
```python
import pandas as _pd0
full = (_pd0.read_csv("orders_3m.csv", parse_dates=["datetime"])
          .merge(_pd0.read_csv("shops.csv"), on="shop_id", how="left", validate="many_to_one")
          .merge(_pd0.read_csv("menu.csv"), on="drink", how="left", validate="many_to_one"))
```

### starter
```python
import pandas as pd
# full уже собрана: заказы + справочник кофеен + меню, datetime — дата
full.head(3)
```

### check
```python
import pandas as _pd
_f = (_pd.read_csv("orders_3m.csv", parse_dates=["datetime"])
        .merge(_pd.read_csv("shops.csv"), on="shop_id").merge(_pd.read_csv("menu.csv"), on="drink"))
c = _f['client_id'].notna()
a, b = round(_f.loc[c, 'amount'].mean(), 1), round(_f.loc[~c, 'amount'].mean(), 1)
assert close(need('avg_card'), a) and close(need('avg_no_card'), b), f'avg_card = {need("avg_card")}, avg_no_card = {need("avg_no_card")}, а нужно {a} и {b}.'
want = round((_f.loc[c, 'amount'].mean() - _f.loc[~c, 'amount'].mean()) / _f.loc[~c, 'amount'].mean() * 100, 1)
assert close(need('diff_pct'), want, 0.11), f'diff_pct = {need("diff_pct")}, а нужно около {want}.' 
```

### hint
Маска «с картой» — `full["client_id"].notna()`, без карты — `~маска` (урок «Выбор столбцов и строк: SELECT и WHERE»).

### hint
Средний чек каждой группы — `full.loc[маска, "amount"].mean()`.

### solution
```python
import pandas as pd
card = full["client_id"].notna()
avg_card = round(full.loc[card, "amount"].mean(), 1)
avg_no_card = round(full.loc[~card, "amount"].mean(), 1)
diff_pct = round((full.loc[card, "amount"].mean() - full.loc[~card, "amount"].mean()) / full.loc[~card, "amount"].mean() * 100, 1)
```

### explain
Чек с картой выше всего на 2.4 % — меньше порога 5 %, назначенного заранее: **H4 не подтвердилась**. Это описание заказов осенней базы, а не измеренный эффект выдачи карты. У групп могли различаться привычки ещё до получения карты. Порог не позволяет ни обещать рост чека от акции, ни утверждать, что акция бесполезна. В SQL-проекте используется другая база, где оба средних после округления близки к 334.1 ₽; результаты двух баз не смешиваем.

## task: heatmap | Шаг 6. Часы пик | plus

Гипотеза H5: пик нагрузки — утро выходных. Постройте сводную таблицу `load` — число заказов: строки — день недели (`dt.weekday`, 0 — понедельник), столбцы — час (`dt.hour`). Найдите `peak` — кортеж `(день недели, час)` с наибольшим числом заказов.

### setup
```python
import pandas as _pd0
full = (_pd0.read_csv("orders_3m.csv", parse_dates=["datetime"])
          .merge(_pd0.read_csv("shops.csv"), on="shop_id", how="left", validate="many_to_one")
          .merge(_pd0.read_csv("menu.csv"), on="drink", how="left", validate="many_to_one"))
```

### starter
```python
import pandas as pd
# full уже собрана: заказы + справочник кофеен + меню, datetime — дата
full.head(3)
```

### check
```python
import pandas as _pd
_f = (_pd.read_csv("orders_3m.csv", parse_dates=["datetime"])
        .merge(_pd.read_csv("shops.csv"), on="shop_id").merge(_pd.read_csv("menu.csv"), on="drink"))
p = _pd.pivot_table(_f, index=_f['datetime'].dt.weekday, columns=_f['datetime'].dt.hour, values='order_id', aggfunc='count')
l = need('load', _pd.DataFrame)
assert l.shape == p.shape, f'Размер load {l.shape}, а нужно {p.shape}: 7 дней × часы работы.'

assert l.index.is_unique and l.columns.is_unique, 'Ключи дней и часов не должны повторяться.'
assert set(l.index) == set(p.index) and set(l.columns) == set(p.columns), 'Проверьте ключи: день недели и час.'
_a = l.reindex(index=p.index, columns=p.columns).fillna(0)
_w = p.fillna(0)
assert (_a == _w).all().all(), 'load: неверное число заказов в ячейке «день × час»; считайте order_id, а не qty.'
s = p.stack()
assert tuple(int(x) for x in need('peak')) in set(s.index[s == s.max()]), 'peak должен указывать клетку с максимальным числом заказов.'

```

### hint
Нужна сводная таблица «день недели × час» со счётом заказов — как в уроке «Сводные таблицы: широкий и длинный формат». День недели и час берутся из даты через `.dt`. Пик — ячейка с наибольшим значением.

### hint
`pd.pivot_table(full, index=full["datetime"].dt.weekday, columns=full["datetime"].dt.hour, values="order_id", aggfunc="count")`. Затем `load.stack()` превращает таблицу в Series с парой (строка, столбец) в индексе — и `idxmax()` даст ту самую пару.

### hint
```python
load = pd.pivot_table(full, index=..., columns=..., values="order_id", aggfunc="count")
peak = load.stack().idxmax()
peak
```
Если увидите `(np.int32(5), np.int32(9))` — всё верно: это просто числа 5 и 9 в формате numpy, библиотеки, на которой построен pandas.

### solution
```python
import pandas as pd
load = pd.pivot_table(full, index=full["datetime"].dt.weekday, columns=full["datetime"].dt.hour,
                      values="order_id", aggfunc="count")
peak = load.stack().idxmax()
load
```

### explain
Пик — суббота в 9 утра: 56 заказов за осень в одну и ту же «клетку», **H5 подтвердилась**. Вывод `(np.int32(5), np.int32(9))` пугаться не стоит: pandas хранит числа в формате numpy, и `np.int32(5)` — это обычная пятёрка. В сравнениях (`peak[0] in (5, 6)`) она ведёт себя как число, а `int(peak[0])` превратит её в привычный вид. Это 56 заказов всей сети за 13 суббот, а не нагрузка одной точки за одну смену. Для тюменского управляющего сначала отберите TMN-1 и посчитайте её распределение: сетевой максимум может отличаться от местного. Для числа сотрудников понадобятся текущая очередь, состав смены и производительность бариста.

## task: margin | Шаг 7. Маржа по категориям | plus

Гипотеза H6: «не кофе» выгоднее кофе по марже (порог — 3 процентных пункта). Одна строка заказа содержит `qty` чашек одного напитка указанного размера. `amount` — выручка всей строки, `cost_s` — себестоимость одной чашки размера S. Коэффициенты размеров S, M и L равны 1, 1,25 и 1,5. Две чашки M при `cost_s = 50` стоят сети 2 × 1,25 × 50 = 125 ₽. Как изменятся затраты для трёх чашек L, если `cost_s = 40`? Посчитайте `margin` — Series «категория → маржа в процентах» (`(выручка − себестоимость) / выручка × 100`, 1 знак).

### setup
```python
import pandas as _pd0
full = (_pd0.read_csv("orders_3m.csv", parse_dates=["datetime"])
          .merge(_pd0.read_csv("shops.csv"), on="shop_id", how="left", validate="many_to_one")
          .merge(_pd0.read_csv("menu.csv"), on="drink", how="left", validate="many_to_one"))
```

### starter
```python
import pandas as pd
# full уже собрана: заказы + справочник кофеен + меню, datetime — дата
SIZE_K = {"S": 1.0, "M": 1.25, "L": 1.5}
full.head(3)
```

### check
```python
import pandas as _pd
_f = (_pd.read_csv("orders_3m.csv", parse_dates=["datetime"])
        .merge(_pd.read_csv("shops.csv"), on="shop_id").merge(_pd.read_csv("menu.csv"), on="drink"))
_f['cost'] = _f['cost_s'] * _f['size'].map({'S': 1.0, 'M': 1.25, 'L': 1.5}) * _f['qty']
g = _f.groupby('category')[['amount', 'cost']].sum()
want = ((g['amount'] - g['cost']) / g['amount'] * 100).round(1)
m = need('margin')
assert {k: round(float(v), 1) for k, v in dict(m).items()} == want.to_dict(), f'margin = {dict(m)}, а нужно {want.to_dict()}.' 
```

### hint
Урок «Соединения: JOIN и ловушка дублей», задача про маржу: сначала столбец `cost`, потом суммы двух столбцов по категориям.

### hint
`full["cost"] = full["cost_s"] * full["size"].map({"S": 1, "M": 1.25, "L": 1.5}) * full["qty"]`; затем `g = full.groupby("category")[["amount", "cost"]].sum()`.

### solution
```python
import pandas as pd
SIZE_K = {"S": 1.0, "M": 1.25, "L": 1.5}
full["cost"] = full["cost_s"] * full["size"].map(SIZE_K) * full["qty"]
g = full.groupby("category")[["amount", "cost"]].sum()
margin = ((g["amount"] - g["cost"]) / g["amount"] * 100).round(1)
margin
```

### explain
Маржа у категорий почти одинаковая: кофе — 75.9 %, не кофе — 77.3 %, разница по неокруглённым значениям — около 1.35 п. п. (77.29 − 75.94), меньше порога в 3 п. п.: **H6 не подтвердилась**. H6 проверяла разницу в доле маржи на рубль выручки. Чтобы оценить акцию, посчитайте маржу в рублях с каждой дополнительной чашки, оцените дополнительный объём продаж и вычтите расходы на продвижение.

## task: verdicts | Шаг 8. Таблица вердиктов | plus

Соберите итог проекта — словарь `verdicts` с ключами `"H1"`, `"H2"`, `"H4"`, `"H5"`, `"H6"` и значениями `"подтвердилась"` или `"не подтвердилась"`. Вердикт выносите **правилом из таблицы гипотез**, а не вписывайте руками:

- H1 — оба прироста выручки месяц к месяцу больше 0;
- H2 — множества кофеен с максимальным числом мест (`seats`) и максимальной выручкой пересекаются; при ничьих не выбирайте только первую строку;
- H4 — средний чек с картой выше чека без карты не меньше чем на 5 %;
- H5 — пиковая клетка «день недели × час» приходится на субботу или воскресенье (`weekday` 5 или 6) и час меньше 12;
- H6 — маржа «не кофе» выше маржи кофе на 3 процентных пункта и больше.

Сравнивайте с порогами H4 и H6 неокруглённые средние чеки, маржи и полученные из них разницы. Округляйте результаты только перед показом в отчёте.

H3 в словарь не входит: её вердикт — «нужен эксперимент».

Проверка повторит расчёт с изменёнными суммами и часами заказов. Для H2 она проверит ничью и по вместимости, и по выручке. Если у А и Б по 30 мест, а по выручке лидирует Б, H2 подтверждается при любом порядке строк. Для H4 и H6 проверка включает значения чуть ниже порога.

### setup
```python
import pandas as _pd0
full = (_pd0.read_csv("orders_3m.csv", parse_dates=["datetime"])
          .merge(_pd0.read_csv("shops.csv"), on="shop_id", how="left", validate="many_to_one")
          .merge(_pd0.read_csv("menu.csv"), on="drink", how="left", validate="many_to_one"))
```

### starter
```python
import pandas as pd
# full уже собрана: заказы + справочник кофеен + меню, datetime — дата
SIZE_K = {"S": 1.0, "M": 1.25, "L": 1.5}

def verdict(ok):
    return "подтвердилась" if ok else "не подтвердилась"

verdicts = {}
verdicts
```

### check
```python
import pandas as _pd
# include-check: ch02_csv_replay.py
_orders = _pd.read_csv("orders_3m.csv", parse_dates=["datetime"])
_shops = _pd.read_csv("shops.csv")
_menu = _pd.read_csv("menu.csv")

def _expected_verdicts(f):
    month_revenue = f.groupby(f['datetime'].dt.to_period('M'))['amount'].sum()
    by_shop = f.groupby('shop_id').agg(revenue=('amount', 'sum'), seats=('seats', 'first'))
    shop_leads = by_shop.eq(by_shop.max()).all(axis=1).any()
    avg_check = f.groupby(f['client_id'].notna())['amount'].mean()
    day, hour = f.groupby([f['datetime'].dt.weekday, f['datetime'].dt.hour]).size().idxmax()
    cost = f['cost_s'] * f['size'].map({'S': 1.0, 'M': 1.25, 'L': 1.5}) * f['qty']
    by_category = f.assign(cost=cost).groupby('category')[['amount', 'cost']].sum()
    margin_pct = (1 - by_category['cost'] / by_category['amount']) * 100
    passed = {
        'H1': (month_revenue.diff().dropna() > 0).all(),
        'H2': shop_leads,
        'H4': avg_check.loc[True] >= 1.05 * avg_check.loc[False],
        'H5': day in (5, 6) and hour < 12,
        'H6': margin_pct['не кофе'] - margin_pct['кофе'] >= 3,
    }
    return {key: 'подтвердилась' if ok else 'не подтвердилась' for key, ok in passed.items()}

def _check_verdicts(actual, expected, context=''):
    assert isinstance(actual, dict) and actual.keys() == expected.keys(), f'{context}В verdicts нужны пять ключей H1, H2, H4, H5, H6.'
    for key, value in expected.items():
        detail = ' Проверьте всех лидеров при ничьей по вместимости или по выручке.' if key == 'H2' else ' Пересчитайте метрику по текущим заказам и примените правило.'
        assert actual[key] == value, f'{context}{key}: у вас «{actual[key]}», а по правилу «{value}».{detail}'

_check_verdicts(need('verdicts', dict), _expected_verdicts(_orders.merge(_shops, on='shop_id').merge(_menu, on='drink')))
_sample = _orders.iloc[:6].copy()
_sample['datetime'] = _pd.to_datetime(['2026-09-07 14:00', '2026-09-12 08:00', '2026-10-05 14:10',
                                      '2026-10-10 09:00', '2026-11-02 14:30', '2026-11-03 15:00'])
_sample['shop_id'] = ['PRM-1', 'KZN-1'] * 3
_sample['drink'] = ['Чай', 'Латте'] * 3
_sample['amount'] = [380, 300, 340, 270, 240, 240]
_sample['client_id'] = ['C1000', None] * 3
_sample['qty'] = [4, 2, 1, 1, 1, 1]
_sample['size'] = ['M', 'L', 'M', 'S', 'S', 'L']
_sample = _sample.iloc[[1, 0, 2, 3, 4, 5]].copy()
_shops.loc[_shops['shop_id'] == 'PRM-1', 'seats'] = _shops['seats'].max()
_revenue_tie = _sample.copy()
_revenue_tie.loc[_revenue_tie.index[-1], 'amount'] = 390
_seats_differ = _shops.copy()
_seats_differ.loc[_seats_differ['shop_id'] == 'KZN-1', 'seats'] = 25
_november_dip = _sample.assign(amount=[250, 300, 350, 300, 301, 299])  # 550 → 650 → 600
_card_boundary = _sample.assign(amount=[307, 322, 323, 307, 323, 308])  # 4,989 %
_margin_boundary = _sample.assign(amount=[300, 117, 117, 270, 117, 240])  # 2,968 п. п.
for _sales, _directory, _context in [
    (_sample, _shops, 'На выгрузке с ничьей по вместимости. '),
    (_revenue_tie, _seats_differ, 'На выгрузке с ничьей по выручке. '),
    (_november_dip, _shops, 'На выгрузке со снижением после октября. '),
    (_card_boundary, _shops, 'На выгрузке с разницей чеков около порога. '),
    (_margin_boundary, _shops, 'На выгрузке с разницей марж около порога. '),
]:
    _changed = _sales.merge(_directory, on='shop_id', how='left').merge(_menu, on='drink', how='left')
    _result = _replay_csv(_code, {'orders_3m.csv': _sales, 'shops.csv': _directory, 'menu.csv': _menu}, full=_changed.copy())
    _check_verdicts(_result.get('verdicts'), _expected_verdicts(_changed), _context)
```

### hint
Каждый вердикт — одна строка вида `verdicts["H4"] = verdict(условие)`, где условие — сравнение метрики с порогом. Метрики вы уже считали на шагах 2–7.

### hint
H1: `full.groupby(full["datetime"].dt.to_period("M"))["amount"].sum().pct_change().dropna()` — затем `(… > 0).all()`. H2: отберите все индексы со значением, равным максимуму, по `seats` и по выручке; пересечение двух множеств должно быть непустым.

### hint
H5: `peak = load.stack().idxmax()` из шага 6, условие `peak[0] in (5, 6) and peak[1] < 12`. H6: маржа по категориям из шага 7 без `round`, условие `margin["не кофе"] - margin["кофе"] >= 3`.

### solution
```python
import pandas as pd
SIZE_K = {"S": 1.0, "M": 1.25, "L": 1.5}

def verdict(ok):
    return "подтвердилась" if ok else "не подтвердилась"

verdicts = {}

# H1: каждый месяц выручка выше предыдущего
growth = full.groupby(full["datetime"].dt.to_period("M"))["amount"].sum().pct_change().dropna()
verdicts["H1"] = verdict((growth > 0).all())

# H2: самая большая кофейня — лидер по выручке
shops = full.groupby("shop_id").agg(revenue=("amount", "sum"), seats=("seats", "first"))
verdicts["H2"] = verdict(bool(set(shops.index[shops["seats"] == shops["seats"].max()]) & set(shops.index[shops["revenue"] == shops["revenue"].max()])))

# H4: чек с картой выше минимум на 5 %
card = full["client_id"].notna()
diff_pct = (full.loc[card, "amount"].mean() / full.loc[~card, "amount"].mean() - 1) * 100
verdicts["H4"] = verdict(diff_pct >= 5)

# H5: пик — суббота или воскресенье до полудня
load = pd.pivot_table(full, index=full["datetime"].dt.weekday, columns=full["datetime"].dt.hour,
                      values="order_id", aggfunc="count")
peak = load.stack().idxmax()
verdicts["H5"] = verdict(peak[0] in (5, 6) and peak[1] < 12)

# H6: маржа «не кофе» выше на 3 п. п. и больше
full["cost"] = full["cost_s"] * full["size"].map(SIZE_K) * full["qty"]
g = full.groupby("category")[["amount", "cost"]].sum()
margin = (g["amount"] - g["cost"]) / g["amount"] * 100
verdicts["H6"] = verdict(margin["не кофе"] - margin["кофе"] >= 3)

verdicts
```

### explain
Из шести гипотез для пяти в данных хватило сведений. Для H3 нужен эксперимент: по этим наблюдениям нельзя отделить эффект сезонного напитка от других причин роста ноября. Подтвердились две гипотезы: сеть растёт (H1) и пик приходится на субботнее утро (H5). Три не подтвердились: среди самых вместительных точек нет лидера по выручке (H2), наблюдаемая разница чеков меньше 5 % (H4), отрыв «не кофе» по доле маржи меньше 3 п. п. (H6). Для отчёта это не «плохие новости», а ответы: сетевой пик найден, но расписание точки требует её нагрузки и производительности; решение об акции требует данных о её дополнительном результате. Функция `verdict` делает правило явным: поменяли порог — вердикт пересчитался сам. Типичная ошибка — сравнивать округлённые цифры: 77.3 − 75.9 = 1.4, а настоящая разница — 1.35. Здесь вердикт от этого не меняется, но при значениях у самого порога округление его переворачивает.

## task: summary | Шаг 9. Сводка-функция | star

Напишите `summary(full)` — функцию, которая возвращает словарь с ключами `revenue` (вся выручка), `orders`, `avg_check` (1 знак), `best_city` (город с наибольшей выручкой), `top_drink` (самый частый напиток) и `growth_pct` (рост выручки последнего месяца к предпоследнему, %, 1 знак). Функцию проверят по всей сети и по одному городу. В обоих срезах есть заказы за все три месяца.

### setup
```python
import pandas as _pd0
full = (_pd0.read_csv("orders_3m.csv", parse_dates=["datetime"])
          .merge(_pd0.read_csv("shops.csv"), on="shop_id", how="left", validate="many_to_one")
          .merge(_pd0.read_csv("menu.csv"), on="drink", how="left", validate="many_to_one"))
```

### starter
```python
import pandas as pd

def summary(full):
    ...

summary(full)
```

### check
```python
import pandas as _pd
_f = (_pd.read_csv("orders_3m.csv", parse_dates=["datetime"])
        .merge(_pd.read_csv("shops.csv"), on="shop_id").merge(_pd.read_csv("menu.csv"), on="drink"))
def _w(f):
    m = f.groupby(f['datetime'].dt.to_period('M'))['amount'].sum()
    return {'revenue': int(f['amount'].sum()), 'orders': len(f), 'avg_check': round(f['amount'].mean(), 1),
            'best_city': f.groupby('city')['amount'].sum().idxmax(), 'top_drink': f['drink'].value_counts().idxmax(),
            'growth_pct': round((m.iloc[-1] - m.iloc[-2]) / m.iloc[-2] * 100, 1)}
fn = need('summary')
for part, name in ((_f, 'вся сеть'), (_f[_f['city'] == 'Казань'], 'только Казань')):
    got = fn(part.copy())
    assert got is not None, 'Функция ничего не возвращает.'
    got = {k: (v if isinstance(v, str) else round(float(v), 1)) for k, v in got.items()}
    want = {k: (v if isinstance(v, str) else round(float(v), 1)) for k, v in _w(part).items()}
    assert got == want, f'Для «{name}» summary = {got}, а нужно {want}.' 
```

### hint
Каждое значение — одна строка из прошлых шагов, только вместо `full` используйте параметр функции.

### hint
Последний и предпоследний месяц — `.iloc[-1]` и `.iloc[-2]` у помесячной выручки.

### solution
```python
import pandas as pd

def summary(full):
    monthly = full.groupby(full["datetime"].dt.to_period("M"))["amount"].sum()
    return {
        "revenue": full["amount"].sum(),
        "orders": len(full),
        "avg_check": round(full["amount"].mean(), 1),
        "best_city": full.groupby("city")["amount"].sum().idxmax(),
        "top_drink": full["drink"].value_counts().idxmax(),
        "growth_pct": round((monthly.iloc[-1] - monthly.iloc[-2]) / monthly.iloc[-2] * 100, 1),
    }

summary(full)
```

### explain
Перенесите расчёты в шаблон и сдайте блокнот по инструкции выше. Сохраните блокнот и README, затем [воспроизведите отчёт по README в чистой папке](10b-git-github.html#воспроизведите-отчёт-по-readme). Если хотите показать проект в портфолио, после чистого запуска опубликуйте его на GitHub. Сравните расчёты с мини-проектом главы 1 и отметьте, какие операции теперь выполняет pandas. В следующей главе вы будете готовить данные к таким расчётам.
