---
revisions: {c1: loss-limit-25}
title: "Проект: новое обещание доставки"
lead: "В главе 4 опоздания чаще встречались у пеших курьеров. Теперь сеть «Зерно» проверяет новое обещание для адресов ближе 2 км. Примите решение для всей сети по опозданиям и выручке."
files: [ab_promise.csv]
recap:
  - "Анализ эксперимента начинают с проверки дизайна: SRM и то, что изменение действует ровно там, где задумано."
  - "Главная метрика отвечает на вопрос «сработало ли», защитные — «чем заплатили»."
  - "Для опозданий учитывают знак разницы B − A и p-value двустороннего z-теста."
  - "Сегменты, заданные заранее, — часть дизайна; найденные после теста — повод для нового теста."
  - "Решение — правило, записанное до анализа, плюс честный рассказ о неопределённости."
  - "Для выручки сравнивают неокруглённые границы интервала B − A с допустимой потерей."
---

## Задача

> С 1 по 21 декабря мы случайно назначали каждой сессии вариант A или B с равной вероятностью. Вариант B показывает 40 минут вместо 30 для адресов строго ближе 2 км. Для остальных адресов обещание одинаково в обоих вариантах. Стоит ли внедрить эту политику во всей сети?

Ближнюю зону определяет расстояние до адреса при показе обещания. Ровно 2 км входит в дальнюю зону. Тип транспорта записан после оформления заказа. Сессии без заказа тоже увидели обещание, и их нужно учесть при проверке дизайна и расчёте выручки. После показа срока клиент решает, оформлять ли заказ, поэтому состав заказов в A и B может различаться.

Данные `ab_promise.csv` синтетические. Одна строка соответствует одной сессии. В учебном расчёте считаем сессии независимыми. Постоянного ID гостя нет, поэтому нельзя измерить удержание, проверить закрепление варианта между визитами и учесть зависимость повторных сессий одного человека.

В каждой строке есть `session_id`, время сессии `ts`, `group`, `city`, `distance_km`, показанный срок `promise_min`, флаг заказа `ordered` (1/0) и `amount` в рублях (0 для сессии без заказа). У заказов также записаны тип курьера `courier`, минуты доставки `actual_min`, флаг опоздания `late` (1/0) и оценка `rating`, если клиент её поставил.

Для самостоятельной работы возьмите [шаблон статистического отчёта](../notebooks/ch05-project-template.ipynb) и [check_notebook.py](../notebooks/check_notebook.py). Положите [ab_promise.csv](../data/ab_promise.csv) в `data/` рядом с блокнотом. Перед передачей выполните **Restart Kernel and Run All Cells**, сохраните результаты и запустите `python check_notebook.py promise.ipynb --project ch05/09-project`. Команда сверяет расчёты и структуру отчёта. Смысл выводов и графики проверьте самостоятельно.

После последней ячейки кода в каждом разделе с заголовком `##` добавьте Markdown-ячейку. Напишите, что показал расчёт и как это влияет на решение. Если вы вынесли график или повторный расчёт в отдельный раздел, ему тоже нужен вывод. При смене данных обновите текстовые выводы.

## План до анализа

До открытия CSV и разбора запишите в блокноте единицу назначения, знаменатель каждой метрики, H₀ для опозданий, проверку дизайна, дату единственного анализа после 21 декабря и правило решения. Защитная граница установлена до эксперимента: **−10 ₽ на сессию** для разницы B − A.

**Проверка дизайна.** Сверьте число назначенных сессий с пропорцией 50/50 критерием χ² (проверка SRM), затем проверьте обещание в каждой сессии. При p SRM < 0.01 или ошибке в показе обещания — **не внедрять** и выяснить причину. Ровно 0.01 проходит проверку SRM.

**Главная метрика.** Сравните доли опозданий среди оформленных заказов всей сети. H₀ — доли в A и B равны. Заранее выбран двусторонний z-тест двух долей при α = 0.05. Снижение подтверждено, если p < 0.05 и разность B − A отрицательна.

**Защитная метрика.** Сравните среднюю выручку на назначенную сессию всей сети, включая сессии с нулевой выручкой. Для разницы B − A постройте 95 %-й интервал по нормальному приближению с выборочными дисперсиями. Сравните его исходные границы с −10 ₽. Округлите значения при выводе в отчёте.

Если дизайн прошёл проверку, примените правило:

- **Не внедрять**, если снижение опозданий не подтверждено или верхняя граница денежного интервала строго ниже −10 ₽.
- **Внедрять**, если снижение опозданий подтверждено и нижняя граница денежного интервала строго выше −10 ₽.
- **Неопределённо**, если снижение опозданий подтверждено, а денежный интервал содержит −10 ₽. Равенство любой границы интервала порогу тоже даёт этот вердикт.

Дизайн, опоздания и выручка (шаги 1, 2 и 5) дают данные для решения. Конверсия, оценки, города и график помогают его объяснить. Выполните шаги 1–7 и передайте руководителю три предложения:

1. Какое решение следует из правила.
2. На сколько изменились опоздания и какой денежный интервал получился в рублях на сессию относительно порога −10 ₽.
3. Кого описывает результат или какое ограничение влияет на следующий шаг.

В шаге 8 можно собрать расчёты в функцию `promise_report` и проверить решение на других выгрузках.

**До просмотра результата.** Другая команда до запуска выбрала допустимую потерю **25 ₽ на сессию**. Запишите в своих заметках, с какой границей интервала и каким числом вы сравните результат, если опоздания значимо снизятся. Для проекта кофеен продолжает действовать его первоначальный предел 10 ₽.

## Примените своё правило

::: quiz
В новом тесте распределение сессий между группами прошло проверку. Опоздания снизились на 10 п.п. (p < 0.001). Выручка на сессию изменилась на −8 ₽, 95%-й интервал B − A от −23 до +7 ₽. Допустимая потеря 25 ₽ согласована заранее. Выберите решение с обоснованием.

- [x] Внедрять, потому что весь интервал выше порога.
  > Верно. −23 ₽ выше −25 ₽. Интервал допускает снижение, но весь диапазон укладывается в заранее принятую границу. При исходном пределе 10 ₽ на тех же данных вывод был бы неопределённым.
- [ ] Пока неопределённо, потому что интервал включает ноль.
  > Ноль отвечает на вопрос о наличии изменения. Для решения этой команды сравните нижнюю границу интервала с допустимой потерей −25 ₽.
- [ ] Не внедрять, потому что средняя выручка упала на 8 ₽.
  > Точечная оценка показывает наблюдаемое изменение. Правило требует посмотреть, какую потерю ещё допускает нижняя граница интервала.
- [ ] Пока неопределённо, потому что возможна потеря больше 10 ₽.
  > Десять рублей были пределом команды кофеен. Для этого эксперимента до начала согласовали 25 ₽. Найдите соответствующую запись в своём плане.
:::

## Разберём вместе: главная метрика на салфетке

Разберём другой эксперимент на небольших числах. Из 100 доставок со старым обещанием опоздали 20, с новым — 10 из 100.

