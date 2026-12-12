---
title: "Проект: кто наши гости"
lead: "Финал главы. Маркетинг хочет понять гостей программы лояльности: сколько их на самом деле, кто они по возрасту и городу, откуда о нас узнают и кто приносит выручку. Данные — грязные анкеты из старой CRM и заказы за осень."
files: [clients_raw.csv, orders_3m.csv, shops.csv]
recap:
  - "Сначала очистка и журнал: сколько строк было, сколько осталось и почему."
  - "После очистки — отчёт о качестве: по каким полям выводы строятся не по всем гостям."
  - "Соединяя таблицы, проверяйте обе стороны: карты из анкет без заказов за период и указанные в заказах номера, которых нет в CRM. Заказы с пустым номером учитывайте отдельно."
  - "Средние по группам показывайте вместе с размером группы."
  - "Повторный запуск блокнота пересчитывает отчёт от сырых данных."
  - "Проект сдают блокнотом по шаблону: очистка функцией с журналом и контрактом, раздел «Качество данных» с тикетами для владельца CRM, вывод после каждого раздела, Restart & Run All и `check_notebook.py`."
---

## Задача

> Нам нужно понять, кто наши гости. Сколько живых участников в программе лояльности, какого они возраста, из каких городов, откуда узнают о нас и кто из них приносит деньги. Анкеты выгрузили из старой CRM — там, говорят, бардак. Заказы — за сентябрь–ноябрь.

В учебной выгрузке одна запись CRM — версия анкеты карты. Заказы за сентябрь–ноябрь 2026 года связываются с картой по `client_id`, а с кофейней по `shop_id`. Телефон может встречаться у нескольких карт. Поэтому число очищенных анкет в этом отчёте — число карт. Файлы проекта — `clients_raw.csv`, `orders_3m.csv` и `shops.csv`.

## План

1. Очистить анкеты и записать журнал потерь.
2. Оценить качество: где после очистки пропуски.
3. Портрет: возраст и города.
4. Соединить анкеты с заказами: кто активен, сколько заказов и выручки приходится на каждый тип сопоставления.
5. Источники: сколько гостей и денег приносит каждый.
6. Возраст и деньги: кто из активных гостей тратит больше.
7. Проверка между таблицами: в своём ли городе заказывают гости.
8. Отчёт одной функцией (углубление).

Для сдачи подготовьте блокнот с очисткой, журналом, проверками ключей и диапазонов, качеством данных, таблицами шагов 3–7 и выводами. В шаге 8 можно дополнительно собрать основные показатели в функцию `report(raw, orders)`.

::: figure project-guests
Поток данных проекта: из каких файлов какие таблицы получаются и какой шаг на какой таблице строится.
:::

::: quiz
Нужна средняя выручка за осень на одну зарегистрированную карту в каждом возрастном сегменте. Заказы уже свернули до одной строки на карту. Какое соединение сразу даст по одной строке на каждую карту из анкет, включая карты без покупок?

- [x] Анкеты слева, суммы заказов справа, `how="left"`
  > После соединения у карты без покупок сумма пока пустая. Если кассовая выгрузка полна за осень, поставьте этой карте 0 ₽. Она войдёт в знаменатель среднего.
- [ ] Анкеты и суммы заказов, `how="inner"`
  > Останутся только карты с заказами. Получится среднее на активную карту.
- [ ] Анкеты и суммы заказов, `how="outer"`
  > В таблицу попадут и номера из заказов, для которых нет анкеты. Им нельзя назначить возрастной сегмент по данным CRM.
- [ ] Суммы заказов слева, анкеты справа, `how="left"`
  > Левая таблица задаст состав строк. Зарегистрированные карты без покупок в него не войдут.
:::

## Разберём вместе: две стороны соединения

Шаг 4 — самый коварный, поэтому разберём его на игрушке. Три анкеты: C1, C2, C3. Четыре заказа: два от C1, один от C4, один без карты.

| заказ | client_id | сумма |
|---|---|---|
| 1 | C1 | 300 |
| 2 | C1 | 250 |
| 3 | C4 | 400 |
| 4 | — | 200 |

1. **Сколько заказов у каждой анкеты** (анкеты слева, `how="left"`): C1 — 2 заказа на 550 ₽, C2 и C3 — по 0. По C2 и C3 в эту выгрузку не попало покупок с картой. Гость мог что-то купить без карты.
2. **Заказы без анкеты** — заказ 3 от C4. Такой карты в анкетах нет. Это уже повод искать ошибку: опечатка в номере, анкета потерялась при выгрузке или удалена при очистке дублей.
3. **Заказ без карты** (заказ 4) — в заказе не указан номер карты. По кассовому файлу причину установить нельзя. В анализ «кто наши гости» он не входит, но в выручку сети — входит.

::: figure join-two-sides
Три анкеты и четыре заказа. Анкеты без заказов — нормально, заказ с несуществующей картой — повод искать ошибку, заказ без карты — не ошибка, но и не про гостей.
:::

Сверьте число заказов и выручку по трём случаям: 2 + 1 + 1 = 4 заказа и 550 + 400 + 200 = 1 150 ₽. На зарегистрированную карту приходится 550 / 3 ≈ 183,33 ₽ за период. Если взять только зарегистрированные карты с заказами, получится 550 / 1 = 550 ₽.

У совпавшего ключа проверьте ещё и даты. У карты может быть несколько версий анкеты. Сначала возьмите самую раннюю `signup_date` из сырых строк по нормализованному номеру карты, затем сравните с календарной датой покупки. В осенней выгрузке 30 заказов на 11 168 ₽ у 10 карт сделаны раньше этой даты. Оставьте их в отчёте о продажах и запишите наблюдение в журнал качества. Прежде чем считать время «от регистрации до покупки», уточните у владельца CRM, означает ли поле первую регистрацию, дату записи очередной версии или дату переноса. Для проверки нужна история регистрации карт.

::: warn Типичные ошибки проекта
- **Средние по маленьким группам.** «Гости из Москвы тратят больше всех» по 8 анкетам — не вывод; рядом со средним — размер группы.
- **Внутреннее соединение без проверки.** `merge` по умолчанию `how="inner"` молча выбрасывает обе «сироты».
- **Разный формат ключа.** В осеннем файле номера карт уже приведены к одному виду. Перед расчётом на новой кассовой выгрузке проверьте регистр и внешние пробелы. Иначе « c1012» пропустит анкету «C1012».
- **Отчёт без журнала.** Директор спросит, как из 307 строк получилось 293 карты. Журнал покажет, какие строки исключили на каждом шаге.
:::

## Сдайте проект блокнотом

В браузере каждый шаг начинается с подготовленных таблиц. В Jupyter их создаёте вы: загрузите три файла и передайте результаты очистки в расчёты. Получатель должен суметь перезапустить блокнот на следующей выгрузке.

1. **Скачайте шаблон** [ch03-project-template.ipynb](../notebooks/ch03-project-template.ipynb) в папку проекта из урока про uv и положите рядом папку `data/` с тремя файлами: `clients_raw.csv`, `orders_3m.csv`, `shops.csv`. Переименуйте шаблон, например, в `guests.ipynb`.
2. **Выполните первую ячейку.** Сверьте напечатанный путь `DATA`. В разделе «Данные» загрузите три файла и сравните названия полей со словарём данных. Сохранённые выводы ячеек становятся частью файла. Для передачи достаточно названий столбцов, размеров таблиц и сводных чисел.
3. **Раздел «2. Данные»** — загрузка трёх файлов и осмотр по чек-листу из урока «Первый осмотр: что не так с данными»: размер и типы, пропуски, варианты написания, дубли. Сырые файлы не меняйте.
4. **Раздел «3. Предобработка»** — перенесите функцию очистки из предыдущего урока и добавьте журнал и контракт. Очищенные анкеты сохраните в `private/clients_clean.csv`. Выведите числа из текущего запуска: сколько строк поступило, сколько осталось после каждого шага и чему равны разности. Проверьте равенство «вход − полные копии − прежние версии = выход».
5. **Раздел «3.1. Качество данных»** — отдельный `## 3.1. Качество данных` сразу после предобработки: что после очистки осталось неизвестным (шаг 2) и какие проблемы надо исправлять в самой CRM. Для каждой проблемы запишите поле, правило, число строк и способ повторить поиск. Владельцу CRM передайте отдельный внутренний тикет с примерами ключей, чтобы он нашёл записи. В публичном блокноте оставьте только сводку и правило поиска.
6. **Раздел «4. Анализ»** — шаги 3–7, по своему `##` на каждый. После каждого — вывод с цифрами и размером групп. В шаге 4 покажите число заказов и сумму выручки по трём группам (с анкетой, с неизвестным номером карты, без номера) и сверьте их с исходной кассой. В шаге 7 запишите, у скольких заказов города совпали, сколько заказов удалось сравнить и сколько осталось без сравнения.
7. **Раздел «5. Выводы и рекомендации»** — краткая сводка результатов шагов 1–7 и три части: что сделали, что нашли, что предлагаем маркетингу и владельцу CRM. Все пометки ✎ замените своим текстом.
8. **Самопроверка.** **Kernel → Restart Kernel and Run All Cells**, затем сохраните блокнот вместе с выводами. Скрипт выполняет проверку в новом ядре, а результаты этого запуска в ваш файл не записывает. Скачайте [check_notebook.py](../notebooks/check_notebook.py) рядом с блокнотом:

   ```sh
   uv run python check_notebook.py guests.ipynb
   ```

   Исправьте всё, что скрипт нашёл, и запустите снова — до чистого результата. Сверка чисел с эталонами шагов — по желанию, команда в блоке «Для любопытных» ниже.