1. Доли опозданий равны 20 % и 10 %. Разница B − A составляет −10 процентных пунктов.
2. Стандартная ошибка разницы равна √(0.20 × 0.80 / 100 + 0.10 × 0.90 / 100) = 0.05.
3. Приближённый 95 %-й интервал для разницы равен −0.10 ± 1.96 × 0.05, то есть от −19.8 до −0.2 п.п.

Этот расчёт описывает опоздания в примере. Для решения о внедрении понадобится также интервал для выручки. Запишите правило, а затем откройте выгрузку «Зерна» и получите оба результата самостоятельно.

::: warn Типичные ошибки проекта
- **Опоздания по сессиям.** Доля опозданий считается среди **заказов** (`orders`), а не среди всех сессий — у сессий без заказа опоздания нет.
- **Конверсия только в целом.** Новый срок показали для адресов ближе 2 км. Конверсия этой зоны помогает понять, изменилось ли число заказов после показа.
- **Правило решения после результатов.** Оно зафиксировано заранее — им и пользуемся, даже если результат хочется трактовать иначе.
- **«Незначимо» = «безопасно».** p > 0.05 по выручке не исключает потерю; смотрим, где нижняя граница интервала относительно −δ.
- **Города без поправки.** Примените поправку Холма к четырём городским проверкам.
:::

Начиная со второго шага, перед задачей курс сам загружает `ab` (вся выгрузка) и `orders` (только сессии с заказом).

::: figure promise-denoms
Продолжение примера с двумя группами по 100 доставок. Пусть в A было 200 сессий, в B — 250, а выручка каждой группы составила 30 000 ₽. Проследите, почему при одинаковом числе заказов и одинаковой сумме получилась разная выручка на сессию.
:::

## После проекта

Сервис бронирования проверил более короткую форму оплаты. На каждого участника приходится одна сессия. Случайное назначение вариантов A и B и показ формы проверены, тест завершён в запланированный срок.

В итоговой таблице одна строка на вариант. Доля оплат — число оплат на все назначенные сессии. Для дохода на сессию учитывают и нулевые суммы. Все изменения рассчитаны как B − A.

| Показатель | A | B | 95%-й интервал изменения |
|---|---:|---:|---:|
| Доля оплат | 31 % | 33 % | от +1 до +3 п.п. |
| Доход на сессию | 175 ₽ | 170 ₽ | от −12 до +2 ₽ |

До запуска договорились переходить на B при подтверждённом росте доли оплат и достаточных основаниях исключить потерю дохода больше 10 ₽ на сессию. Рост доли оплат подтверждён.

Каким будет ваше решение для руководителя? Запишите его в двух-трёх предложениях и укажите числа, на которые опираетесь. Сохраните ответ до следующего вопроса.

<details>
<summary>Второй сценарий</summary>

У другого сервиса с такими же результатами до запуска согласовали допустимую потерю 15 ₽ на сессию. Остальные условия те же. Какое решение вы предложите ему? Можно ли первому сервису теперь принять тот же лимит и объявить эксперимент успешным? Объясните.

</details>

<details>
<summary>Сверить после обеих попыток</summary>

При лимите 10 ₽ данных пока недостаточно для перехода на B. Доля оплат выросла на 2 п.п., а денежный интервал от −12 до +2 ₽ на сессию захватывает предел −10 ₽.

При заранее установленном лимите 15 ₽ можно переходить на B. Рост доли оплат подтверждён, и нижняя граница −12 ₽ выше предела −15 ₽. Первый сервис применяет исходный лимит 10 ₽. Для решения с новым пределом сервису нужно согласовать его до просмотра результатов нового эксперимента.

</details>

## Практика

## task: design | Шаг 1. Проверка эксперимента | base

Перед расчётом эффектов загрузите `ab_promise.csv` (`ts` — датой) в `ab` и проверьте дизайн:

- `srm_p` — p-value проверки SRM на соответствие пропорции 50/50 по числу сессий в группах;
- `promise_ok` — `True`, если ближе 2 км **все** сессии группы A видели обещание 30 минут, а группы B — 40 минут;
- `far_same` — `True`, если в каждой сессии обеих групп обещание равно 45 минут при `2 <= distance_km < 5` и 60 минут при `distance_km >= 5`.

Посчитайте все три результата по прочитанным данным. Проверка повторит программу на копиях CSV с другим распределением сессий и ошибками показа обещания, в том числе в сессиях без заказа.

### setup
```python
import pandas as _pd0
import numpy as _np0
from scipy import stats as _st0
from statsmodels.stats.proportion import proportions_ztest as _z0
def _ref_ab():
    return _pd0.read_csv('ab_promise.csv', parse_dates=['ts'])
def _ref_share(x, flag):
    g = x.groupby('group')[flag].agg(['sum', 'size', 'mean'])
    a, b = g.loc['A'], g.loc['B']
    se = _np0.sqrt(a['mean'] * (1 - a['mean']) / a['size'] + b['mean'] * (1 - b['mean']) / b['size'])
    d = b['mean'] - a['mean']
    p = _z0([b['sum'], a['sum']], [b['size'], a['size']])[1]
    return a['mean'], b['mean'], d, d - 1.96 * se, d + 1.96 * se, p
```

### starter
```python
import pandas as pd
from scipy import stats
```

### check
```python
def _check_design(data, result):
    x = result('ab')
    assert isinstance(x, _pd0.DataFrame), 'Сохраните выгрузку в таблице ab.'
    if x.index.name == 'session_id':
        x = x.reset_index(drop='session_id' in x.columns)
    assert set(data.columns) <= set(x.columns), 'В ab нужны данные всей выгрузки.'
    assert _pd0.api.types.is_datetime64_any_dtype(x['ts']), 'Прочитайте ts как дату с parse_dates.'
    try:
        _pd0.testing.assert_frame_equal(
            x[data.columns].sort_values('session_id').reset_index(drop=True),
            data.sort_values('session_id').reset_index(drop=True),
            check_dtype=False,
        )
    except AssertionError:
        raise AssertionError('Сохраните в ab исходные данные всех сессий, включая сессии без заказа.') from None
    expected_srm = _st0.chisquare(data['group'].value_counts()).pvalue
    srm = result('srm_p')
    assert 0 <= srm <= 1, 'srm_p должен быть вероятностью от 0 до 1.'
    assert _np0.isclose(srm, expected_srm, rtol=1e-6, atol=0), 'Пересчитайте SRM по числу всех назначенных сессий A и B.'
    short = data[data['distance_km'] < 2]
    expected_short = short['group'].map({'A': 30, 'B': 40})
    promise_ok = result('promise_ok')
    assert isinstance(promise_ok, (bool, _np0.bool_)) and promise_ok == short['promise_min'].eq(expected_short).all(), 'Сверьте обещание с группой в каждой сессии ближней зоны, включая сессии без заказа.'
    far = data[data['distance_km'] >= 2]
    expected_far = _np0.where(far['distance_km'] < 5, 45, 60)
    far_same = result('far_same')
    assert isinstance(far_same, (bool, _np0.bool_)) and far_same == far['promise_min'].eq(expected_far).all(), 'Сверьте обещания в обеих дальних зонах A и B, включая сессии без заказа.'

a = _ref_ab()
_check_design(a, need)
# include-check: ch02_csv_replay.py
def _recheck_design(source):
    bands = _np0.select([a['distance_km'].lt(2), a['distance_km'].lt(5)], [0, 1], default=2)
    sample = a.assign(_band=bands).groupby(['group', '_band', 'ordered'], sort=False).head(4).copy()
    sample['promise_min'] = _np0.select(
        [sample['_band'].eq(0), sample['_band'].eq(1)],
        [sample['group'].map({'A': 30, 'B': 40}), 45],
        default=60,
    )
    no_order = sample['ordered'].eq(0)
    for group, short_wrong in (('A', 40), ('B', 30)):
        for band, wrong in enumerate((short_wrong, 60, 45)):
            other = sample.drop(columns='_band')
            idx = sample.index[sample['group'].eq(group) & sample['_band'].eq(band) & no_order][0]
            other.loc[idx, 'promise_min'] = wrong
            again = _replay_csv(source, {'ab_promise.csv': other})
            _check_design(other, again.__getitem__)
    other = sample.drop(columns='_band').drop(sample.index[sample['group'].eq('B') & no_order][:3])
    again = _replay_csv(source, {'ab_promise.csv': other})
    _check_design(other, again.__getitem__)

_recheck_design(_code)
```

### hint
Урок «A/B-тест: от дизайна до решения»: `stats.chisquare(ab["group"].value_counts()).pvalue`.

### hint
Проверка «все равны 30»: `(short.loc[short["group"] == "A", "promise_min"] == 30).all()`.

### solution
```python
import pandas as pd
from scipy import stats
ab = pd.read_csv("ab_promise.csv", parse_dates=["ts"])
srm_p = stats.chisquare(ab["group"].value_counts()).pvalue
short = ab[ab["distance_km"] < 2]
promise_ok = bool((short.loc[short["group"] == "A", "promise_min"] == 30).all()
                  and (short.loc[short["group"] == "B", "promise_min"] == 40).all())
far = ab[ab["distance_km"] >= 2]
far_same = bool((far["promise_min"] == far["distance_km"].map(lambda x: 45 if x < 5 else 60)).all())
```

### explain
Прежде чем считать эффект, убеждаемся, что тест вообще проверял то, что задумано: группы сбалансированы, изменение действует только там, где должно. Ошибка в настройке эксперимента обесценивает любой анализ.

## task: late | Шаг 2. Главная метрика: опоздания | base

Главная метрика — доля опозданий среди **заказов всей сети** (`ordered == 1`). Сохраните `late_a`, `late_b` (доли, 4 знака), `diff_pp` (B − A в п.п., 1 знак), `ci` — кортеж из нижней и верхней границ 95 %-го интервала разницы (нормальное приближение, п.п., 1 знак) и `p_late` — p-value двустороннего z-теста двух долей без округления. Для решения проверьте знак разницы до округления и сравните `p_late` с 0.05.

### setup
```python
import pandas as _pd0
import numpy as _np0
from scipy import stats as _st0
from statsmodels.stats.proportion import proportions_ztest as _z0
def _ref_ab():
    return _pd0.read_csv('ab_promise.csv', parse_dates=['ts'])
def _ref_share(x, flag):
    g = x.groupby('group')[flag].agg(['sum', 'size', 'mean'])
    a, b = g.loc['A'], g.loc['B']
    se = _np0.sqrt(a['mean'] * (1 - a['mean']) / a['size'] + b['mean'] * (1 - b['mean']) / b['size'])
    d = b['mean'] - a['mean']
    p = _z0([b['sum'], a['sum']], [b['size'], a['size']])[1]
    return a['mean'], b['mean'], d, d - 1.96 * se, d + 1.96 * se, p
ab = _ref_ab()
orders = ab[ab["ordered"] == 1]
```

### starter
```python
import numpy as np
from statsmodels.stats.proportion import proportions_ztest
# ab — вся выгрузка, orders — только сессии с заказом
```

### check
```python
def _check_late(orders, result):
    la, lb, d, lo, hi, p = _ref_share(orders, 'late')
    assert close(result('late_a'), round(la, 4)) and close(result('late_b'), round(lb, 4)), 'Найдите долю опозданий среди заказов отдельно в A и B.'
    assert close(result('diff_pp'), round(d * 100, 1)), 'Вычтите долю A из доли B и умножьте на 100.'
    c = tuple(result('ci'))
    assert len(c) == 2 and close(c[0], round(lo * 100, 1)) and close(c[1], round(hi * 100, 1)), 'Рассчитайте обе границы ДИ для разности B − A и переведите их в процентные пункты.'
    p_late = result('p_late')
    assert 0 <= p_late <= 1, 'p_late — вероятность от 0 до 1.'
    assert _np0.isclose(p_late, p, rtol=1e-6, atol=0), 'Сохраните p_late без округления. Для двустороннего z-теста используйте proportions_ztest или 2 * norm.sf(abs(z)).'

_check_late(_ref_ab().query('ordered == 1'), need)
# include-check: ch02_csv_replay.py
_other = _ref_ab()
_other['group'] = _other['group'].map({'A': 'B', 'B': 'A'})
_near = _other['distance_km'].lt(2)
_promised = _other.loc[_near, 'group'].map({'A': 30, 'B': 40})
_other.loc[_near, 'actual_min'] += _promised - _other.loc[_near, 'promise_min']
_other.loc[_near, 'promise_min'] = _promised
_other_orders = _other.query('ordered == 1')
_again = _replay_csv(_code, {'ab_promise.csv': _other}, ab=_other.copy(), orders=_other_orders.copy())
_check_late(_other_orders, _again.__getitem__)
```

### hint
Уроки «Доверительные интервалы» и «A/B-тест: от дизайна до решения». Для каждой группы найдите число заказов и число опозданий. Из долей и размеров групп получите стандартную ошибку разницы.

### hint
`late` равен 1 при опоздании и 0 при доставке в обещанный срок. В `proportions_ztest` передайте числа опоздавших и числа оформленных заказов в одном порядке групп.

### solution
```python
import numpy as np
from statsmodels.stats.proportion import proportions_ztest
g = orders.groupby("group")["late"].agg(["sum", "size", "mean"])
a, b = g.loc["A"], g.loc["B"]
late_a, late_b = round(a["mean"], 4), round(b["mean"], 4)
d = b["mean"] - a["mean"]
se = np.sqrt(a["mean"] * (1 - a["mean"]) / a["size"] + b["mean"] * (1 - b["mean"]) / b["size"])
diff_pp = round(d * 100, 1)
ci = (round((d - 1.96 * se) * 100, 1), round((d + 1.96 * se) * 100, 1))
z, p_late = proportions_ztest([b["sum"], a["sum"]], [b["size"], a["size"]])
g
```