При проверке качества на новой CRM столбец `bonus` может сразу прочитаться как числовой. Для поиска неверных исходных бонусов приведите столбец к строкам через `astype(str)` перед `.str.replace`, затем примените `pd.to_numeric` и проверьте границы.

Если добавите расчёт за другой период (например, за ноябрь), допишите вывод под результатами. Сравните доли активных карт, укажите знаменатель и объясните, почему при той же CRM число карт остаётся прежним.

Для сдачи достаточно локальной папки с данными и блокнотом с сохранёнными выводами. Если захотите опубликовать работу, включите в репозиторий блокнот со сводными числами, добавьте `data/` и `private/` в `.gitignore` и опишите в README, откуда взять учебные файлы.

Для самостоятельной сдачи поставьте три флажка в панели [«Готовность отчёта»](#project-review). Отметьте готовность блокнота, чистый запуск и сверку чисел. Отзыв коллеги по желанию.

::: deep Сверка чисел с эталонами шагов
Если переменные в блокноте названы как в шагах ниже (`clients`, `guests`, `home_pct`…), скрипт может сверить ваши числа с эталонами курса:

```sh
uv run python check_notebook.py guests.ipynb --project ch03/09-project --course ПАПКА_КУРСА
```

`ПАПКА_КУРСА` — путь к распакованному архиву курса. Если блокнот лежит внутри папки курса, `--course` можно не писать. Скрипт проверит шаг 8, если вы добавили функцию `report`.

Для шага 1 скрипт может подтвердить значения и попросить проверить печать. Откройте сохранённый блокнот и найдите журнал очистки. Читатель должен видеть, сколько строк пришло, сколько полных копий и прежних версий вы убрали и сколько карт осталось. Сверьте эти четыре числа: вход − полные копии − прежние версии = выход.
:::

::: note Сделайте в своём блокноте
1. [Начните с шага 1](#task-clean) и пройдите обязательные шаги 1–7 в браузере. Шаг 8 со звёздочкой — по желанию: упаковка отчёта в одну функцию.
2. Перенесите решения в шаблон: очистка — функцией, журнал и контракт — в предобработку, тикеты — в «3.1. Качество данных».
3. Restart & Run All, затем `check_notebook.py` — до чистого результата.
4. Для проверки повторяемости замените только `CLIENTS_FILE` в первой ячейке. Подайте новую выгрузку и перезапустите блокнот. Если в ней появилась карта без заказов, число карт и доля активных изменятся. Прочитайте рядом с таблицей и текст вывода. Числа в обычном Markdown сами не пересчитываются. Вставляйте текущие числа из переменных (например, через `display(Markdown(f"..."))`) или подписывайте, к какой выгрузке относится написанный вручную вывод. Перед передачей нового отчёта сверьте все текстовые выводы с текущими таблицами.
5. Оставьте [пробу с заказом маркетплейса](#после-проекта) до окончания проекта и самопроверки блокнота.
:::

Начиная со второго шага, перед задачей курс сам готовит очищенные анкеты `clients` и заказы `orders` (с датой в `datetime`), а с пятого — и таблицу `guests` с заказами и выручкой гостя. Ошибка на одном шаге не мешает следующим.

::: tip
Это повторение всей главы. В подсказках указано, на какой урок опирается шаг. Если что-то забылось — шпаргалка в шапке и поиск (<kbd class="mod">Ctrl</kbd>+<kbd>K</kbd>).
:::

## После проекта

Если вы ещё собираете отчёт, [начните с шага 1](#task-clean). Вернитесь сюда после самопроверки блокнота.

Магазин прислал [выгрузку маркетплейса](../data/marketplace_events.csv). В ней один заказ `M-051` с двумя позициями и частичным возвратом. `event_id` — ключ события. В `amount_rub` покупки записаны со знаком плюс (300 и 500 ₽), возврат — со знаком минус (−100 ₽).

Для исходного файла и двух следующих вариантов запишите число заказов, сумму возвратов как положительную величину и выручку после возвратов. Объясните, почему при каждом изменении итог изменился или сохранился.

1. Повторите в выгрузке строку возврата `E-003` без изменений.
2. Оставьте повтор в файле и добавьте второй частичный возврат той же позиции на 100 ₽ с новым `event_id` `E-004`.

<details>
<summary>Проверить после своей попытки</summary>

| Выгрузка | Заказы | Сумма возвратов | Выручка после возвратов |
|---|---:|---:|---:|
| Исходная | 1 | 100 ₽ | 700 ₽ |
| С копией возврата | 1 | 100 ₽ | 700 ₽ |
| Со вторым возвратом | 1 | 200 ₽ | 600 ₽ |

Проверьте своё объяснение. Две позиции относятся к одному `order_id`. Повтор `E-003` представляет то же событие. `E-004` — другое событие, даже при совпадении позиции и суммы. Оно увеличивает сумму возвратов и уменьшает выручку на 100 ₽.

</details>

## Практика

## task: clean | Шаг 1. Очистка анкет | base

Перенесите свою `clean_clients(raw)` из урока «Очистка целиком: функция и проверки». Если нужен повтор, допишите её с помощью заготовки. Результат — `clients`. Соберите `log` — словарь с тремя числами:

- `"выгрузка"` — строк в сыром файле;
- `"без полных дублей"` — после удаления полных копий;
- `"анкет"` — строк в `clients`.

Сверьте потери по разностям: первая разность — полные копии, вторая — прежние версии. Проверьте, что в `clients` одна строка на карту.

### setup
```python
import pandas as _pd0
def _ref_clean(raw):
    syn = {'соц. сети': 'соцсети', 'от друзей': 'друзья', 'проходил мимо': 'мимо', '2гис': 'карты', 'яндекс карты': 'карты'}
    d = raw.drop_duplicates().copy()
    d['client_id'] = d['client_id'].str.strip().str.upper()
    d['name'] = d['name'].str.strip().str.capitalize()
    d['gender'] = d['gender'].str.strip().str.lower().map({'м': 'М', 'муж': 'М', 'ж': 'Ж', 'жен': 'Ж'})
    b = _pd0.to_datetime(d['birth_date'], format='%Y-%m-%d', errors='coerce').fillna(
        _pd0.to_datetime(d['birth_date'], format='%d.%m.%Y', errors='coerce'))
    d['birth_date'] = b.where((2026 - b.dt.year - (b.dt.strftime('%m%d') > '1201')).between(14, 100))
    d['city'] = (d['city'].str.strip().str.lower().str.removeprefix('г.').str.strip()
                 .replace({'екб': 'екатеринбург'}).str.capitalize())
    d['phone'] = d['phone'].str.replace(r'\D', '', regex=True).where(d['phone'].str.replace(r'\D', '', regex=True).str.fullmatch(r'[78]?\d{10}')).str[-10:]
    d['signup_date'] = _pd0.to_datetime(d['signup_date'])
    n = _pd0.to_numeric(d['bonus'].astype(str).str.replace(' ', ''), errors='coerce')
    d['bonus'] = n.mask((n < 0) | (n > 10_000))
    d['source'] = d['source'].str.strip().str.lower().replace(syn)
    return d.sort_values('signup_date').drop_duplicates('client_id', keep='last').reset_index(drop=True)
def _ref_clients():
    return _ref_clean(_pd0.read_csv('clients_raw.csv', dtype={'phone': str}))
def _ref_orders():
    o = _pd0.read_csv('orders_3m.csv')
    o['datetime'] = _pd0.to_datetime(o['datetime'])
    return o
def _ref_age(c):
    a = 2026 - c['birth_date'].dt.year - (c['birth_date'].dt.strftime('%m%d') > '1201')
    g = _pd0.cut(a, bins=[14, 25, 35, 45, 60, 101], labels=['14–24', '25–34', '35–44', '45–59', '60–100'], right=False)
    return a, g
def _ref_lump(s):
    vc = s.value_counts()
    return s.where(s.isin(vc[vc >= 10].index) | s.isna(), 'прочее')
def _ref_guests(c=None, o=None):
    c = _ref_clients() if c is None else c.copy()
    o = _ref_orders() if o is None else o
    st = o.groupby('client_id').agg(orders=('order_id', 'count'), revenue=('amount', 'sum'))
    g = c.merge(st, left_on='client_id', right_index=True, how='left')
    g['orders'] = g['orders'].fillna(0)
    g['revenue'] = g['revenue'].fillna(0)
    g['age'], g['age_group'] = _ref_age(g)
    g['source'] = _ref_lump(g['source'].fillna('не указано'))
    return g
```

### starter
```python
import pandas as pd

SYNONYMS = {"соц. сети": "соцсети", "от друзей": "друзья", "проходил мимо": "мимо",
            "2гис": "карты", "яндекс карты": "карты"}

def clean_city(s):
    return (s.str.strip().str.lower().str.removeprefix("г.").str.strip()
             .replace({"екб": "екатеринбург"}).str.capitalize())

def clean_phone(s):
    digits = s.str.replace(r"\D", "", regex=True)
    ok = digits.str.fullmatch(r"[78]?\d{10}")      # 10 цифр или 11 с кодом 7/8
    return digits.where(ok).str[-10:]               # другие длины — пропуск, а не «похожий» номер

def clean_gender(s):
    return s.str.strip().str.lower().map({"м": "М", "муж": "М", "ж": "Ж", "жен": "Ж"})

def parse_birth(s):
    iso = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    ru = pd.to_datetime(s, format="%d.%m.%Y", errors="coerce")
    born = iso.fillna(ru)
    return born.where((2026 - born.dt.year - (born.dt.strftime('%m%d') > '1201')).between(14, 100))

def clean_bonus(s):
    b = pd.to_numeric(s.astype(str).str.replace(" ", ""), errors="coerce")
    return b.mask((b < 0) | (b > 10_000))

def clean_clients(raw):
    ...

raw = pd.read_csv("clients_raw.csv", dtype={"phone": str})
clients = clean_clients(raw)
log = {}
log
```

### check
```python
import pandas as _pd
want = _ref_clients().set_index('client_id').sort_index()
c = need('clients', _pd.DataFrame)
assert c['client_id'].is_unique and len(c) == len(want), f'В clients {len(c)} строк, а нужно {len(want)} уникальных анкет.'
assert set(c['client_id']) == set(want.index), 'В clients должны сохраниться исходные нормализованные client_id.'
g = c.set_index('client_id').sort_index()
for col in ['name', 'gender', 'birth_date', 'city', 'phone', 'signup_date', 'bonus', 'source']:
    a, w = g[col], want[col]
    same = (a.isna() == w.isna()) & ((a == w) | w.isna())
    assert same.all(), f'Столбец {col} не совпадает, например у {g.index[~same][0]}: {a[~same].iloc[0]!r}, а нужно {w[~same].iloc[0]!r}.'
r = _pd.read_csv('clients_raw.csv', dtype={'phone': str})
wl = {'выгрузка': len(r), 'без полных дублей': len(r.drop_duplicates()), 'анкет': len(want)}
got = {k: int(v) for k, v in dict(need('log')).items()}
assert got == wl, f'log = {got}, а нужно {wl}.'
_fn = need('clean_clients')
_raw = _pd.read_csv('clients_raw.csv', dtype={'phone': str}).iloc[:6].copy()
_raw['client_id'] = ['BOUND'+str(i) for i in range(6)]
_raw['birth_date'] = ['2012-12-01', '1926-05-01', '1925-12-01', '2012-12-02', '1927-12-01', '1925-12-02']
_raw['gender'] = ['море', 'желаю пропустить', 'муж', 'жен', 'М', 'Ж']
_raw['phone'] = ['+7 912 345-67-89 доб.12', '9123456789', '29123456789', '89123456789', None, '12']
_raw['bonus'] = _pd.array([0, 100.5, 10_000, -50, 20_000, None], dtype='Float64')
_out = _fn(_raw.copy()).set_index('client_id').reindex(_raw['client_id'])
assert _out.index.is_unique and len(_out) == 6, 'Очистка должна сохранять по одной анкете на карту.'
assert _out['phone'].isna().tolist() == [True, False, True, False, True, True], 'Телефон с добавочным/неверным префиксом нельзя обрезать до похожего номера.'
assert _out['gender'].isna().tolist() == [True, True, False, False, False, False], 'Пол: только значения из словаря, а не первая буква произвольного слова.'
assert _out['birth_date'].notna().tolist() == [True, True, False, False, True, True], 'На 01.12.2026 сохраняем 14–100 полных лет включительно.'
assert _out['bonus'].dropna().to_dict() == {'BOUND0': 0, 'BOUND1': 100.5, 'BOUND2': 10_000}, 'Числовые бонусы от 0 до 10 000 сохраняются, остальные становятся пропусками.'

```

### hint
Урок «Очистка целиком: функция и проверки»: та же функция `clean_clients`. Полные дубли → нормализация номера и столбцов → самая свежая анкета.

### hint
Журнал: `{"выгрузка": len(raw), "без полных дублей": len(raw.drop_duplicates()), "анкет": len(clients)}`.

### solution
```python
import pandas as pd

SYNONYMS = {"соц. сети": "соцсети", "от друзей": "друзья", "проходил мимо": "мимо",
            "2гис": "карты", "яндекс карты": "карты"}

def clean_city(s):
    return (s.str.strip().str.lower().str.removeprefix("г.").str.strip()
             .replace({"екб": "екатеринбург"}).str.capitalize())

def clean_phone(s):
    digits = s.str.replace(r"\D", "", regex=True)
    ok = digits.str.fullmatch(r"[78]?\d{10}")      # 10 цифр или 11 с кодом 7/8
    return digits.where(ok).str[-10:]               # другие длины — пропуск, а не «похожий» номер

def clean_gender(s):
    return s.str.strip().str.lower().map({"м": "М", "муж": "М", "ж": "Ж", "жен": "Ж"})

def parse_birth(s):
    iso = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    ru = pd.to_datetime(s, format="%d.%m.%Y", errors="coerce")
    born = iso.fillna(ru)
    return born.where((2026 - born.dt.year - (born.dt.strftime('%m%d') > '1201')).between(14, 100))

def clean_bonus(s):
    b = pd.to_numeric(s.astype(str).str.replace(" ", ""), errors="coerce")
    return b.mask((b < 0) | (b > 10_000))

def clean_clients(raw):
    df = raw.drop_duplicates().copy()
    df["client_id"] = df["client_id"].str.strip().str.upper()
    df["name"] = df["name"].str.strip().str.capitalize()
    df["gender"] = clean_gender(df["gender"])
    df["birth_date"] = parse_birth(df["birth_date"])
    df["city"] = clean_city(df["city"])
    df["phone"] = clean_phone(df["phone"])
    df["signup_date"] = pd.to_datetime(df["signup_date"])
    df["bonus"] = clean_bonus(df["bonus"])
    df["source"] = df["source"].str.strip().str.lower().replace(SYNONYMS)
    return (df.sort_values("signup_date")
              .drop_duplicates(subset=["client_id"], keep="last")
              .reset_index(drop=True))

raw = pd.read_csv("clients_raw.csv", dtype={"phone": str})
clients = clean_clients(raw)
log = {"выгрузка": len(raw), "без полных дублей": len(raw.drop_duplicates()), "анкет": len(clients)}
log
```

### explain
Журнал показывает остатки: 307 строк → 299 без полных копий → 293 карты. Разности дают причины потерь: 307 − 299 = 8 полных копий, 299 − 293 = 6 прежних версий. Сопоставьте итог с числом уникальных карт после нормализации ключа.

## task: quality | Шаг 2. Качество после очистки | base

Таблица `clients` уже очищена. Сохраните в `missing_pct` долю пропусков по столбцам в процентах (1 знак), отсортированную по убыванию, и в `usable_age` — долю анкет, по которым известен возраст (то есть есть `birth_date`), в процентах с одним знаком.

### setup
```python
import pandas as _pd0
def _ref_clean(raw):
    syn = {'соц. сети': 'соцсети', 'от друзей': 'друзья', 'проходил мимо': 'мимо', '2гис': 'карты', 'яндекс карты': 'карты'}
    d = raw.drop_duplicates().copy()
    d['client_id'] = d['client_id'].str.strip().str.upper()
    d['name'] = d['name'].str.strip().str.capitalize()
    d['gender'] = d['gender'].str.strip().str.lower().map({'м': 'М', 'муж': 'М', 'ж': 'Ж', 'жен': 'Ж'})
    b = _pd0.to_datetime(d['birth_date'], format='%Y-%m-%d', errors='coerce').fillna(
        _pd0.to_datetime(d['birth_date'], format='%d.%m.%Y', errors='coerce'))
    d['birth_date'] = b.where((2026 - b.dt.year - (b.dt.strftime('%m%d') > '1201')).between(14, 100))
    d['city'] = (d['city'].str.strip().str.lower().str.removeprefix('г.').str.strip()
                 .replace({'екб': 'екатеринбург'}).str.capitalize())
    d['phone'] = d['phone'].str.replace(r'\D', '', regex=True).where(d['phone'].str.replace(r'\D', '', regex=True).str.fullmatch(r'[78]?\d{10}')).str[-10:]
    d['signup_date'] = _pd0.to_datetime(d['signup_date'])
    n = _pd0.to_numeric(d['bonus'].astype(str).str.replace(' ', ''), errors='coerce')
    d['bonus'] = n.mask((n < 0) | (n > 10_000))
    d['source'] = d['source'].str.strip().str.lower().replace(syn)
    return d.sort_values('signup_date').drop_duplicates('client_id', keep='last').reset_index(drop=True)
def _ref_clients():
    return _ref_clean(_pd0.read_csv('clients_raw.csv', dtype={'phone': str}))
def _ref_orders():
    o = _pd0.read_csv('orders_3m.csv')
    o['datetime'] = _pd0.to_datetime(o['datetime'])
    return o
def _ref_age(c):
    a = 2026 - c['birth_date'].dt.year - (c['birth_date'].dt.strftime('%m%d') > '1201')
    g = _pd0.cut(a, bins=[14, 25, 35, 45, 60, 101], labels=['14–24', '25–34', '35–44', '45–59', '60–100'], right=False)
    return a, g
def _ref_lump(s):
    vc = s.value_counts()
    return s.where(s.isin(vc[vc >= 10].index) | s.isna(), 'прочее')
def _ref_guests(c=None, o=None):
    c = _ref_clients() if c is None else c.copy()
    o = _ref_orders() if o is None else o
    st = o.groupby('client_id').agg(orders=('order_id', 'count'), revenue=('amount', 'sum'))
    g = c.merge(st, left_on='client_id', right_index=True, how='left')
    g['orders'] = g['orders'].fillna(0)
    g['revenue'] = g['revenue'].fillna(0)
    g['age'], g['age_group'] = _ref_age(g)
    g['source'] = _ref_lump(g['source'].fillna('не указано'))
    return g
clients = _ref_clients()
orders = _ref_orders()
```

### starter
```python
import pandas as pd
# clients — очищенные анкеты, orders — заказы за осень (datetime — дата)
clients.head(3)
```

### check
```python
import pandas as _pd
c = _ref_clients()
want = (c.isna().mean() * 100).round(1).sort_values(ascending=False)
got = need('missing_pct', _pd.Series)
assert got.to_dict() == want.to_dict(), f'missing_pct = {got.head(3).to_dict()}…'
assert list(got.values) == sorted(got.values, reverse=True), 'Отсортируйте по убыванию.'
assert close(need('usable_age'), round(c['birth_date'].notna().mean() * 100, 1)), f'usable_age = {need("usable_age")}.'
```

### hint
Урок «Первый осмотр: что не так с данными»: `(clients.isna().mean() * 100).round(1)`.

### hint
Доля известных — `notna().mean()`.

### solution
```python
import pandas as pd
missing_pct = (clients.isna().mean() * 100).round(1).sort_values(ascending=False)
usable_age = round(clients["birth_date"].notna().mean() * 100, 1)
missing_pct
```

### explain
Пропусков в `birth_date` после очистки стало больше, чем в сырых данных: туда добавились заглушки и невозможные даты. Это честнее, чем считать возраст по 1900 году. Цифру `usable_age` стоит указать в отчёте: портрет по возрасту построен не по всем гостям.

## task: age | Шаг 3. Портрет по возрасту и городам | base

Добавьте в `clients` столбцы `age` (полных лет на 1 декабря 2026: `2026 - год рождения`, минус один, если день рождения ещё не наступил) и `age_group` (`pd.cut` с `right=False`, границы 14, 25, 35, 45, 60, 101 и подписи `"14–24"`, `"25–34"`, `"35–44"`, `"45–59"`, `"60–100"`). Сохраните:

- `median_age` — медианный возраст;
- `age_counts` — словарь «группа → число анкет»;
- `by_city` — словарь «город → число анкет» (без пропусков).

### setup
```python
import pandas as _pd0
def _ref_clean(raw):
    syn = {'соц. сети': 'соцсети', 'от друзей': 'друзья', 'проходил мимо': 'мимо', '2гис': 'карты', 'яндекс карты': 'карты'}
    d = raw.drop_duplicates().copy()
    d['client_id'] = d['client_id'].str.strip().str.upper()
    d['name'] = d['name'].str.strip().str.capitalize()
    d['gender'] = d['gender'].str.strip().str.lower().map({'м': 'М', 'муж': 'М', 'ж': 'Ж', 'жен': 'Ж'})
    b = _pd0.to_datetime(d['birth_date'], format='%Y-%m-%d', errors='coerce').fillna(
        _pd0.to_datetime(d['birth_date'], format='%d.%m.%Y', errors='coerce'))
    d['birth_date'] = b.where((2026 - b.dt.year - (b.dt.strftime('%m%d') > '1201')).between(14, 100))
    d['city'] = (d['city'].str.strip().str.lower().str.removeprefix('г.').str.strip()
                 .replace({'екб': 'екатеринбург'}).str.capitalize())
    d['phone'] = d['phone'].str.replace(r'\D', '', regex=True).where(d['phone'].str.replace(r'\D', '', regex=True).str.fullmatch(r'[78]?\d{10}')).str[-10:]
    d['signup_date'] = _pd0.to_datetime(d['signup_date'])
    n = _pd0.to_numeric(d['bonus'].astype(str).str.replace(' ', ''), errors='coerce')
    d['bonus'] = n.mask((n < 0) | (n > 10_000))
    d['source'] = d['source'].str.strip().str.lower().replace(syn)
    return d.sort_values('signup_date').drop_duplicates('client_id', keep='last').reset_index(drop=True)
def _ref_clients():
    return _ref_clean(_pd0.read_csv('clients_raw.csv', dtype={'phone': str}))
def _ref_orders():
    o = _pd0.read_csv('orders_3m.csv')
    o['datetime'] = _pd0.to_datetime(o['datetime'])
    return o
def _ref_age(c):
    a = 2026 - c['birth_date'].dt.year - (c['birth_date'].dt.strftime('%m%d') > '1201')
    g = _pd0.cut(a, bins=[14, 25, 35, 45, 60, 101], labels=['14–24', '25–34', '35–44', '45–59', '60–100'], right=False)
    return a, g
def _ref_lump(s):
    vc = s.value_counts()
    return s.where(s.isin(vc[vc >= 10].index) | s.isna(), 'прочее')
def _ref_guests(c=None, o=None):
    c = _ref_clients() if c is None else c.copy()
    o = _ref_orders() if o is None else o
    st = o.groupby('client_id').agg(orders=('order_id', 'count'), revenue=('amount', 'sum'))
    g = c.merge(st, left_on='client_id', right_index=True, how='left')
    g['orders'] = g['orders'].fillna(0)
    g['revenue'] = g['revenue'].fillna(0)
    g['age'], g['age_group'] = _ref_age(g)
    g['source'] = _ref_lump(g['source'].fillna('не указано'))
    return g
clients = _ref_clients()
orders = _ref_orders()
```

### starter
```python
import pandas as pd
```

### check
```python
import pandas as _pd
c = _ref_clients()
a, g = _ref_age(c)
cc = need('clients', _pd.DataFrame)
assert 'age' in cc.columns and 'age_group' in cc.columns, 'Добавьте в clients столбцы age и age_group.'
assert close(need('median_age'), a.median()), f'median_age = {need("median_age")}, а нужно {a.median()}.'
got = {str(k): int(v) for k, v in dict(need('age_counts')).items()}
assert got == {k: int(v) for k, v in g.value_counts().items()}, f'age_counts = {got}.'
gc = {k: int(v) for k, v in dict(need('by_city')).items()}
assert gc == {k: int(v) for k, v in c['city'].value_counts().items()}, f'by_city = {gc}.'
assert cc['client_id'].is_unique and set(cc['client_id']) == set(c['client_id']), 'Возраст должен быть привязан к каждому client_id.'
_z = cc.set_index('client_id').reindex(c['client_id'])
for _col, _expected in [('age', a), ('age_group', g.astype(object))]:
    _actual = _z[_col].reset_index(drop=True).astype(object)
    _expected = _expected.reset_index(drop=True).astype(object)
    assert ((_actual == _expected) | (_actual.isna() & _expected.isna())).all(), f'{_col}: проверьте значения по client_id, а не только медиану и размеры групп.'

```

### hint
Уроки «Типы: из текста в числа и даты» и «Категоризация: CASE WHEN в pandas»: `2026 - clients["birth_date"].dt.year - (clients["birth_date"].dt.strftime("%m%d") > "1201")`, затем `pd.cut(...)`.

### hint
Словари — `dict(clients["age_group"].value_counts())` и то же для города.

### solution
```python
import pandas as pd
clients["age"] = 2026 - clients["birth_date"].dt.year - (clients["birth_date"].dt.strftime("%m%d") > "1201")
clients["age_group"] = pd.cut(clients["age"], bins=[14, 25, 35, 45, 60, 101],
                              labels=["14–24", "25–34", "35–44", "45–59", "60–100"], right=False)
median_age = clients["age"].median()
age_counts = dict(clients["age_group"].value_counts())
by_city = dict(clients["city"].value_counts())
age_counts
```

### explain
`right=False` делает интервалы вида [14, 25): 24 года попадает в «14–24», а 25 — уже в «25–34». Подписи групп именно поэтому заканчиваются на 24, 34 и так далее. Медианный возраст — 39 лет, самая большая группа — 45–59 (84 анкеты). В сумме групп меньше, чем анкет, потому что у 42 гостей нет правдоподобной даты рождения — их не стоит молча считать ни в какую группу. Из городов лидируют Пермь (89) и Казань (88).

## task: guests | Шаг 4. Анкеты и заказы | base

Соедините анкеты с заказами. Посчитайте по каждому гостю число заказов `orders` и выручку `revenue` и присоедините к `clients` (LEFT JOIN — гости без заказов остаются, у них `orders` и `revenue` равны 0). Результат — `guests`. Сохраните:

- `active_pct` — долю гостей хотя бы с одним заказом, %, 1 знак;
- `n_orphans` — сколько разных номеров карт есть в заказах, но нет в анкетах (проверка между таблицами). Ноль — тоже возможный ответ: значит, проверка ничего не нашла.

В блокноте рядом с `guests` покажите сверку всех заказов. В исходной кассе по каждой из трёх групп посчитайте число заказов и сумму `amount`: номер найден в анкетах, номер есть только в кассе, номера нет. Суммы групп должны сойтись с итогом кассы, а группа с анкетой — с итогом `guests`.

### setup
```python
import pandas as _pd0
def _ref_clean(raw):
    syn = {'соц. сети': 'соцсети', 'от друзей': 'друзья', 'проходил мимо': 'мимо', '2гис': 'карты', 'яндекс карты': 'карты'}
    d = raw.drop_duplicates().copy()
    d['client_id'] = d['client_id'].str.strip().str.upper()
    d['name'] = d['name'].str.strip().str.capitalize()
    d['gender'] = d['gender'].str.strip().str.lower().map({'м': 'М', 'муж': 'М', 'ж': 'Ж', 'жен': 'Ж'})
    b = _pd0.to_datetime(d['birth_date'], format='%Y-%m-%d', errors='coerce').fillna(
        _pd0.to_datetime(d['birth_date'], format='%d.%m.%Y', errors='coerce'))
    d['birth_date'] = b.where((2026 - b.dt.year - (b.dt.strftime('%m%d') > '1201')).between(14, 100))
    d['city'] = (d['city'].str.strip().str.lower().str.removeprefix('г.').str.strip()
                 .replace({'екб': 'екатеринбург'}).str.capitalize())
    d['phone'] = d['phone'].str.replace(r'\D', '', regex=True).where(d['phone'].str.replace(r'\D', '', regex=True).str.fullmatch(r'[78]?\d{10}')).str[-10:]
    d['signup_date'] = _pd0.to_datetime(d['signup_date'])
    n = _pd0.to_numeric(d['bonus'].astype(str).str.replace(' ', ''), errors='coerce')
    d['bonus'] = n.mask((n < 0) | (n > 10_000))
    d['source'] = d['source'].str.strip().str.lower().replace(syn)
    return d.sort_values('signup_date').drop_duplicates('client_id', keep='last').reset_index(drop=True)
def _ref_clients():
    return _ref_clean(_pd0.read_csv('clients_raw.csv', dtype={'phone': str}))
def _ref_orders():
    o = _pd0.read_csv('orders_3m.csv')
    o['datetime'] = _pd0.to_datetime(o['datetime'])
    return o
def _ref_age(c):
    a = 2026 - c['birth_date'].dt.year - (c['birth_date'].dt.strftime('%m%d') > '1201')
    g = _pd0.cut(a, bins=[14, 25, 35, 45, 60, 101], labels=['14–24', '25–34', '35–44', '45–59', '60–100'], right=False)
    return a, g
def _ref_lump(s):
    vc = s.value_counts()
    return s.where(s.isin(vc[vc >= 10].index) | s.isna(), 'прочее')
def _ref_guests(c=None, o=None):
    c = _ref_clients() if c is None else c.copy()
    o = _ref_orders() if o is None else o
    st = o.groupby('client_id').agg(orders=('order_id', 'count'), revenue=('amount', 'sum'))
    g = c.merge(st, left_on='client_id', right_index=True, how='left')
    g['orders'] = g['orders'].fillna(0)
    g['revenue'] = g['revenue'].fillna(0)
    g['age'], g['age_group'] = _ref_age(g)
    g['source'] = _ref_lump(g['source'].fillna('не указано'))
    return g
clients = _ref_clients()
orders = _ref_orders()
```

### starter
```python
import pandas as pd
```

### check
```python
import pandas as _pd
w = _ref_guests()
g = need('guests', _pd.DataFrame)
assert len(g) == len(w), f'В guests {len(g)} строк, а анкет {len(w)}. LEFT JOIN не должен ни терять, ни размножать строки.'
assert {'orders', 'revenue'} <= set(g.columns), 'В guests нужны столбцы orders и revenue.'
assert g['orders'].notna().all() and g['revenue'].notna().all(), 'У гостей без заказов orders и revenue должны быть 0, а не NaN.'
gg = g.set_index('client_id')
ww = w.set_index('client_id')
assert (gg['revenue'].reindex(ww.index) == ww['revenue']).all(), 'revenue не совпадает с суммой заказов гостя.'
assert close(need('active_pct'), round((w['orders'] > 0).mean() * 100, 1)), f'active_pct = {need("active_pct")}.'
o = _ref_orders()
assert need('n_orphans') == len(set(o['client_id'].dropna()) - set(w['client_id'])), f'n_orphans = {need("n_orphans")}.'
assert gg.index.is_unique and set(gg.index) == set(ww.index), 'Проверьте ключ client_id.'
assert (gg['orders'].reindex(ww.index) == ww['orders']).all(), 'orders — число заказов гостя, а не сумма qty.'

```

### hint
Глава 2, уроки «Группировки: GROUP BY и HAVING» и «Соединения: JOIN и ловушка дублей»: `stats = orders.groupby("client_id").agg(orders=("order_id", "count"), revenue=("amount", "sum"))`, затем `clients.merge(stats, on="client_id", how="left")`.

### hint
После LEFT JOIN у гостей без заказов — `NaN`. Здесь пусто действительно значит ноль: `fillna(0)`.

### hint
Номера без анкеты — разность множеств: `set(orders["client_id"].dropna()) - set(clients["client_id"])`.

### solution
```python
import pandas as pd
stats = orders.groupby("client_id").agg(orders=("order_id", "count"), revenue=("amount", "sum"))
guests = clients.merge(stats, on="client_id", how="left")
guests[["orders", "revenue"]] = guests[["orders", "revenue"]].fillna(0)
active_pct = round((guests["orders"] > 0).mean() * 100, 1)
n_orphans = len(set(orders["client_id"].dropna()) - set(clients["client_id"]))
guests.head()
```

### explain
Осенью покупали по 260 из 293 карт CRM (88,7 %). С анкетой совпали 1 247 заказов на 427 950 ₽. Неизвестных номеров в кассе нет (`n_orphans = 0`), а без номера — 842 заказа на 282 245 ₽. Вместе это 2 089 заказов на 710 195 ₽. При новой выгрузке неизвестные номера могут появиться: проверьте формат ключа и полноту анкет. У 33 карт CRM в кассе нет покупок с картой.

## task: sources | Шаг 5. Откуда приходят гости | base

В `guests` уже есть заказы и выручка гостя. Подготовьте источник: пропуски → «не указано», затем редкие значения (меньше 10 анкет) → «прочее» (функция `lump` из урока «Категоризация: CASE WHEN в pandas»). Соберите `by_source` — таблицу по источникам со столбцами:

- `clients` — число анкет;
- `active_pct` — доля гостей с заказами, % (1 знак);
- `avg_revenue` — средняя выручка на гостя за осень, включая гостей без заказов, округлённая до целого рубля: `round(0)` (подойдёт и дробная запись вида `702.0`, и `astype(int)` после округления).

Отсортируйте по `clients` по убыванию. В `best_source` сохраните источник с наибольшей `avg_revenue` среди групп, где **не меньше 20 гостей**.

### setup
```python
import pandas as _pd0
def _ref_clean(raw):
    syn = {'соц. сети': 'соцсети', 'от друзей': 'друзья', 'проходил мимо': 'мимо', '2гис': 'карты', 'яндекс карты': 'карты'}
    d = raw.drop_duplicates().copy()
    d['client_id'] = d['client_id'].str.strip().str.upper()
    d['name'] = d['name'].str.strip().str.capitalize()
    d['gender'] = d['gender'].str.strip().str.lower().map({'м': 'М', 'муж': 'М', 'ж': 'Ж', 'жен': 'Ж'})
    b = _pd0.to_datetime(d['birth_date'], format='%Y-%m-%d', errors='coerce').fillna(
        _pd0.to_datetime(d['birth_date'], format='%d.%m.%Y', errors='coerce'))
    d['birth_date'] = b.where((2026 - b.dt.year - (b.dt.strftime('%m%d') > '1201')).between(14, 100))
    d['city'] = (d['city'].str.strip().str.lower().str.removeprefix('г.').str.strip()
                 .replace({'екб': 'екатеринбург'}).str.capitalize())
    d['phone'] = d['phone'].str.replace(r'\D', '', regex=True).where(d['phone'].str.replace(r'\D', '', regex=True).str.fullmatch(r'[78]?\d{10}')).str[-10:]
    d['signup_date'] = _pd0.to_datetime(d['signup_date'])
    n = _pd0.to_numeric(d['bonus'].astype(str).str.replace(' ', ''), errors='coerce')
    d['bonus'] = n.mask((n < 0) | (n > 10_000))
    d['source'] = d['source'].str.strip().str.lower().replace(syn)
    return d.sort_values('signup_date').drop_duplicates('client_id', keep='last').reset_index(drop=True)
def _ref_clients():
    return _ref_clean(_pd0.read_csv('clients_raw.csv', dtype={'phone': str}))
def _ref_orders():
    o = _pd0.read_csv('orders_3m.csv')
    o['datetime'] = _pd0.to_datetime(o['datetime'])
    return o
def _ref_age(c):
    a = 2026 - c['birth_date'].dt.year - (c['birth_date'].dt.strftime('%m%d') > '1201')
    g = _pd0.cut(a, bins=[14, 25, 35, 45, 60, 101], labels=['14–24', '25–34', '35–44', '45–59', '60–100'], right=False)
    return a, g
def _ref_lump(s):
    vc = s.value_counts()
    return s.where(s.isin(vc[vc >= 10].index) | s.isna(), 'прочее')
def _ref_guests(c=None, o=None):
    c = _ref_clients() if c is None else c.copy()
    o = _ref_orders() if o is None else o
    st = o.groupby('client_id').agg(orders=('order_id', 'count'), revenue=('amount', 'sum'))
    g = c.merge(st, left_on='client_id', right_index=True, how='left')
    g['orders'] = g['orders'].fillna(0)
    g['revenue'] = g['revenue'].fillna(0)
    g['age'], g['age_group'] = _ref_age(g)
    g['source'] = _ref_lump(g['source'].fillna('не указано'))
    return g
clients = _ref_clients()
orders = _ref_orders()
guests = _ref_guests()
guests['source'] = clients['source'].values
```

### starter
```python
import pandas as pd
# guests — анкеты + orders и revenue; source — после словаря синонимов
guests["source"].value_counts(dropna=False)
```

### check
```python
import pandas as _pd
w = _ref_guests()
t = w.groupby('source').agg(clients=('client_id', 'count'), act=('orders', lambda x: (x > 0).mean() * 100), avg=('revenue', 'mean'))
b = need('by_source', _pd.DataFrame)
if 'source' in b.columns:
    b = b.set_index('source')
assert b.columns.is_unique and set(b.columns) == {'clients', 'active_pct', 'avg_revenue'}, f'Столбцы: {list(b.columns)}.'
assert b.index.is_unique and set(b.index) == set(t.index), f'Источники: {sorted(b.index)}, а нужны {sorted(t.index)}. Пропуски → «не указано», редкие → «прочее».'
assert b['clients'].to_dict() == t['clients'].to_dict(), 'clients не совпадает.'
assert (b['active_pct'] - t['act'].round(1)).abs().max() < 1e-9, 'active_pct не совпадает.'
assert (b['avg_revenue'] - t['avg'].round(0)).abs().max() < 1e-9, 'avg_revenue не совпадает — среднее по всем гостям источника, с нулями.'
assert list(b['clients']) == sorted(b['clients'], reverse=True), 'Отсортируйте по clients по убыванию.'
assert need('best_source') == t.loc[t['clients'] >= 20, 'avg'].idxmax(), f'best_source = {need("best_source")!r}.'
assert b[['clients', 'active_pct', 'avg_revenue']].notna().all().all(), 'Расчётные сегментные величины не должны быть NaN: проверьте все группы.'

```

### hint
Урок «Категоризация: CASE WHEN в pandas»: сначала `fillna("не указано")`, потом `where(s.isin(частые), "прочее")`.

### hint
Доля активных — среднее от `orders > 0` по группе. Удобно добавить столбец `active = guests["orders"] > 0` и взять `("active", "mean")` в `agg`.

### solution
```python
import pandas as pd

def lump(s, min_count):
    counts = s.value_counts()
    frequent = counts[counts >= min_count].index
    return s.where(s.isin(frequent) | s.isna(), "прочее")

guests["source"] = lump(guests["source"].fillna("не указано"), 10)
guests["active"] = guests["orders"] > 0
by_source = guests.groupby("source").agg(
    clients=("client_id", "count"),
    active_pct=("active", "mean"),
    avg_revenue=("revenue", "mean"),
)
by_source["active_pct"] = (by_source["active_pct"] * 100).round(1)
by_source["avg_revenue"] = by_source["avg_revenue"].round(0)
by_source = by_source.sort_values("clients", ascending=False)
big = by_source[by_source["clients"] >= 20]
best_source = big["avg_revenue"].idxmax()
by_source
```

### explain
Почему порог в 20 гостей: в «прочее» всего 8 человек. Уберите оттуда одного самого активного гостя — средняя упадёт с 1340 до 1188 ₽, уберите самого слабого — вырастет до 1464 ₽. Один человек двигает среднюю группы на 10 %, и такую группу нельзя ставить в лидеры или аутсайдеры. Выводы по маленьким группам ненадёжны.

Средняя выручка на гостя — с нулями у неактивных. Так метрика отвечает на вопрос маркетинга «сколько в среднем приносит гость из этого источника», а не «сколько приносит гость, который всё-таки пришёл». Это разные вопросы, и подписывать нужно, какой из них вы посчитали.

## task: age-money | Шаг 6. Возраст и деньги | plus

Среди **активных** гостей (хотя бы один заказ) с известной возрастной группой посчитайте по группам `age_group`: число гостей `guests_n`, среднее число заказов `avg_orders` и среднюю выручку `avg_revenue` (оба — 1 знак). Таблица — `by_age`, в `best_group` — группа с наибольшей средней выручкой.

### setup
```python
import pandas as _pd0
def _ref_clean(raw):
    syn = {'соц. сети': 'соцсети', 'от друзей': 'друзья', 'проходил мимо': 'мимо', '2гис': 'карты', 'яндекс карты': 'карты'}
    d = raw.drop_duplicates().copy()
    d['client_id'] = d['client_id'].str.strip().str.upper()
    d['name'] = d['name'].str.strip().str.capitalize()
    d['gender'] = d['gender'].str.strip().str.lower().map({'м': 'М', 'муж': 'М', 'ж': 'Ж', 'жен': 'Ж'})
    b = _pd0.to_datetime(d['birth_date'], format='%Y-%m-%d', errors='coerce').fillna(
        _pd0.to_datetime(d['birth_date'], format='%d.%m.%Y', errors='coerce'))
    d['birth_date'] = b.where((2026 - b.dt.year - (b.dt.strftime('%m%d') > '1201')).between(14, 100))
    d['city'] = (d['city'].str.strip().str.lower().str.removeprefix('г.').str.strip()
                 .replace({'екб': 'екатеринбург'}).str.capitalize())
    d['phone'] = d['phone'].str.replace(r'\D', '', regex=True).where(d['phone'].str.replace(r'\D', '', regex=True).str.fullmatch(r'[78]?\d{10}')).str[-10:]
    d['signup_date'] = _pd0.to_datetime(d['signup_date'])
    n = _pd0.to_numeric(d['bonus'].astype(str).str.replace(' ', ''), errors='coerce')
    d['bonus'] = n.mask((n < 0) | (n > 10_000))
    d['source'] = d['source'].str.strip().str.lower().replace(syn)
    return d.sort_values('signup_date').drop_duplicates('client_id', keep='last').reset_index(drop=True)
def _ref_clients():
    return _ref_clean(_pd0.read_csv('clients_raw.csv', dtype={'phone': str}))
def _ref_orders():
    o = _pd0.read_csv('orders_3m.csv')
    o['datetime'] = _pd0.to_datetime(o['datetime'])
    return o
def _ref_age(c):
    a = 2026 - c['birth_date'].dt.year - (c['birth_date'].dt.strftime('%m%d') > '1201')
    g = _pd0.cut(a, bins=[14, 25, 35, 45, 60, 101], labels=['14–24', '25–34', '35–44', '45–59', '60–100'], right=False)
    return a, g
def _ref_lump(s):
    vc = s.value_counts()
    return s.where(s.isin(vc[vc >= 10].index) | s.isna(), 'прочее')
def _ref_guests(c=None, o=None):
    c = _ref_clients() if c is None else c.copy()
    o = _ref_orders() if o is None else o
    st = o.groupby('client_id').agg(orders=('order_id', 'count'), revenue=('amount', 'sum'))
    g = c.merge(st, left_on='client_id', right_index=True, how='left')
    g['orders'] = g['orders'].fillna(0)
    g['revenue'] = g['revenue'].fillna(0)
    g['age'], g['age_group'] = _ref_age(g)
    g['source'] = _ref_lump(g['source'].fillna('не указано'))
    return g
clients = _ref_clients()
orders = _ref_orders()
guests = _ref_guests()
```

### starter
```python
import pandas as pd
# в guests уже есть age, age_group, orders, revenue
guests[["client_id", "age", "age_group", "orders", "revenue"]].head()
```

### check
```python
import pandas as _pd
w = _ref_guests()
a = w[w['orders'] > 0]
t = a.groupby('age_group', observed=True).agg(n=('client_id', 'count'), o=('orders', 'mean'), r=('revenue', 'mean'))
b = need('by_age', _pd.DataFrame)
if 'age_group' in b.columns:
    b = b.set_index('age_group')
assert b.columns.is_unique and set(b.columns) == {'guests_n', 'avg_orders', 'avg_revenue'}, f'Столбцы: {list(b.columns)}.'
b.index = b.index.astype(str)
t.index = t.index.astype(str)
assert b.index.is_unique and set(b.index) == set(t.index), f'Группы: {sorted(b.index)}. Пустые категории уберите: observed=True.'
assert b['guests_n'].to_dict() == t['n'].to_dict(), f'guests_n = {b["guests_n"].to_dict()}. Только активные гости!'
assert (b['avg_orders'] - t['o'].round(1).reindex(b.index)).abs().max() < 1e-9, 'avg_orders не совпадает.'
assert (b['avg_revenue'] - t['r'].round(1).reindex(b.index)).abs().max() < 1e-9, 'avg_revenue не совпадает.'
assert str(need('best_group')) == t['r'].idxmax(), f'best_group = {need("best_group")!r}.'
assert b[['guests_n', 'avg_orders', 'avg_revenue']].notna().all().all(), 'Расчётные сегментные величины не должны быть NaN: проверьте все группы.'

```

### hint
Сначала маска `guests["orders"] > 0`. Гости без возрастной группы в `groupby` не попадут сами.

### hint
Урок «Категоризация: CASE WHEN в pandas»: у столбца из `cut` тип `category`, поэтому `groupby("age_group", observed=True)`.

### solution
```python
import pandas as pd
active = guests[guests["orders"] > 0]
by_age = active.groupby("age_group", observed=True).agg(
    guests_n=("client_id", "count"),
    avg_orders=("orders", "mean"),
    avg_revenue=("revenue", "mean"),
).round(1)
best_group = by_age["avg_revenue"].idxmax()
by_age
```

### explain
Посмотрите на `guests_n`: в некоторых группах гостей немного. Разница в средней выручке между маленькими группами может быть случайной — проверять такие различия статистически научимся в главе 5. А пока в отчёте стоит указывать размер группы рядом со средним.

## task: home | Шаг 7. Свой город или в гостях | plus

Гость из Перми может заказать кофе и в Казани. Сопоставьте город кофейни (из `shops.csv`) и город анкеты. Сохраните:

- `home_comparable` — сколько заказов имеют оба города, `home_matches` — сколько из них совпали;
- `home_excluded` — сколько из всех заказов в кассе нельзя сравнить, в том числе заказы без карты;
- `home_pct` — процент совпадений среди сравнимых заказов, 1 знак. Если сравнимых заказов нет, запишите пропуск;
- `travelers` — число карт, по которым были покупки как минимум в двух известных городах кофеен. Город анкеты для этого показателя не нужен.

### setup
```python
import pandas as _pd0
def _ref_clean(raw):
    syn = {'соц. сети': 'соцсети', 'от друзей': 'друзья', 'проходил мимо': 'мимо', '2гис': 'карты', 'яндекс карты': 'карты'}
    d = raw.drop_duplicates().copy()
    d['client_id'] = d['client_id'].str.strip().str.upper()
    d['name'] = d['name'].str.strip().str.capitalize()
    d['gender'] = d['gender'].str.strip().str.lower().map({'м': 'М', 'муж': 'М', 'ж': 'Ж', 'жен': 'Ж'})
    b = _pd0.to_datetime(d['birth_date'], format='%Y-%m-%d', errors='coerce').fillna(
        _pd0.to_datetime(d['birth_date'], format='%d.%m.%Y', errors='coerce'))
    d['birth_date'] = b.where((2026 - b.dt.year - (b.dt.strftime('%m%d') > '1201')).between(14, 100))
    d['city'] = (d['city'].str.strip().str.lower().str.removeprefix('г.').str.strip()
                 .replace({'екб': 'екатеринбург'}).str.capitalize())
    d['phone'] = d['phone'].str.replace(r'\D', '', regex=True).where(d['phone'].str.replace(r'\D', '', regex=True).str.fullmatch(r'[78]?\d{10}')).str[-10:]
    d['signup_date'] = _pd0.to_datetime(d['signup_date'])
    n = _pd0.to_numeric(d['bonus'].astype(str).str.replace(' ', ''), errors='coerce')
    d['bonus'] = n.mask((n < 0) | (n > 10_000))
    d['source'] = d['source'].str.strip().str.lower().replace(syn)
    return d.sort_values('signup_date').drop_duplicates('client_id', keep='last').reset_index(drop=True)
def _ref_clients():
    return _ref_clean(_pd0.read_csv('clients_raw.csv', dtype={'phone': str}))
def _ref_orders():
    o = _pd0.read_csv('orders_3m.csv')
    o['datetime'] = _pd0.to_datetime(o['datetime'])
    return o
def _ref_age(c):
    a = 2026 - c['birth_date'].dt.year - (c['birth_date'].dt.strftime('%m%d') > '1201')
    g = _pd0.cut(a, bins=[14, 25, 35, 45, 60, 101], labels=['14–24', '25–34', '35–44', '45–59', '60–100'], right=False)
    return a, g
def _ref_lump(s):
    vc = s.value_counts()
    return s.where(s.isin(vc[vc >= 10].index) | s.isna(), 'прочее')
def _ref_guests(c=None, o=None):
    c = _ref_clients() if c is None else c.copy()
    o = _ref_orders() if o is None else o
    st = o.groupby('client_id').agg(orders=('order_id', 'count'), revenue=('amount', 'sum'))
    g = c.merge(st, left_on='client_id', right_index=True, how='left')
    g['orders'] = g['orders'].fillna(0)
    g['revenue'] = g['revenue'].fillna(0)
    g['age'], g['age_group'] = _ref_age(g)
    g['source'] = _ref_lump(g['source'].fillna('не указано'))
    return g
clients = _ref_clients()
orders = _ref_orders()
```

### starter
```python
import pandas as pd
shops = pd.read_csv("shops.csv")
```

### check
```python
import pandas as _pd
o = _ref_orders()
s = _pd.read_csv('shops.csv')[['shop_id', 'city']].rename(columns={'city': 'shop_city'})
c = _ref_clients()[['client_id', 'city']].rename(columns={'city': 'home_city'})
t = o.dropna(subset=['client_id']).merge(s, on='shop_id', how='left').merge(c, on='client_id', how='left')
k = t.dropna(subset=['shop_city', 'home_city'])
matches = (k['shop_city'] == k['home_city']).sum()
assert need('home_comparable') == len(k), 'В знаменатель home_comparable входят заказы с двумя известными городами.'
assert need('home_matches') == matches, 'В home_matches нужны заказы, у которых оба города известны и совпадают.'
assert need('home_excluded') == len(o) - len(k), 'Вычтите число сравнимых заказов из всех заказов кассы, включая заказы без карты.'
home_pct = need('home_pct')
if len(k):
    want_pct = round(matches / len(k) * 100, 1)
    assert close(home_pct, want_pct), f'home_pct = {home_pct}, а нужно {want_pct}.'
else:
    assert _pd.isna(home_pct), 'При нуле сравнимых заказов доля home_pct не определена. Запишите пропуск.'
n = t.groupby('client_id')['shop_city'].nunique()
assert need('travelers') == int((n >= 2).sum()), f'travelers = {need("travelers")}, а нужно {int((n >= 2).sum())}.'
```

### hint
Два `merge`: заказы + кофейни (город кофейни) и + анкеты (город гостя). Чтобы столбцы `city` не перепутались, переименуйте их: `rename(columns={"city": "shop_city"})`.

### hint
Для `travelers` считайте разные города кофеен до отбора пар с двумя городами: `groupby("client_id")["shop_city"].nunique()` и маска `>= 2`.

### hint
```python
shop_city = shops[["shop_id", "city"]].rename(columns={"city": "shop_city"})
home_city = clients[["client_id", "city"]].rename(columns={"city": ...})
t = (orders.dropna(subset=["client_id"])
           .merge(shop_city, on="shop_id", how="left")
           .merge(home_city, on="client_id", how="left"))
known = t.dropna(subset=[..., ...])          # оба города известны
home_comparable = len(known)
home_matches = (known["shop_city"] == known[...]).sum()
home_excluded = len(orders) - home_comparable
home_pct = round(home_matches / home_comparable * 100, 1) if home_comparable else float("nan")
travelers = (t.groupby("client_id")["shop_city"].nunique() >= 2).sum()
```

### solution
```python
import pandas as pd
shops = pd.read_csv("shops.csv")
shop_city = shops[["shop_id", "city"]].rename(columns={"city": "shop_city"})
home_city = clients[["client_id", "city"]].rename(columns={"city": "home_city"})
t = (orders.dropna(subset=["client_id"])
           .merge(shop_city, on="shop_id", how="left")
           .merge(home_city, on="client_id", how="left"))
known = t.dropna(subset=["shop_city", "home_city"])
home_comparable = len(known)
home_matches = (known["shop_city"] == known["home_city"]).sum()
home_excluded = len(orders) - home_comparable
home_pct = round(home_matches / home_comparable * 100, 1) if home_comparable else float("nan")
cities = t.groupby("client_id")["shop_city"].nunique()
travelers = (cities >= 2).sum()
home_matches, home_comparable, home_excluded, home_pct, travelers
```

### explain
Города совпали у 1 007 из 1 183 сравнимых заказов, то есть у 85,1 %. Для 906 из 2 089 заказов сравнение невозможно. Без сравнимых заказов доля не определена. По заказам 73 из 260 карт видны покупки в нескольких городах. У 14 из этих 73 карт город анкеты неизвестен, но для `travelers` достаточно городов кофеен. По этим полям нельзя установить, ездил ли человек сам в другой город. В учебной выборке генератор чаще назначает заказ карте из города кофейни, поэтому высокая доля совпадений ожидаема.

## task: report | Шаг 8. Отчёт одной функцией | star

Напишите `report(raw, orders)`: принимает **сырые** анкеты и заказы, очищает анкеты (функцией `clean_clients` из шага 1, она уже в заготовке) и возвращает словарь:

- `"clients"` — число анкет после очистки;
- `"active_pct"` — доля гостей хотя бы с одним заказом, % (1 знак);
- `"median_age"` — медианный возраст на 1 декабря 2026;
- `"avg_revenue_active"` — средняя выручка активного гостя (1 знак).

Функция должна работать на любом периоде заказов — например, только на ноябре — и использовать переданную `raw`. Новая анкета без заказов увеличит `clients` и знаменатель `active_pct`, сохранив выручку активных. Привязку возраста к карте проверьте в таблице шага 3: при обмене двумя разными датами рождения изменятся значения у этих карт, а медиана по всем картам останется прежней.

### setup
```python
import pandas as _pd0
def _ref_clean(raw):
    syn = {'соц. сети': 'соцсети', 'от друзей': 'друзья', 'проходил мимо': 'мимо', '2гис': 'карты', 'яндекс карты': 'карты'}
    d = raw.drop_duplicates().copy()
    d['client_id'] = d['client_id'].str.strip().str.upper()
    d['name'] = d['name'].str.strip().str.capitalize()
    d['gender'] = d['gender'].str.strip().str.lower().map({'м': 'М', 'муж': 'М', 'ж': 'Ж', 'жен': 'Ж'})
    b = _pd0.to_datetime(d['birth_date'], format='%Y-%m-%d', errors='coerce').fillna(
        _pd0.to_datetime(d['birth_date'], format='%d.%m.%Y', errors='coerce'))
    d['birth_date'] = b.where((2026 - b.dt.year - (b.dt.strftime('%m%d') > '1201')).between(14, 100))
    d['city'] = (d['city'].str.strip().str.lower().str.removeprefix('г.').str.strip()
                 .replace({'екб': 'екатеринбург'}).str.capitalize())
    d['phone'] = d['phone'].str.replace(r'\D', '', regex=True).where(d['phone'].str.replace(r'\D', '', regex=True).str.fullmatch(r'[78]?\d{10}')).str[-10:]
    d['signup_date'] = _pd0.to_datetime(d['signup_date'])
    n = _pd0.to_numeric(d['bonus'].astype(str).str.replace(' ', ''), errors='coerce')
    d['bonus'] = n.mask((n < 0) | (n > 10_000))
    d['source'] = d['source'].str.strip().str.lower().replace(syn)
    return d.sort_values('signup_date').drop_duplicates('client_id', keep='last').reset_index(drop=True)
def _ref_clients():
    return _ref_clean(_pd0.read_csv('clients_raw.csv', dtype={'phone': str}))
def _ref_orders():
    o = _pd0.read_csv('orders_3m.csv')
    o['datetime'] = _pd0.to_datetime(o['datetime'])
    return o
def _ref_age(c):
    a = 2026 - c['birth_date'].dt.year - (c['birth_date'].dt.strftime('%m%d') > '1201')
    g = _pd0.cut(a, bins=[14, 25, 35, 45, 60, 101], labels=['14–24', '25–34', '35–44', '45–59', '60–100'], right=False)
    return a, g
def _ref_lump(s):
    vc = s.value_counts()
    return s.where(s.isin(vc[vc >= 10].index) | s.isna(), 'прочее')
def _ref_guests(c=None, o=None):
    c = _ref_clients() if c is None else c.copy()
    o = _ref_orders() if o is None else o
    st = o.groupby('client_id').agg(orders=('order_id', 'count'), revenue=('amount', 'sum'))
    g = c.merge(st, left_on='client_id', right_index=True, how='left')
    g['orders'] = g['orders'].fillna(0)
    g['revenue'] = g['revenue'].fillna(0)
    g['age'], g['age_group'] = _ref_age(g)
    g['source'] = _ref_lump(g['source'].fillna('не указано'))
    return g
```

### starter
```python
import pandas as pd

SYNONYMS = {"соц. сети": "соцсети", "от друзей": "друзья", "проходил мимо": "мимо",
            "2гис": "карты", "яндекс карты": "карты"}

def clean_city(s):
    return (s.str.strip().str.lower().str.removeprefix("г.").str.strip()
             .replace({"екб": "екатеринбург"}).str.capitalize())

def clean_phone(s):
    digits = s.str.replace(r"\D", "", regex=True)
    ok = digits.str.fullmatch(r"[78]?\d{10}")      # 10 цифр или 11 с кодом 7/8
    return digits.where(ok).str[-10:]               # другие длины — пропуск, а не «похожий» номер

def clean_gender(s):
    return s.str.strip().str.lower().map({"м": "М", "муж": "М", "ж": "Ж", "жен": "Ж"})

def parse_birth(s):
    iso = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    ru = pd.to_datetime(s, format="%d.%m.%Y", errors="coerce")
    born = iso.fillna(ru)
    return born.where((2026 - born.dt.year - (born.dt.strftime('%m%d') > '1201')).between(14, 100))

def clean_bonus(s):
    b = pd.to_numeric(s.astype(str).str.replace(" ", ""), errors="coerce")
    return b.mask((b < 0) | (b > 10_000))

def clean_clients(raw):
    df = raw.drop_duplicates().copy()
    df["client_id"] = df["client_id"].str.strip().str.upper()
    df["name"] = df["name"].str.strip().str.capitalize()
    df["gender"] = clean_gender(df["gender"])
    df["birth_date"] = parse_birth(df["birth_date"])
    df["city"] = clean_city(df["city"])
    df["phone"] = clean_phone(df["phone"])
    df["signup_date"] = pd.to_datetime(df["signup_date"])
    df["bonus"] = clean_bonus(df["bonus"])
    df["source"] = df["source"].str.strip().str.lower().replace(SYNONYMS)
    return (df.sort_values("signup_date")
              .drop_duplicates(subset=["client_id"], keep="last")
              .reset_index(drop=True))

def report(raw, orders):
    ...

raw = pd.read_csv("clients_raw.csv", dtype={"phone": str})
orders = pd.read_csv("orders_3m.csv", parse_dates=["datetime"])
report(raw, orders)
```

### check
```python
import pandas as _pd
raw = _pd.read_csv('clients_raw.csv', dtype={'phone': str})
o = _ref_orders()
f = need('report')
_extra = raw.iloc[[0]].copy()
_extra['client_id'] = 'C-NEW-ACCEPTANCE'
_extra['birth_date'] = '1980-04-03'
_extra['signup_date'] = '2026-11-30'
_new = _pd.concat([raw, _extra, _extra], ignore_index=True)
_numeric = raw.assign(bonus=100.5)
for _raw, part, name in (
    (raw, o, 'вся осень'),
    (raw, o[o['datetime'].dt.month == 11], 'только ноябрь'),
    (_new, o, 'новая CRM с гостем без заказов'),
    (raw, o.iloc[:0], 'период без заказов'),
    (_numeric, o, 'CRM с числовыми бонусами'),
):
    g = _ref_guests(c=_ref_clean(_raw), o=part)
    act = g[g['orders'] > 0]
    want = {'clients': len(g), 'active_pct': round((g['orders'] > 0).mean() * 100, 1),
            'median_age': float(g['age'].median()), 'avg_revenue_active': round(act['revenue'].mean(), 1)}
    got = f(_raw.copy(), part.copy())
    assert isinstance(got, dict), 'report должна возвращать словарь.'
    assert set(got) == set(want), f'В report нужны ключи {list(want)}.'
    for key, value in want.items():
        actual = got[key]
        if _pd.isna(value):
            assert _pd.isna(actual), f'Для «{name}» {key} не определена: нет наблюдений для среднего.'
        else:
            assert not _pd.isna(actual) and close(actual, value, .000001), f'Для «{name}» {key} = {actual}, а нужно {value}. Проверяйте переданные анкеты и период заказов.'
```

### hint
Внутри: `clients = clean_clients(raw)`, затем выручка и заказы по гостям из `orders` и LEFT JOIN, как в шаге 4.

### hint
Возраст — как в шаге 3. Средняя выручка активного — `revenue` по маске `orders > 0`.

### solution
```python
import pandas as pd

SYNONYMS = {"соц. сети": "соцсети", "от друзей": "друзья", "проходил мимо": "мимо",
            "2гис": "карты", "яндекс карты": "карты"}

def clean_city(s):
    return (s.str.strip().str.lower().str.removeprefix("г.").str.strip()
             .replace({"екб": "екатеринбург"}).str.capitalize())

def clean_phone(s):
    digits = s.str.replace(r"\D", "", regex=True)
    ok = digits.str.fullmatch(r"[78]?\d{10}")      # 10 цифр или 11 с кодом 7/8
    return digits.where(ok).str[-10:]               # другие длины — пропуск, а не «похожий» номер

def clean_gender(s):
    return s.str.strip().str.lower().map({"м": "М", "муж": "М", "ж": "Ж", "жен": "Ж"})

def parse_birth(s):
    iso = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    ru = pd.to_datetime(s, format="%d.%m.%Y", errors="coerce")
    born = iso.fillna(ru)
    return born.where((2026 - born.dt.year - (born.dt.strftime('%m%d') > '1201')).between(14, 100))

def clean_bonus(s):
    b = pd.to_numeric(s.astype(str).str.replace(" ", ""), errors="coerce")
    return b.mask((b < 0) | (b > 10_000))

def clean_clients(raw):
    df = raw.drop_duplicates().copy()
    df["client_id"] = df["client_id"].str.strip().str.upper()
    df["name"] = df["name"].str.strip().str.capitalize()
    df["gender"] = clean_gender(df["gender"])
    df["birth_date"] = parse_birth(df["birth_date"])
    df["city"] = clean_city(df["city"])
    df["phone"] = clean_phone(df["phone"])
    df["signup_date"] = pd.to_datetime(df["signup_date"])
    df["bonus"] = clean_bonus(df["bonus"])
    df["source"] = df["source"].str.strip().str.lower().replace(SYNONYMS)
    return (df.sort_values("signup_date")
              .drop_duplicates(subset=["client_id"], keep="last")
              .reset_index(drop=True))

def report(raw, orders):
    clients = clean_clients(raw)
    stats = orders.groupby("client_id").agg(orders=("order_id", "count"), revenue=("amount", "sum"))
    guests = clients.merge(stats, on="client_id", how="left")
    guests[["orders", "revenue"]] = guests[["orders", "revenue"]].fillna(0)
    age = 2026 - guests["birth_date"].dt.year - (guests["birth_date"].dt.strftime("%m%d") > "1201")
    active = guests[guests["orders"] > 0]
    return {
        "clients": len(guests),
        "active_pct": round((guests["orders"] > 0).mean() * 100, 1),
        "median_age": age.median(),
        "avg_revenue_active": round(active["revenue"].mean(), 1),
    }

raw = pd.read_csv("clients_raw.csv", dtype={"phone": str})
orders = pd.read_csv("orders_3m.csv", parse_dates=["datetime"])
report(raw, orders)
```

### explain
Глава 3 пройдена. Теперь отчёт по гостям пересчитывается одной строкой на любой новой выгрузке: очистка, проверки и метрики собраны в функции. Следующая глава — исследовательский анализ и графики: научимся смотреть на распределения и связи глазами.