### explain
При новом обещании доля опозданий среди оформленных заказов примерно вдвое ниже. Доля учитывает срок, который увидел клиент. На неё могли повлиять и более длительное обещание, и изменение состава заказов после показа срока. Оценку скорости курьеров пришлось бы строить по фактическим минутам на сопоставимых маршрутах.

## task: conversion | Шаг 3. Конверсия: откуда могут уйти деньги | base

Более долгое обещание может снизить число заказов. Сравните конверсию сессий в заказ (`ordered`) во всей сети, ближе 2 км и на расстоянии от 2 км включительно. Сохраните p-value z-тестов `p_all`, `p_short`, `p_far` и разницы B − A в п.п. с двумя знаками `d_all`, `d_short`, `d_far`.

### setup
```python
import pandas as _pd0
import numpy as _np0
from scipy import stats as _st0
from statsmodels.stats.proportion import proportions_ztest as _z0
def _ref_ab():
    return _pd0.read_csv('ab_promise.csv', parse_dates=['ts'])
def _ref_share(x, flag):
    g = x.groupby('group')[flag].agg(['sum', 'size', 'mean'])
    a, b = g.loc['A'], g.loc['B']
    se = _np0.sqrt(a['mean'] * (1 - a['mean']) / a['size'] + b['mean'] * (1 - b['mean']) / b['size'])
    d = b['mean'] - a['mean']
    p = _z0([b['sum'], a['sum']], [b['size'], a['size']])[1]
    return a['mean'], b['mean'], d, d - 1.96 * se, d + 1.96 * se, p
ab = _ref_ab()
orders = ab[ab["ordered"] == 1]
```

### starter
```python
import numpy as np
from statsmodels.stats.proportion import proportions_ztest
```

### check
```python
a = _ref_ab()
for nm, x in (('all', a), ('short', a[a['distance_km'] < 2]), ('far', a[a['distance_km'] >= 2])):
    _, _, d, _, _, p = _ref_share(x, 'ordered')
    assert close(need('p_' + nm), p, 6e-5), f'p_{nm} = {need("p_" + nm)}, а нужно около {p:.6f}.'
    assert close(need('d_' + nm), round(d * 100, 2)), f'd_{nm} = {need("d_" + nm)}, а нужно {round(d * 100, 2)}.'
```

### hint
Удобно написать маленькую функцию `test(x)`, которая возвращает разницу и p для таблицы `x`, и вызвать её трижды.

### hint
Зоны: `short = ab[ab["distance_km"] < 2]`, `far = ab[ab["distance_km"] >= 2]`. Внутри `test`: сводка `x.groupby("group")["ordered"].agg(["sum", "size", "mean"])` и `proportions_ztest`.

### solution
```python
import numpy as np
from statsmodels.stats.proportion import proportions_ztest

def test(x):
    g = x.groupby("group")["ordered"].agg(["sum", "size", "mean"])
    z, p = proportions_ztest([g.loc["B", "sum"], g.loc["A", "sum"]], [g.loc["B", "size"], g.loc["A", "size"]])
    return round((g.loc["B", "mean"] - g.loc["A", "mean"]) * 100, 2), p

d_all, p_all = test(ab)
d_short, p_short = test(ab[ab["distance_km"] < 2])
d_far, p_far = test(ab[ab["distance_km"] >= 2])
```

### explain
Ближе 2 км после назначения нового обещания реже оформляли заказы. На расстоянии от 2 км срок остался прежним, и данные совместимы с равной конверсией. Для различия эффектов между зонами нужен тест разницы эффектов. Ближнюю зону выбрали до эксперимента. Общий и дальний срезы служат диагностике. Если решение зависит от любой из нескольких проверок, заранее определите, как контролировать ошибку для всей группы сравнений.

## task: ratings | Шаг 4. Оценки гостей | base

Сравните оценки доставки (среди заказов с оценкой) в группах: средние `rating_a`, `rating_b` (2 знака), доли «не пятёрок» `low_a`, `low_b` (оценка ≤ 4, 3 знака) и `p_rating` — p-value теста Манна — Уитни.

### setup
```python
import pandas as _pd0
import numpy as _np0
from scipy import stats as _st0
from statsmodels.stats.proportion import proportions_ztest as _z0
def _ref_ab():
    return _pd0.read_csv('ab_promise.csv', parse_dates=['ts'])
def _ref_share(x, flag):
    g = x.groupby('group')[flag].agg(['sum', 'size', 'mean'])
    a, b = g.loc['A'], g.loc['B']
    se = _np0.sqrt(a['mean'] * (1 - a['mean']) / a['size'] + b['mean'] * (1 - b['mean']) / b['size'])
    d = b['mean'] - a['mean']
    p = _z0([b['sum'], a['sum']], [b['size'], a['size']])[1]
    return a['mean'], b['mean'], d, d - 1.96 * se, d + 1.96 * se, p
ab = _ref_ab()
orders = ab[ab["ordered"] == 1]
```

### starter
```python
import pandas as pd
from scipy import stats
```

### check
```python
o = _ref_ab().query('ordered == 1').dropna(subset=['rating'])
m = o.groupby('group')['rating'].mean()
low = o.assign(l=o['rating'] <= 4).groupby('group')['l'].mean()
assert close(need('rating_a'), round(m['A'], 2)) and close(need('rating_b'), round(m['B'], 2)), 'Средние оценки не совпадают.'
assert close(need('low_a'), round(low['A'], 3)) and close(need('low_b'), round(low['B'], 3)), 'Доли «не пятёрок» не совпадают.'
p = _st0.mannwhitneyu(o.loc[o['group'] == 'B', 'rating'], o.loc[o['group'] == 'A', 'rating']).pvalue
assert close(need('p_rating'), p, 6e-5), f'p_rating = {need("p_rating")}, а нужно около {p:.6f}.'
assert 0 <= need('p_rating') <= 1, 'p_rating должен быть вероятностью от 0 до 1.'
```

### hint
Урок «Статистические тесты: какой выбрать»: оценки порядковые — Манна — Уитни. Сначала `r = orders.dropna(subset=["rating"])`.

### hint
«Не пятёрка» — флаг `r["rating"] <= 4`, его среднее по группе — доля. Тест — `stats.mannwhitneyu(r.loc[r["group"] == "B", "rating"], r.loc[r["group"] == "A", "rating"]).pvalue`.

### solution
```python
import pandas as pd
from scipy import stats
r = orders.dropna(subset=["rating"])
m = r.groupby("group")["rating"].mean()
rating_a, rating_b = round(m["A"], 2), round(m["B"], 2)
low = (r["rating"] <= 4).groupby(r["group"]).mean()
low_a, low_b = round(low["A"], 3), round(low["B"], 3)
p_rating = stats.mannwhitneyu(r.loc[r["group"] == "B", "rating"], r.loc[r["group"] == "A", "rating"]).pvalue
```

### explain
Средняя оценка выросла с 4.46 до 4.64, доля «не пятёрок» упала с 36 % до 27 %, p ≈ 0.00007. Это оценки **ответивших**:709 из 1365 заказов A и 729 из 1301 B. Состав заказавших и ответивших мог измениться после назначения; вывод о всех сессиях или всех людях по этим оценкам не следует.

## task: money | Шаг 5. Деньги на сессию | plus

Сравните выручку в рублях на **все назначенные сессии всей сети**, включая нули. Сохраните `rev_a`, `rev_b` (1 знак), `p_rev` — p-value двустороннего t-теста Уэлча без округления и 95 %-й интервал разницы B − A по нормальному приближению в `rev_lo`, `rev_hi`. Используйте разность средних ± `1.96 * sqrt(var_A / n_A + var_B / n_B)` с выборочными дисперсиями (`ddof=1`). Оставьте исходные границы для сравнения с −10 ₽. Для руководителя можно округлить их в тексте.

### setup
```python
import pandas as _pd0
import numpy as _np0
from scipy import stats as _st0
from statsmodels.stats.proportion import proportions_ztest as _z0
def _ref_ab():
    return _pd0.read_csv('ab_promise.csv', parse_dates=['ts'])
def _ref_share(x, flag):
    g = x.groupby('group')[flag].agg(['sum', 'size', 'mean'])
    a, b = g.loc['A'], g.loc['B']
    se = _np0.sqrt(a['mean'] * (1 - a['mean']) / a['size'] + b['mean'] * (1 - b['mean']) / b['size'])
    d = b['mean'] - a['mean']
    p = _z0([b['sum'], a['sum']], [b['size'], a['size']])[1]
    return a['mean'], b['mean'], d, d - 1.96 * se, d + 1.96 * se, p
ab = _ref_ab()
orders = ab[ab["ordered"] == 1]
```

### starter
```python
import numpy as np
from scipy import stats
```

### check
```python
def _check_money(data, result):
    A = data.loc[data['group'].eq('A'), 'amount']
    B = data.loc[data['group'].eq('B'), 'amount']
    assert close(result('rev_a'), round(A.mean(), 1)) and close(result('rev_b'), round(B.mean(), 1)), 'Усредните amount отдельно в A и B по всем сессиям, включая нули.'
    p = result('p_rev')
    assert 0 <= p <= 1, 'p_rev должен быть вероятностью от 0 до 1.'
    assert _np0.isclose(p, _st0.ttest_ind(B, A, equal_var=False).pvalue, rtol=1e-6, atol=0), 'Сохраните p-value двустороннего теста Уэлча без округления.'
    se = _np0.sqrt(A.var(ddof=1) / len(A) + B.var(ddof=1) / len(B))
    diff = B.mean() - A.mean()
    lo, hi = result('rev_lo'), result('rev_hi')
    assert close(lo, diff - 1.96 * se, 1e-8) and close(hi, diff + 1.96 * se, 1e-8), 'Рассчитайте B − A ± 1.96 × SE на всех сессиях с ddof=1. Сохраните обе границы в рублях без округления.'

_check_money(_ref_ab(), need)
# include-check: ch02_csv_replay.py
_other = _ref_ab().iloc[:96].copy()
_other.loc[_other['group'].eq('B'), 'amount'] *= 2
_other_orders = _other.query('ordered == 1')
_again = _replay_csv(_code, {'ab_promise.csv': _other}, ab=_other.copy(), orders=_other_orders.copy())
_check_money(_other, _again.__getitem__)
```

### hint
Выберите `amount` из всей выгрузки `ab` отдельно для каждой группы. Размеры выборок для стандартной ошибки — числа сессий в группах.

### hint
У `Series.var()` по умолчанию `ddof=1`. Для массива NumPy укажите `var(ddof=1)`. У `stats.ttest_ind` задайте `equal_var=False` для теста Уэлча.

### solution
```python
import numpy as np
from scipy import stats
A = ab.loc[ab["group"] == "A", "amount"].to_numpy()
B = ab.loc[ab["group"] == "B", "amount"].to_numpy()
rev_a, rev_b = round(A.mean(), 1), round(B.mean(), 1)
p_rev = stats.ttest_ind(B, A, equal_var=False).pvalue
se = np.sqrt(A.var(ddof=1) / len(A) + B.var(ddof=1) / len(B))
rev_lo, rev_hi = B.mean() - A.mean() - 1.96 * se, B.mean() - A.mean() + 1.96 * se
```

### explain
Выручка на сессию в B ниже примерно на 13 ₽. Интервал от −28 до +2 ₽ допускает потерю больше 10 ₽ и захватывает сам порог, поэтому решение по правилу — «неопределённо». Если для нового этапа нужен интервал с половиной ширины 10 ₽, стандартная ошибка разницы должна быть около 10 / 1.96 ≈ 5.1 ₽. При σ около 350 ₽ в каждой группе ориентир составляет (350² + 350²) / 5.1² ≈ 9 400 сессий на группу. Объём, дату окончания и метод анализа нового этапа согласуют до просмотра его данных.

Значимый результат в одном сегменте и незначимый в другом не доказывают различия эффектов. Для такого вопроса оценивают контраст эффектов либо взаимодействие «вариант × сегмент»; поправка Холма решает другой вопрос — семейство отдельных проверок.

## task: cities | Шаг 6. Эффект по городам | plus

Проверьте, снижаются ли опоздания во всех городах. Для каждого города посчитайте долю опозданий среди заказов в A и B, разницу в п.п. и p-value z-теста. Соберите таблицу `by_city` со столбцами `late_a`, `late_b`, `diff_pp`, `p`, `p_holm` (p после поправки Холма). В `all_cities` — `True`, если после поправки эффект значим во всех городах. Доли и разницу округлять не обязательно — проверка примет и округлённые (доли — до 3 знаков, разницу — до 1), и точные значения; `p` и `p_holm` оставьте без округления.

### setup
```python
import pandas as _pd0
import numpy as _np0
from scipy import stats as _st0
from statsmodels.stats.proportion import proportions_ztest as _z0
def _ref_ab():
    return _pd0.read_csv('ab_promise.csv', parse_dates=['ts'])
def _ref_share(x, flag):
    g = x.groupby('group')[flag].agg(['sum', 'size', 'mean'])
    a, b = g.loc['A'], g.loc['B']
    se = _np0.sqrt(a['mean'] * (1 - a['mean']) / a['size'] + b['mean'] * (1 - b['mean']) / b['size'])
    d = b['mean'] - a['mean']
    p = _z0([b['sum'], a['sum']], [b['size'], a['size']])[1]
    return a['mean'], b['mean'], d, d - 1.96 * se, d + 1.96 * se, p
ab = _ref_ab()
orders = ab[ab["ordered"] == 1]
```

### starter
```python
import pandas as pd
from statsmodels.stats.proportion import proportions_ztest
from statsmodels.stats.multitest import multipletests
```

### check
```python
from statsmodels.stats.multitest import multipletests as _m
o = _ref_ab().query('ordered == 1')
rows = {}
for c, x in o.groupby('city'):
    la, lb, d, _, _, p = _ref_share(x, 'late')
    rows[c] = (la, lb, d * 100, p)
ph = _m([v[3] for v in rows.values()], method='holm')[1]
t = need('by_city', _pd0.DataFrame)
if 'city' in t.columns:
    t = t.set_index('city')
assert t.columns.is_unique and set(t.columns) == {'late_a', 'late_b', 'diff_pp', 'p', 'p_holm'}, f'Нужны столбцы late_a, late_b, diff_pp, p, p_holm, в любом порядке. Сейчас: {list(t.columns)}.'
assert t.index.is_unique and set(t.index) == set(rows), 'Соберите по одной строке для каждого города из столбца city. Проверьте пропущенные и повторяющиеся города.'
for (c, v), h in zip(rows.items(), ph):
    assert close(t.loc[c, 'late_a'], v[0], 1e-3) and close(t.loc[c, 'late_b'], v[1], 1e-3), f'{c}: доли не совпадают.'
    assert close(t.loc[c, 'diff_pp'], v[2], 0.06), f'{c}: diff_pp не совпадает.'
    assert 0 <= t.loc[c, 'p'] <= 1 and _np0.isclose(t.loc[c, 'p'], v[3], rtol=1e-6, atol=0), f'{c}: пересчитайте исходное p-value до поправки Холма.'
    assert _np0.isclose(t.loc[c, 'p_holm'], h, rtol=1e-6, atol=0), f'{c}: примените поправку Холма к исходным p и сохраните p_holm без округления.'
assert need('all_cities') == bool((ph < 0.05).all())
```

### hint
Урок «Ловушки статистики», задача «Города после теста» — тот же цикл, только метрика `late` и данные `orders`.

### hint
Поправка — `multipletests(by_city["p"], method="holm")[1]` во второй столбец; `all_cities = bool((by_city["p_holm"] < 0.05).all())`.

### solution
```python
import pandas as pd
from statsmodels.stats.proportion import proportions_ztest
from statsmodels.stats.multitest import multipletests
rows = []
for city, x in orders.groupby("city"):
    g = x.groupby("group")["late"].agg(["sum", "size", "mean"])
    z, p = proportions_ztest([g.loc["B", "sum"], g.loc["A", "sum"]], [g.loc["B", "size"], g.loc["A", "size"]])
    rows.append({"city": city, "late_a": g.loc["A", "mean"], "late_b": g.loc["B", "mean"],
                 "diff_pp": (g.loc["B", "mean"] - g.loc["A", "mean"]) * 100, "p": p})
by_city = pd.DataFrame(rows).set_index("city")
by_city["p_holm"] = multipletests(by_city["p"], method="holm")[1]
all_cities = bool((by_city["p_holm"] < 0.05).all())
by_city.round(4)
```

### explain
Здесь сегменты подтверждают общий вывод, а не ищут неожиданный: эффект большой, и его хватает, чтобы быть значимым даже в маленьких городах после поправки. Так выглядит устойчивый результат.

## task: chart | Шаг 7. График для руководителя | plus

Для вопроса о разнице групп дополнительно приведите рассчитанный интервал B−A в тексте блокнота; отдельные усы Уилсона относятся к каждой доле.

Нарисуйте два графика рядом. Слева — доля опозданий среди заказов всей сети в A и B, справа — конверсия сессий ближе 2 км. На каждом столбце покажите процент с одним знаком и «усы» 95 %-го интервала Уилсона (`yerr` в `ax.bar`). В каждом заголовке сформулируйте наблюдение.

### setup
```python
import pandas as _pd0
import numpy as _np0
from scipy import stats as _st0
from statsmodels.stats.proportion import proportions_ztest as _z0
def _ref_ab():
    return _pd0.read_csv('ab_promise.csv', parse_dates=['ts'])
def _ref_share(x, flag):
    g = x.groupby('group')[flag].agg(['sum', 'size', 'mean'])
    a, b = g.loc['A'], g.loc['B']
    se = _np0.sqrt(a['mean'] * (1 - a['mean']) / a['size'] + b['mean'] * (1 - b['mean']) / b['size'])
    d = b['mean'] - a['mean']
    p = _z0([b['sum'], a['sum']], [b['size'], a['size']])[1]
    return a['mean'], b['mean'], d, d - 1.96 * se, d + 1.96 * se, p
ab = _ref_ab()
orders = ab[ab["ordered"] == 1]
```

### starter
```python
import numpy as np
import matplotlib.pyplot as plt
from statsmodels.stats.proportion import proportion_confint
```

### check
```python
# include-check: ch05_plot_identity.py
from statsmodels.stats.proportion import proportion_confint as _pc
_o = _ref_ab().query('ordered == 1')
_s = _ref_ab().query('distance_km < 2')
assert len(figs) == 1 and len(figs[0].axes) == 2, 'Два графика рядом: plt.subplots(1, 2).'
for _ax, _data, _column in zip(figs[0].axes, (_o, _s), ('late', 'ordered')):
    _g = _data.groupby('group')[_column].agg(['sum', 'size', 'mean'])
    _lo, _hi = _pc(_g['sum'], _g['size'], method='wilson')
    _want = {name: (row['mean'] * 100, low * 100, high * 100) for (name, row), low, high in zip(_g.iterrows(), _lo, _hi)}
    _ticks = _category_ticks(_ax, _g.index)
    _bars = [p for p in _ax.patches if _artist_visible(p) and _color_visible(p.get_facecolor()) and p.get_width() > 0]
    assert len(_bars) == 2, 'Для каждой группы нужен видимый столбец.'
    for _x, _name in _ticks:
        _height, _low, _high = _want[_name]
        _bar_points = [_p.get_transform().transform([[.5, 0], [.5, 1]]) for _p in _bars]
        _expected = _np.array([[_x, _ax.transData.transform((0, 0))[1]], [_x, _ax.transData.transform((0, _height))[1]]])
        assert any(_np.allclose(_points, _expected, rtol=0, atol=1e-5) for _points in _bar_points), f'{_name}: высота столбца должна соответствовать фактической подписи группы на оси X.'
        assert _has_interval(_ax, _visible_interval_segments(_ax), _x, _low, _high), f'{_name}: нужны видимые усы 95% интервала Уилсона этой группы.'
    _labels = [t for t in _ax.texts if _artist_visible(t) and t.get_text().strip()]
    assert len(_labels) == 2, 'Подпишите значение на каждом столбце.'
    _seen = set()
    for _text in _labels:
        _name = _text_group(_text, _ticks)
        assert _name not in _seen, 'Каждому столбцу нужна собственная подпись значения.'
        _seen.add(_name)
        _value = float(_text.get_text().replace('%', '').strip())
        assert close(_value, _want[_name][0], .051), f'{_name}: подпись должна показывать процент этой группы.'
    assert _ax.get_title().strip(), 'Добавьте заголовок-вывод.'
```

### hint
Усы на столбцах рисуют так же, как в задаче «Интервалы на графике» урока «Доверительные интервалы»: `yerr` — расстояния от вершины вниз и вверх. Для каждого графика: `g = x.groupby("group")[col].agg(["sum", "size", "mean"])`, `lo, hi = proportion_confint(g["sum"], g["size"], method="wilson")`.

### hint
`bars = ax.bar(g.index, g["mean"] * 100, yerr=[(g["mean"] - lo) * 100, (hi - g["mean"]) * 100], capsize=6)`, затем `ax.bar_label(bars, fmt="%.1f")`.

### solution
```python
import numpy as np
import matplotlib.pyplot as plt
from statsmodels.stats.proportion import proportion_confint

def panel(ax, x, col, title):
    g = x.groupby("group")[col].agg(["sum", "size", "mean"])
    lo, hi = proportion_confint(g["sum"], g["size"], method="wilson")
    bars = ax.bar(g.index, g["mean"] * 100, yerr=[(g["mean"] - lo) * 100, (hi - g["mean"]) * 100],
                  capsize=6, color=["lightgray", "tab:blue"])
    ax.bar_label(bars, fmt="%.1f", padding=8)
    ax.set_ylabel("%")
    ax.set_title(title)
    ax.spines[["top", "right"]].set_visible(False)

fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
panel(axes[0], orders, "late", "Опозданий вдвое меньше")
panel(axes[1], ab[ab["distance_km"] < 2], "ordered", "До 2 км заказывают чуть реже")
fig.tight_layout()
```

### explain
На графике видны доли опозданий среди заказов всей сети и конверсия сессий ближе 2 км. «Усы» показывают неопределённость каждой доли. Для вывода о различии групп используйте интервал и тест разницы B − A. В заголовке сформулируйте наблюдение, например «Опозданий вдвое меньше».

## task: decision | Шаг 8. Решение в функции | star

Допустимая потеря выручки — 10 ₽ на сессию. Какую нижнюю границу вы сравните с −10 ₽ и какую покажете руководителю? Например, −9,96 и −10,04 ₽ в отчёте обе выглядят как −10,0 ₽. Сохраните в блокноте неокруглённые границы интервала рядом с решением. Сравните их с порогом и затем округлите поля итогового словаря для вывода. Так по сохранённому анализу можно проверить, почему одинаковые подписи привели к разным решениям.

Напишите `promise_report(ab)` для повторного расчёта. Считайте, что показ обещаний проверен в шаге 1. Функция принимает выгрузку эксперимента и возвращает словарь. Во всех трёх полях p-value сохраняйте полную точность:

- `"srm_ok"` — p SRM не меньше 0.01;
- `"late_diff_pp"` и `"late_p"` — изменение доли опозданий среди заказов (B − A, п.п., 1 знак) и p-value;
- `"conv_short_diff_pp"` и `"conv_short_p"` — изменение конверсии ближе 2 км (п.п., 2 знака) и p-value;
- `"rev_diff"` и `"rev_p"` — изменение выручки на сессию (₽, 1 знак) и p-value Уэлча;
- `"rev_lo"` и `"rev_hi"` — границы 95 %-го интервала разницы по нормальному приближению. К исходной разности средних прибавьте и вычтите `1.96 × se`, где `se = √(var_A / n_A + var_B / n_B)`. В словаре покажите границы в рублях с одним знаком;
- `"decision"` по правилу с δ = 10 ₽:
  - `"не внедрять"` — p SRM < 0.01, снижение опозданий не подтверждено по правилу проекта либо `rev_hi < −10`;
  - `"внедрять"` — SRM в порядке, снижение опозданий подтверждено и `rev_lo > −10`;
  - `"неопределённо"` — SRM в порядке, снижение опозданий подтверждено, а денежный интервал содержит −10 ₽, включая равенство на концах.

Проверьте функцию на полной выгрузке и отдельно на каждом городе. В этих входах есть A и B, заказы обеих групп и сессии ближней зоны обеих групп. Перед срезом сначала убедитесь, что все группы, необходимые для метрик отчёта, представлены.

### setup
```python
import pandas as _pd0
import numpy as _np0
from scipy import stats as _st0
from statsmodels.stats.proportion import proportions_ztest as _z0
def _ref_ab():
    return _pd0.read_csv('ab_promise.csv', parse_dates=['ts'])
def _ref_share(x, flag):
    g = x.groupby('group')[flag].agg(['sum', 'size', 'mean'])
    a, b = g.loc['A'], g.loc['B']
    se = _np0.sqrt(a['mean'] * (1 - a['mean']) / a['size'] + b['mean'] * (1 - b['mean']) / b['size'])
    d = b['mean'] - a['mean']
    p = _z0([b['sum'], a['sum']], [b['size'], a['size']])[1]
    return a['mean'], b['mean'], d, d - 1.96 * se, d + 1.96 * se, p
```

### starter
```python
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest

def promise_report(ab):
    ...

promise_report(pd.read_csv("ab_promise.csv", parse_dates=["ts"]))
```

### check
```python
a = _ref_ab()
f = need('promise_report')
def _w(x):
    srm = _st0.chisquare(x['group'].value_counts()).pvalue
    _, _, dl, _, _, pl = _ref_share(x[x['ordered'] == 1], 'late')
    _, _, dc, _, _, pc = _ref_share(x[x['distance_km'] < 2], 'ordered')
    A, B = x.loc[x['group'] == 'A', 'amount'], x.loc[x['group'] == 'B', 'amount']
    pr = _st0.ttest_ind(B, A, equal_var=False).pvalue
    rd = B.mean() - A.mean()
    se = _np0.sqrt(A.var() / len(A) + B.var() / len(B))
    lo, hi = rd - 1.96 * se, rd + 1.96 * se
    if srm < 0.01 or not (pl < 0.05 and dl < 0) or hi < -10:
        dec = 'не внедрять'
    elif lo > -10:
        dec = 'внедрять'
    else:
        dec = 'неопределённо'
    return {'srm_ok': bool(srm >= 0.01), 'late_diff_pp': round(dl * 100, 1), 'late_p': pl, 'conv_short_diff_pp': round(dc * 100, 2),
            'conv_short_p': pc, 'rev_diff': round(rd, 1), 'rev_p': pr, 'rev_lo': round(lo, 1), 'rev_hi': round(hi, 1), 'decision': dec}
def _scaled(k):
    x = a.copy()
    x.loc[x['group'] == 'B', 'amount'] = (x.loc[x['group'] == 'B', 'amount'] * k).round()
    return x
def _near_revenue_limit(target, lower):
    # Scale only money in an isolated frame; zeros and group assignment remain.
    from scipy.optimize import brentq as _root
    x = a.copy()
    x['amount'] = x['amount'].astype(float)
    A = x.loc[x['group'] == 'A', 'amount']
    B = x.loc[x['group'] == 'B', 'amount']
    def endpoint(k):
        d = k * B.mean() - A.mean()
        se = _np0.sqrt(A.var() / len(A) + k*k * B.var() / len(B))
        return d + (-1 if lower else 1) * 1.96 * se
    k = _root(lambda k: endpoint(k) - target, 0.1, 3)
    x.loc[x['group'] == 'B', 'amount'] *= k
    return x
def _match_short_zone(x):
    ordered = x['ordered'].eq(1)
    x['promise_min'] = x['group'].map({'A': 30, 'B': 40})
    x['late'] = x['late'].where(ordered)
    x['actual_min'] = x['promise_min'] + 2 * x['late'] - 1
    x['courier'] = _np0.where(ordered, 'пеший', None)
    x['rating'] = x['rating'].where(ordered)
    return x
_late_boundary = a.iloc[:4000].copy()
_late_boundary['group'] = ['A'] * 2000 + ['B'] * 2000
_late_boundary['ordered'] = ([1] * 1000 + [0] * 1000) * 2
_late_boundary['distance_km'] = 1.0
_late_boundary['late'] = [1] * 162 + [0] * 1838 + [1] * 131 + [0] * 1869
_late_boundary['amount'] = _np0.r_[_np0.tile([100., 102.], 500), _np0.zeros(1000), _np0.tile([101., 103.], 500), _np0.zeros(1000)]
_match_short_zone(_late_boundary)
assert .04995 < _w(_late_boundary)['late_p'] < .05
def _with_late_counts(count_a, count_b):
    x = _late_boundary.copy()
    x['late'] = _np0.nan
    for group, count in (('A', count_a), ('B', count_b)):
        ordered = x['group'].eq(group) & x['ordered'].eq(1)
        x.loc[ordered, 'late'] = (_np0.arange(ordered.sum()) < count).astype(float)
    return _match_short_zone(x)
_late_uncertain = _with_late_counts(162, 161)
_late_higher = _with_late_counts(131, 162)
_bad_srm = a[(a['group'] == 'B') | (a.index % 2 == 0)].copy()
_bad_srm['amount'] = _bad_srm['amount'].astype(float)
_bad_srm.loc[_bad_srm['group'] == 'B', 'amount'] *= 1.5
def _at_limit(amount_a, amount_b):
    # The two sample variance contributions are 400 and 225, so 1.96 × SE is exactly 49.
    x = a.iloc[:8].copy()
    x['group'] = ['A'] * 4 + ['B'] * 4
    x['distance_km'] = 1.
    x['amount'] = amount_a + amount_b
    x['ordered'] = x['amount'].gt(0).astype(int)
    x['late'] = (x['group'] == 'A').astype(float).where(x['ordered'] == 1)
    return _match_short_zone(x)
_at_lo = _at_limit([0., 0., 0., 80.], [44., 44., 44., 104.])
_at_hi = _at_limit([64., 64., 64., 124.], [0., 0., 0., 80.])
_cases = ((a, 'весь тест'), (a[a['city'] == 'Казань'], 'только Казань'),
          (_scaled(0.7), 'выручка B упала на 30 %'), (_scaled(1.15), 'выручка B выросла на 15 %'),
          (_near_revenue_limit(-9.96, True), 'нижняя граница −9.96 до округления'),
          (_near_revenue_limit(-10.04, True), 'нижняя граница −10.04 до округления'),
          (_near_revenue_limit(-9.96, False), 'верхняя граница −9.96 до округления'),
          (_near_revenue_limit(-10.04, False), 'верхняя граница −10.04 до округления'),
          (_late_boundary, 'p опозданий чуть ниже 0.05 до округления'),
          (_late_uncertain, 'при благоприятных деньгах снижение опозданий не подтверждено'),
          (_late_higher, 'при благоприятных деньгах доля опозданий значимо выросла'),
          (_bad_srm, 'при нарушении SRM остановитесь даже при благоприятных метриках'),
          (_at_lo, 'нижняя граница равна −10'), (_at_hi, 'верхняя граница равна −10'))
assert {_w(x)['decision'] for x, _ in _cases} == {'внедрять', 'не внедрять', 'неопределённо'}
assert _w(_late_boundary)['decision'] == 'внедрять'
assert all(_w(x)['decision'] == 'не внедрять' for x in (_late_uncertain, _late_higher))
assert all(_w(x)['decision'] == 'неопределённо' for x in (_at_lo, _at_hi))
for x, name in _cases:
    got, want = f(x.copy()), _w(x)
    for k, v in want.items():
        assert k in got, f'Нет ключа {k!r}.'
        if isinstance(v, (str, bool)):
            ok = got[k] == v
        elif k.endswith('_p'):
            ok = _np0.isclose(got[k], v, rtol=1e-6, atol=0)
        else:
            ok = close(got[k], v, 0.051 if k in ('rev_lo', 'rev_hi') else 1e-6)
        assert ok, f'{name}: {k} = {got[k]!r}, а нужно {v!r}.'
```

### hint
Внутри — шаги 2, 3 и 5. Удобно завести вспомогательную функцию для разницы долей и p.

### hint
Решение — цепочка `if / elif / else`: сначала «не внедрять» (SRM, опоздания не снизились или `rev_hi < -10`), потом «внедрять» (`rev_lo > -10`), остальное — «неопределённо».

### solution
```python
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest

def share_test(x, col):
    g = x.groupby("group")[col].agg(["sum", "size", "mean"])
    z, p = proportions_ztest([g.loc["B", "sum"], g.loc["A", "sum"]], [g.loc["B", "size"], g.loc["A", "size"]])
    return g.loc["B", "mean"] - g.loc["A", "mean"], p

def promise_report(ab):
    srm_p = stats.chisquare(ab["group"].value_counts()).pvalue
    late_d, late_p = share_test(ab[ab["ordered"] == 1], "late")
    conv_d, conv_p = share_test(ab[ab["distance_km"] < 2], "ordered")
    A = ab.loc[ab["group"] == "A", "amount"]
    B = ab.loc[ab["group"] == "B", "amount"]
    rev_d = B.mean() - A.mean()
    rev_p = stats.ttest_ind(B, A, equal_var=False).pvalue
    se = np.sqrt(A.var() / len(A) + B.var() / len(B))
    rev_lo, rev_hi = rev_d - 1.96 * se, rev_d + 1.96 * se
    DELTA = 10  # допустимое снижение выручки на сессию, ₽ — зафиксировано до теста
    if srm_p < 0.01 or not (late_p < 0.05 and late_d < 0) or rev_hi < -DELTA:
        decision = "не внедрять"
    elif rev_lo > -DELTA:
        decision = "внедрять"
    else:
        decision = "неопределённо"
    return {
        "srm_ok": bool(srm_p >= 0.01),
        "late_diff_pp": round(late_d * 100, 1), "late_p": late_p,
        "conv_short_diff_pp": round(conv_d * 100, 2), "conv_short_p": conv_p,
        "rev_diff": round(rev_d, 1), "rev_p": rev_p,
        "rev_lo": round(rev_lo, 1), "rev_hi": round(rev_hi, 1),
        "decision": decision,
    }

promise_report(pd.read_csv("ab_promise.csv", parse_dates=["ts"]))
```

### explain
Передайте руководителю решение по записанному правилу. Назовите разницу в опозданиях, интервал изменения выручки и его положение относительно допустимой потери. Если понадобится ещё один этап, заранее запишите его объём, дату окончания и метод анализа. В следующей главе вы построите первую модель прогноза.
