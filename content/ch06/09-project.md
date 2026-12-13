---
revisions: {c1: retention-budget-v2}
title: "Проект: кто из гостей уйдёт"
lead: "Отдел лояльности «Зерна» может предложить бонус 10 % гостей. Постройте прогноз оттока, сравните две очереди при одинаковом бюджете и решите, какой список подготовить для пилота."
files: [guests_churn.csv, guests_churn_dates.csv, guests_current.csv]
recap:
  - "Проект ML начинается не с модели, а с вопроса: что предсказываем, к какому моменту и какие данные известны в этот момент."
  - "Пропуск — тоже информация: средний чек пуст, потому что визитов не было, для модели можно использовать 0 как технический код вместе с признаком отсутствия визитов. Средний чек без покупок по-прежнему не определён."
  - "Подозрительно высокое качество — повод искать утечку: признак, который становится известен вместе с ответом или после него."
  - "Схема: отложить тест (stratify), выбрать модель и настройки кросс-валидацией на обучающей части, один раз проверить на тесте."
  - "Для accuracy сравниваем прогнозы по всем гостям. Для акции считаем будущие уходы в очередях одинакового размера."
  - "Прогноз риска помогает выбрать гостей. Эффект предложения измеряют в рандомизированном эксперименте."
---

## Задача

Файлы проекта синтетические. Даты задают учебный сценарий: по историческому срезу с известным исходом мы учимся применять модель к новым кандидатам.

> Мы хотим запустить акцию удержания: гостям, которые скорее всего перестанут к нам ходить, отправить бонус на следующий визит. Бюджет — на 10 % гостей. Сейчас мы считаем гостя «уходящим», если он не был у нас больше 45 дней, но к этому моменту возвращать его, кажется, поздно. Можно ли заранее найти тех, кто уйдёт, и насколько такой список лучше нашего правила?

В самостоятельном блокноте начните с разбиения октябрьских гостей по ID на обучающую и отложенную части. Размер теста — 25 %, random_state=42, стратификация по churned. На всей выгрузке проверьте схему, ключи и пропуски. Связь признаков с оттоком исследуйте на обучающей части. Сохраните тестовые исходы для одной оценки после выбора модели. В карточках look и missing описательные расчёты по полной выгрузке заданы заранее.

Данные — `guests_churn.csv`: исторический срез по гостям с картой лояльности на 1 октября и созревший итог следующих 60 дней. В `guests_churn_dates.csv` по guest_id зафиксированы срез 2026-10-01, окно цели `[2026-10-01, 2026-11-30)` и доступность метки 2026-11-30. Флаг блокировки из этой выгрузки тоже доступен с 30 ноября. Для решения на 1 октября подходят только известные к этому дню поля.

В `guests_current.csv` дан отдельный синтетический пул кандидатов на 1 декабря с другими `guest_id`. Декабрьские профили сгенерированы по образцу исторических. Тут можно применить обученную модель. Чтобы узнать, кто из декабрьских кандидатов ушёл, нужны визиты за окно [1 декабря, 30 января). Метка за полные 60 дней созреет 30 января 2027 года.

Столбцы: `guest_id`, `city`, `tenure_months` — сколько месяцев гость с нами, `app` — пользуется ли приложением (1/0), `visits_90d` — визитов за последние 90 дней, `days_since_last` — дней с последнего визита, `avg_check` — средний чек за 90 дней, `delivery_share` — доля заказов с доставкой, `fav_category` — что чаще берёт (кофе / не кофе / еда), `promo_used` — сколько раз пользовался акциями, `complaints` — число жалоб, `card_blocked` — заблокирована ли карта (1/0; статус взят в конце окна наблюдения и часто совпадает с отсутствием визитов). Целевой признак `churned` — не пришёл ни разу за 60 дней после среза (1/0).

::: figure churn-timeline
Как устроен срез: признаки собраны за 90 дней до 1 октября, ответ — что гость делал следующие 60 дней. Всё, что заполняется после среза, в признаки брать нельзя — даже если столбец лежит в той же таблице.
:::

## Разберём вместе: как распознать утечку до обучения

Диагностику шага 3 проводим только внутри обучающей части; финальные ID из шага 4 в неё не входят. Шаг 3 — самый коварный в проекте, поэтому разберём логику заранее на выдуманном признаке. Пусть в таблице есть столбец «анкета удалена» (1/0) — гость попросил стереть свои данные. Посмотрим на маленькую сводку:

| анкета удалена | гостей | ушли |
|---|---|---|
| 0 | 90 | 8 |
| 1 | 10 | 10 |

1. Доля ухода при 0: 8 / 90 ≈ 9 %; при 1: 10 / 10 = **100 %**. Признак идеально отделяет часть ушедших.
2. Вопрос не «сильный ли признак», а **когда он становится известен**. Анкету удаляют, когда гость решил с нами расстаться, — то есть после ухода или вместе с ним.
3. В момент, когда отдел лояльности решает, кому дать бонус, у уходящего гостя анкета ещё на месте. Значит, в прогнозе признак всегда будет 0, а модель, которая на нём выросла, ошибётся.

Что получилось: «подозрительно хорошая» доля (здесь 100 %; похожую картину на настоящем столбце вы встретите в шаге 3) — повод спросить, откуда взялся столбец и когда он заполняется. Метрики утечку не покажут — на тесте она выглядит как отличная модель.

## Самостоятельный отчёт

Скачайте [шаблон проекта](../notebooks/ch06-project-template.ipynb) и [check_notebook.py](../notebooks/check_notebook.py). Сохраните копию шаблона как `churn.ipynb`. Положите три CSV с данными в папку `data/` рядом с блокнотом. В карточках 5–8 основная метрика — accuracy, доля правильных ответов. Для отчёта о рассылке критерий — число будущих уходов среди выбранных гостей при одинаковом бюджете.

1. **До первого `fit`.** Запишите, что будете сравнивать, как разрешите ничью между моделями и какого преимущества над давностью ждёте, чтобы рекомендовать модель для пилота. Укажите действие при ничьей с правилом или проигрыше. Порог `days_since_last > 45` даёт ответ «уйдёт» для расчёта accuracy. Для очереди упорядочьте весь пул по давности визита и заполните все места, даже если порог преодолели меньше 10 % гостей.
2. **Выбор внутри обучающих 1 800 гостей.** Используйте одни и те же пять частей `KFold(n_splits=5, shuffle=True, random_state=42)` для деревьев всех глубин от 1 до 10, леса, логистической регрессии из шага 7 и очереди по давности. На каждой проверочной части из 360 гостей возьмите ровно 36 мест по убыванию риска или давности. При равном балле первым идёт меньший `guest_id`. В каждом фолде определите столбцы флагов по его обучающим строкам, затем приведите к ним проверочную часть. Сложите число найденных уходов по пяти частям и зафиксируйте выбор модели и настроек по 180 местам до открытия тестовых исходов.
3. **Одна финальная оценка на историческом срезе.** Для выбранной модели определите схему признаков по всем 1 800 обучающим гостям и обучите её на этих строках. На отложенных 600 гостях составьте две очереди по 60 мест. По октябрьским меткам покажите число уходов и долю уходов в каждой очереди. Укажите решение о пилоте по заранее записанному правилу. Настройки модели после проверки зафиксированы.
4. **Выдача на 1 декабря.** Отсортируйте декабрьских кандидатов способом, который вы рекомендуете для возможного пилота. Для прогноза используйте ту же обученную модель и её схему признаков. Сохраните первые 240 ID по порядку в `guests_for_campaign.csv` с одним столбцом `guest_id`. В срезе уже есть признаки на дату решения. Исход окна станет известен позже. Для оценки эффекта бонуса заранее определите срок и метрику, случайно назначьте части отобранных гостей бонус, остальных оставьте в контроле и сравните доли вернувшихся.

После расчётов добавьте выводы в Markdown и выполните **Restart Kernel and Run All Cells**. Сохраните блокнот с выводами и запустите `python check_notebook.py churn.ipynb` для проверки структуры и чистого запуска. Вручную сверьте две исторические очереди и `guests_for_campaign.csv`. Проверьте размер, уникальность и принадлежность ID нужному срезу, порядок, последнее место при ничьей и подсчёт уходов только на истории.

## План карточек

1. Осмотреть данные и долю ушедших.
2. Разобраться с пропусками среднего чека.
3. Проверить признаки на утечку.
4. Собрать признаки и отложить тест.
5. Базовая модель и правило «45 дней».
6. Дерево: подбор глубины кросс-валидацией.
7. Лес и логистическая регрессия по accuracy.
8. Accuracy леса на финальном тесте.
9. Историческое сравнение очередей и декабрьская выдача.
10. Тихий риск: кого правило не видит.

Начиная с пятого шага, перед задачей курс сам готовит `g` (с заполненным `avg_check`), `X`, `y`, `X_train`, `X_test`, `y_train`, `y_test` — как в шаге 4 — и фолды `kf = KFold(n_splits=5, shuffle=True, random_state=42)`.

::: tip
Это повторение всей главы: урок «Честное сравнение моделей» — схема валидации, уроки «Категориальные признаки и утечки», «Случайный лес» и «Логистическая регрессия и вероятности» — признаки, лес и логистическая регрессия. В подсказках указано, на какой урок опирается шаг.
:::

::: warn Типичные ошибки проекта
- **Пустой чек заменён средним.** Пропуск здесь означает «визитов не было», для модели 0 служит техническим кодом при известном нуле визитов, а не наблюдаемым средним чеком.
- **Признак-следствие.** Всё, что заполняется после ухода, — вон из `X`, как бы хорошо оно ни предсказывало.
- **Модель выбрана по тесту.** Выбор — по кросс-валидации на train, тест — один раз.
- **Отчёт одной accuracy.** Покажите директору, сколько будущих уходов нашёл каждый список при одинаковом бюджете. Сколько гостей вернёт бонус, выяснится в эксперименте.
:::

::: quiz
Правило «не был больше 45 дней» верно предсказывает исход для 82 % гостей, а прогноз «никто не уйдёт» — для 78 %. Отдел лояльности может связаться только с 10 % гостей. Как сравнить модель и правило для этой акции?

- [x] Составить на тех же гостях две равные очереди и посчитать будущие уходы в каждой
  > Один список составляют по риску модели, другой — по давности визита. Для сравнения нужны уже созревшие метки. Число возвратов благодаря самому звонку оценивают отдельно в эксперименте.
- [ ] Выбрать модель, если её доля правильных прогнозов по всем гостям превышает 82 %
  > Две модели могут получить одинаковую accuracy и при этом по-разному расположить уходящих гостей в верхних 10 % списка.
- [ ] Сопоставить долю ушедших во всём пуле с долей правильных прогнозов модели в этом пуле
  > Первая величина описывает состав аудитории, вторая — классификацию при выбранном пороге. Ни одна не сообщает, сколько уходов оказалось в рабочем списке.
- [ ] Посчитать, какая доля гостей из очереди модели также вошла в очередь по давности визита
  > Пересечение списков показывает, кого выбрали оба метода. Для оценки качества ранжирования нужны реальные исходы.
:::

## Вопрос из другой области

Журнал формирует признаки подписчиков на 1 февраля 2027 года. Цель — не продлил подписку ни разу за следующие 60 дней, в окне от даты среза включительно до даты среза плюс 60 дней исключительно. Когда можно окончательно присвоить такую метку? Какие данные о продлении доступны при выпуске прогноза 1 февраля, а какие появятся позже? Что изменится, если проверять качество до завершения этого окна?

## После проекта

Сеть пекарен может связаться ровно с десятью из ста гостей. Прежде чем готовить рассылку, проверьте на прошлой кампании, чья очередь лучше находит тех, кто не придёт в следующие 60 дней.

В [историческом срезе](../data/churn_queue_history.csv) одна строка на гостя. На дату отбора известны идентификатор `guest_id`, оценка риска `risk` и давность последнего визита в днях `days_since_last`. Позже стал известен исход `churned` (1 означает отсутствие визитов). Данные синтетические.

Составьте два списка по десять ID в порядке отправки. Модель ставит первыми гостей с большим риском, правило — тех, кто дольше не приходил. В обеих очередях при равенстве первым идёт меньший ID. Сколько будущих уходов нашёл каждый способ? Какой способ вы предложите для пробного запуска и почему? Запишите ответ до открытия нового среза.

<details>
<summary>Новый срез</summary>

В [новом срезе](../data/churn_queue_current.csv) ещё сто гостей. Подготовьте десять ID для пилота выбранным способом. Объясните, как решили, кто занимает последнее место. Что можно сказать о результате сегодня? Как проверите, помогает ли сам бонус?

</details>

<details>
<summary>Сверить после обеих попыток</summary>

На истории модель нашла 7 будущих уходов из 10, правило — 5 из 10. Условие «дольше 45 дней» выполнили всего пять гостей. Для очереди по давности нужны ещё пять мест.

- По риску — H001, H042, H019, H002, H043, H071, H036, H045, H065, H017.
- По давности — H042, H080, H083, H029, H027, H001, H026, H013, H098, H085.

У H017 и H086 риск 0,65. Меньший ID оставляет в списке H017. Если сохранить случайный порядок строк файла, на последнем месте окажется другой гость и изменится число найденных уходов.

На новом срезе по риску получаются N021, N079, N089, N050, N085, N067, N039, N015, N064, N063. У N063 и N065 одинаковый риск 0,61. Сегодня у нас есть очередь для пилота. Сколько гостей вернётся благодаря бонусу, пока неизвестно. Для оценки эффекта заранее выберите срок и метрику. Среди подходящих гостей случайно назначьте предложение одной группе, вторую оставьте без бонуса и сравните доли вернувшихся. Десять мест в примере иллюстрируют отбор, размер эксперимента нужно обосновать отдельно.

</details>

## Практика

## task: look | Шаг 1. Осмотр | base

Загрузите `guests_churn.csv` в `g`. Сохраните:

- `churn_rate` — долю ушедших гостей (3 знака);
- `na_check` — сколько пропусков в `avg_check`;
- `na_no_visits` — `True`, если **у всех** гостей с пропущенным `avg_check` `visits_90d == 0`;
- `churn_no_visits` — долю ушедших среди гостей без визитов за 90 дней (3 знака).

### setup
```python
import pandas as _pd0
import numpy as _np0
from sklearn.model_selection import train_test_split as _tts0, KFold as _KF0, cross_val_score as _cvs0
def _ref():
    _g = _pd0.read_csv('guests_churn.csv')
    _g['avg_check'] = _g['avg_check'].fillna(0)
    _y = _g['churned']
    _raw = _g.drop(columns=['guest_id', 'churned', 'card_blocked'])
    _tr, _te, _ytr, _yte = _tts0(_raw, _y, test_size=0.25, random_state=42, stratify=_y)
    _Xtr = _pd0.get_dummies(_tr, dtype=int)
    _Xte = _pd0.get_dummies(_te, dtype=int).reindex(columns=_Xtr.columns, fill_value=0)
    _X = _pd0.concat([_Xtr, _Xte]).reindex(_g.index)
    return _g, _X, _y, _Xtr, _Xte, _ytr, _yte, _KF0(n_splits=5, shuffle=True, random_state=42)
```

### starter
```python
import pandas as pd
```

### check
```python
import pandas as _pd
_g = _pd.read_csv('guests_churn.csv')
_x = need('g', _pd.DataFrame)
assert len(_x) == len(_g) and list(_x.columns) == list(_g.columns), 'g — вся таблица guests_churn.csv без изменений.'
assert close(need('churn_rate'), round(_g['churned'].mean(), 3)), f'churn_rate = {need("churn_rate")}, а ожидалось {round(_g["churned"].mean(), 3)}.'
assert need('na_check') == _g['avg_check'].isna().sum(), f'na_check = {need("na_check")}: посчитайте пропуски в avg_check.'
_w = bool((_g.loc[_g['avg_check'].isna(), 'visits_90d'] == 0).all())
assert need('na_no_visits') == _w, f'na_no_visits должно быть {_w}: возьмите строки с пустым avg_check и проверьте visits_90d.'
_c = round(_g.loc[_g['visits_90d'] == 0, 'churned'].mean(), 3)
assert close(need('churn_no_visits'), _c), f'churn_no_visits = {need("churn_no_visits")}, а ожидалось {_c}.'
```

### hint
Глава 3: `g["avg_check"].isna().sum()`; маска пропусков — `g["avg_check"].isna()`.

### hint
«Все» — `(…== 0).all()`.

### solution
```python
import pandas as pd
g = pd.read_csv("guests_churn.csv")
churn_rate = round(g["churned"].mean(), 3)
na_check = g["avg_check"].isna().sum()
na_no_visits = bool((g.loc[g["avg_check"].isna(), "visits_90d"] == 0).all())
churn_no_visits = round(g.loc[g["visits_90d"] == 0, "churned"].mean(), 3)
print(churn_rate, na_check, na_no_visits, churn_no_visits)
```

### explain
Уходит примерно каждый пятый гость (22 %) — классы несбалансированы, базовая модель «никто не уйдёт» будет права в 78 % случаев. Пропуски в `avg_check` не случайны: это ровно гости без визитов за 90 дней, и почти все они (88 %) не вернутся.

## task: missing | Шаг 2. Пропуски среднего чека | base

`g` уже загружена. Средний чек пуст у гостей без визитов: делить сумму покупок на ноль визитов нельзя. Для модели используем 0 как код отсутствующего среднего. Столбец `visits_90d` сохраняет причину пропуска. Когда сравниваем чеки в рублях, берём только гостей хотя бы с одним визитом.

Заполните пропуски `avg_check` нулём **в `g`** и сохраните `filled` — сколько значений заполнили. Затем сравните средний чек ушедших и оставшихся среди гостей **с визитами**: `check_churned` и `check_stayed` (0 знаков). Разница может оказаться маленькой — это тоже ответ.

### setup
```python
import pandas as _pd0
import numpy as _np0
from sklearn.model_selection import train_test_split as _tts0, KFold as _KF0, cross_val_score as _cvs0
def _ref():
    _g = _pd0.read_csv('guests_churn.csv')
    _g['avg_check'] = _g['avg_check'].fillna(0)
    _y = _g['churned']
    _raw = _g.drop(columns=['guest_id', 'churned', 'card_blocked'])
    _tr, _te, _ytr, _yte = _tts0(_raw, _y, test_size=0.25, random_state=42, stratify=_y)
    _Xtr = _pd0.get_dummies(_tr, dtype=int)
    _Xte = _pd0.get_dummies(_te, dtype=int).reindex(columns=_Xtr.columns, fill_value=0)
    _X = _pd0.concat([_Xtr, _Xte]).reindex(_g.index)
    return _g, _X, _y, _Xtr, _Xte, _ytr, _yte, _KF0(n_splits=5, shuffle=True, random_state=42)
import pandas as pd
g = pd.read_csv("guests_churn.csv")
```

### starter
```python
# g — исходная таблица
```

### check
```python
_g = _ref()[0]
_x = need('g')
assert _x['avg_check'].isna().sum() == 0, 'В g всё ещё есть пропуски avg_check — заполните их и сохраните результат в g["avg_check"].'
assert (_x['avg_check'] == _g['avg_check']).all(), 'Пропуски avg_check нужно заполнить нулём, остальные значения — не трогать.'
assert need('filled') == (_g['visits_90d'] == 0).sum(), f'filled = {need("filled")}: это число пропусков до заполнения.'
_v = _g[_g['visits_90d'] > 0]
_a, _b = round(_v.loc[_v['churned'] == 1, 'avg_check'].mean()), round(_v.loc[_v['churned'] == 0, 'avg_check'].mean())
assert close(need('check_churned'), _a, 0.6) and close(need('check_stayed'), _b, 0.6), f'check_churned, check_stayed = {need("check_churned")}, {need("check_stayed")}, а ожидалось {_a}, {_b}. Берите только гостей с visits_90d > 0.'
```

### hint
Глава 3: посчитайте `g["avg_check"].isna().sum()` **до** `fillna(0)`.

### hint
Гости с визитами — `g[g["visits_90d"] > 0]`; дальше `groupby("churned")["avg_check"].mean()` или две маски.

### solution
```python
filled = g["avg_check"].isna().sum()
g["avg_check"] = g["avg_check"].fillna(0)
v = g[g["visits_90d"] > 0]
check_churned = round(v.loc[v["churned"] == 1, "avg_check"].mean())
check_stayed = round(v.loc[v["churned"] == 0, "avg_check"].mean())
print(filled, check_churned, check_stayed)
```

### explain
У 144 гостей без визитов сумма покупок равна нулю, а средний чек не определён. Поэтому при сравнении групп мы исключили технические нули. Среди гостей с визитами средний чек у уходящих и остающихся близок к 340 ₽. Одного сравнения средних недостаточно, чтобы решить, помогает ли чек прогнозировать уход.

## task: leak | Шаг 3. Подозрительно хорошо | plus

В этой задаче `g` уже содержит только 1 800 обучающих гостей с заполненным `avg_check`. Из них выделим 450 для диагностики утечки. Ещё 600 гостей исходного файла отложены до финальной оценки. Проверим числовые признаки на утечку (урок «Категориальные признаки и утечки»). Возьмите столбцы

`tenure_months`, `app`, `visits_90d`, `days_since_last`, `avg_check`, `delivery_share`, `promo_used`, `complaints`, `card_blocked`

и разделите их и `churned`: `train_test_split(..., test_size=0.25, random_state=42, stratify=g["churned"])`. Обучите `DecisionTreeClassifier(max_depth=3, random_state=0)` и сохраните:

- `acc_all` — долю правильных на тесте (3 знака);
- `top_feature` — признак с наибольшей важностью (`feature_importances_`);
- `acc_clean` — то же дерево без этого признака (3 знака);
- `blocked_churn` — долю ушедших среди гостей с `card_blocked == 1` (3 знака).

### setup
```python
import pandas as _pd0
import numpy as _np0
from sklearn.model_selection import train_test_split as _tts0, KFold as _KF0, cross_val_score as _cvs0
def _ref():
    _g = _pd0.read_csv('guests_churn.csv')
    _g['avg_check'] = _g['avg_check'].fillna(0)
    _y = _g['churned']
    _raw = _g.drop(columns=['guest_id', 'churned', 'card_blocked'])
    _tr, _te, _ytr, _yte = _tts0(_raw, _y, test_size=0.25, random_state=42, stratify=_y)
    _Xtr = _pd0.get_dummies(_tr, dtype=int)
    _Xte = _pd0.get_dummies(_te, dtype=int).reindex(columns=_Xtr.columns, fill_value=0)
    _X = _pd0.concat([_Xtr, _Xte]).reindex(_g.index)
    return _g, _X, _y, _Xtr, _Xte, _ytr, _yte, _KF0(n_splits=5, shuffle=True, random_state=42)
import pandas as pd
g = pd.read_csv("guests_churn.csv")
g["avg_check"] = g["avg_check"].fillna(0)
g = g.loc[_ref()[3].index].copy()

```

### starter
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
cols = ["tenure_months", "app", "visits_90d", "days_since_last", "avg_check",
        "delivery_share", "promo_used", "complaints", "card_blocked"]
```

### check
```python
from sklearn.tree import DecisionTreeClassifier as _T
_g = _ref()[0].loc[_ref()[3].index]
_c = ['tenure_months', 'app', 'visits_90d', 'days_since_last', 'avg_check', 'delivery_share', 'promo_used', 'complaints', 'card_blocked']
_a, _b, _ya, _yb = _tts0(_g[_c], _g['churned'], test_size=0.25, random_state=42, stratify=_g['churned'])
_m = _T(max_depth=3, random_state=0).fit(_a, _ya)
assert close(need('acc_all'), round(_m.score(_b, _yb), 3)), f'acc_all = {need("acc_all")}, а ожидалось {round(_m.score(_b, _yb), 3)}. Проверьте разбиение: test_size=0.25, random_state=42, stratify.'
_top = _c[int(_np0.argmax(_m.feature_importances_))]
assert need('top_feature') == _top, f'top_feature = {need("top_feature")!r}: найдите признак с наибольшим значением в feature_importances_.'
_cc = [c for c in _c if c != _top]
_w = round(_T(max_depth=3, random_state=0).fit(_a[_cc], _ya).score(_b[_cc], _yb), 3)
assert close(need('acc_clean'), _w), f'acc_clean = {need("acc_clean")}, а ожидалось {_w}: то же разбиение, тот же список без одного признака.'
assert close(need('blocked_churn'), round(_g.loc[_g['card_blocked'] == 1, 'churned'].mean(), 3)), f'blocked_churn = {need("blocked_churn")}. Доля churned == 1 среди всех гостей g с card_blocked == 1.'
```

### hint
Урок «Решающее дерево изнутри»: `pd.Series(model.feature_importances_, index=cols).idxmax()` — название самого важного признака.

### hint
Список без признака: `[c for c in cols if c != top_feature]`. Разбиение то же — используйте уже готовые части и выберите в них нужные столбцы.

### solution
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
cols = ["tenure_months", "app", "visits_90d", "days_since_last", "avg_check",
        "delivery_share", "promo_used", "complaints", "card_blocked"]
Xa, Xb, ya, yb = train_test_split(g[cols], g["churned"], test_size=0.25, random_state=42, stratify=g["churned"])
tree = DecisionTreeClassifier(max_depth=3, random_state=0).fit(Xa, ya)
acc_all = round(tree.score(Xb, yb), 3)
top_feature = pd.Series(tree.feature_importances_, index=cols).idxmax()
clean = [c for c in cols if c != top_feature]
acc_clean = round(DecisionTreeClassifier(max_depth=3, random_state=0).fit(Xa[clean], ya).score(Xb[clean], yb), 3)
blocked_churn = round(g.loc[g["card_blocked"] == 1, "churned"].mean(), 3)
print(acc_all, top_feature, acc_clean, blocked_churn)
```

### explain
98 % правильных от дерева из трёх вопросов — слишком хорошо, чтобы быть правдой, и почти вся важность у одного признака. Спрашиваем у владельцев данных, что такое `card_blocked`: в учебной выгрузке статус блокировки фиксируют **после 60-дневного окна**. Он тесно связан с уходом, но бывают исключения: среди 535 ушедших гостей 28 сохранили незаблокированную карту. В этой выгрузке это флаг, выгруженный по окончании целевого периода, а не состояние на 1 октября: он почти совпадает с ответом. Блокировка, уже известная до даты прогноза по иным причинам, была бы другим признаком и потребовала бы отдельного определения. Это утечка, и из признаков её убираем. Качество без блокировки измерено на внутренних 450 гостях.

## task: prepare | Шаг 4. Признаки и разбиение | base

`g` с заполненным `avg_check` уже готова. При обучении доступны только категории обучающих гостей. Если город встретится впервые в тесте, у этой строки все флаги города должны быть нулевыми.

1. Сохраните цель `y = g["churned"]`. Уберите из исходных признаков `guest_id`, `churned` и `card_blocked`. **Сначала разбейте строки с текстовыми категориями** и цель через `train_test_split(..., test_size=0.25, random_state=42, stratify=y)`. Сохраните метки в `y_train` и `y_test`.
2. Закодируйте признаки обучающей части флагами 0/1 в `X_train`. Их названия и порядок задают схему. Закодируйте тестовую часть в `X_test` и приведите к столбцам `X_train`. Для справки соберите общую `X` из двух готовых частей с исходными индексами гостей. Признаки и метки одной части должны идти в согласованном порядке.
3. В `train_rate` и `test_rate` сохраните доли ушедших в соответствующих частях (3 знака).

Схема всех 1 800 обучающих гостей понадобится для финальной модели и декабрьского файла. Для самостоятельного сравнения внутри фолдов схему строят заново по обучающей части каждого фолда.

### setup
```python
import pandas as _pd0
import numpy as _np0
from sklearn.model_selection import train_test_split as _tts0, KFold as _KF0, cross_val_score as _cvs0
def _ref():
    _g = _pd0.read_csv('guests_churn.csv')
    _g['avg_check'] = _g['avg_check'].fillna(0)
    _y = _g['churned']
    _raw = _g.drop(columns=['guest_id', 'churned', 'card_blocked'])
    _tr, _te, _ytr, _yte = _tts0(_raw, _y, test_size=0.25, random_state=42, stratify=_y)
    _Xtr = _pd0.get_dummies(_tr, dtype=int)
    _Xte = _pd0.get_dummies(_te, dtype=int).reindex(columns=_Xtr.columns, fill_value=0)
    _X = _pd0.concat([_Xtr, _Xte]).reindex(_g.index)
    return _g, _X, _y, _Xtr, _Xte, _ytr, _yte, _KF0(n_splits=5, shuffle=True, random_state=42)
import pandas as pd
g = pd.read_csv("guests_churn.csv")
g["avg_check"] = g["avg_check"].fillna(0)
```

### starter
```python
import pandas as pd
from sklearn.model_selection import train_test_split
```

### check
```python
_submission = dict(globals())
_g, _X, _y, _Xtr, _Xte, _ytr, _yte, _k = _ref()

def _check_parts(values, expected):
    for name, want in expected.items():
        actual = values.get(name)
        assert isinstance(actual, type(want)), f'{name}: сохраните результат типа {type(want).__name__}.'
        assert actual.index.is_unique and set(actual.index) == set(want.index), f'{name}: сохраните исходные ID и разбиение 25% / 42 со stratify=y.'
        if isinstance(want, _pd0.DataFrame):
            assert actual.columns.is_unique and set(actual.columns) == set(want.columns), f'{name}: сначала разделите сырые строки, задайте схему по X_train и выровняйте флаги теста. Уберите guest_id, churned и card_blocked.'
            actual = actual.reindex(columns=want.columns)
        assert _np0.array_equal(actual.reindex(want.index).to_numpy(), want.to_numpy()), f'{name}: значения признаков и меток должны соответствовать исходным ID. Для нового города в тесте все флаги города равны 0.'
    assert values['X_train'].columns.equals(values['X_test'].columns), 'Расположите признаки X_test в том же порядке, что в X_train.'
    for xn, yn in [('X_train','y_train'), ('X_test','y_test')]:
        assert values[xn].index.equals(values[yn].index), f'{xn} и {yn}: признаки и метки должны идти в одном порядке.'

_expected = {'X': _X, 'y': _y, 'X_train': _Xtr, 'X_test': _Xte, 'y_train': _ytr, 'y_test': _yte}
_check_parts({name: need(name) for name in _expected}, _expected)
assert close(need('train_rate'), round(_ytr.mean(),3)) and close(need('test_rate'), round(_yte.mean(),3)), 'Посчитайте train_rate и test_rate по меткам соответствующих частей, округлите до трёх знаков.'

from contextlib import chdir as _chdir
from pathlib import Path as _Path
from shutil import copyfile as _copyfile
from tempfile import TemporaryDirectory as _TemporaryDirectory

_raw = _pd0.read_csv('guests_churn.csv')
_raw.loc[_Xte.index[0], 'city'] = 'Новый город проверки'
with _TemporaryDirectory() as _tmp:
    _raw.to_csv(_Path(_tmp) / 'guests_churn.csv', index=False)
    for _file in ('guests_churn_dates.csv', 'guests_current.csv'):
        _copyfile(_file, _Path(_tmp) / _file)
    with _chdir(_tmp):
        _g2, _X2, _y2, _tr2, _te2, _yt2, _ye2, _ = _ref()
        _again = _submission
        for _name in _expected:
            _again.pop(_name, None)
        _again['g'] = _g2
        exec(compile(_code, '<новый город в тесте>', 'exec'), _again)
        _check_parts(_again, dict(X=_X2, y=_y2, X_train=_tr2, X_test=_te2, y_train=_yt2, y_test=_ye2))
```

### hint
Разделите таблицу с исходными признаками и `y` с параметром `stratify=y`. Затем `X_train = pd.get_dummies(raw_train, dtype=int)` даст список допустимых флагов.

### hint
Для теста используйте `pd.get_dummies(raw_test, dtype=int).reindex(columns=X_train.columns, fill_value=0)`. Общую таблицу можно восстановить через `pd.concat([X_train, X_test]).reindex(g.index)`.

### solution
```python
import pandas as pd
from sklearn.model_selection import train_test_split
y = g["churned"]
raw = g.drop(columns=["guest_id", "churned", "card_blocked"])
raw_train, raw_test, y_train, y_test = train_test_split(raw, y, test_size=0.25, random_state=42, stratify=y)
X_train = pd.get_dummies(raw_train, dtype=int)
X_test = pd.get_dummies(raw_test, dtype=int).reindex(columns=X_train.columns, fill_value=0)
X = pd.concat([X_train, X_test]).reindex(g.index)
train_rate, test_rate = round(y_train.mean(), 3), round(y_test.mean(), 3)
print(X.shape, train_rate, test_rate)
```

### explain
В обучении 1 800 гостей, в тесте 600. На этих данных все категории теста есть в обучении, и получается 15 признаков. Новый город в тесте или декабрьском пуле получит нули во всех обучающих флагах города. В карточках глубину и модель сравниваем по accuracy на обучающих фолдах. Для отчёта о рассылке считайте попадания в очередях.

## task: baseline | Шаг 5. Базовая модель и правило | base

Оцените на фолдах `kf` по **обучающей** части (`X_train`, `y_train`) две модели без обучения:

- «никто не уйдёт» — `base_cv`;
- правило заказчика «уйдёт, если не был больше 45 дней» (`days_since_last > 45`) — `rule_cv`.

Для каждой посчитайте среднюю accuracy по пяти фолдам и округлите до трёх знаков. В самостоятельном отчёте сравнение при бюджете 36 мест на фолд использует очередь по давности из всех 360 гостей.

### setup
```python
import pandas as _pd0
import numpy as _np0
from sklearn.model_selection import train_test_split as _tts0, KFold as _KF0, cross_val_score as _cvs0
def _ref():
    _g = _pd0.read_csv('guests_churn.csv')
    _g['avg_check'] = _g['avg_check'].fillna(0)
    _y = _g['churned']
    _raw = _g.drop(columns=['guest_id', 'churned', 'card_blocked'])
    _tr, _te, _ytr, _yte = _tts0(_raw, _y, test_size=0.25, random_state=42, stratify=_y)
    _Xtr = _pd0.get_dummies(_tr, dtype=int)
    _Xte = _pd0.get_dummies(_te, dtype=int).reindex(columns=_Xtr.columns, fill_value=0)
    _X = _pd0.concat([_Xtr, _Xte]).reindex(_g.index)
    return _g, _X, _y, _Xtr, _Xte, _ytr, _yte, _KF0(n_splits=5, shuffle=True, random_state=42)
import pandas as pd
from sklearn.model_selection import train_test_split, KFold
g = pd.read_csv("guests_churn.csv")
g["avg_check"] = g["avg_check"].fillna(0)
y = g["churned"]
raw = g.drop(columns=["guest_id", "churned", "card_blocked"])
raw_train, raw_test, y_train, y_test = train_test_split(raw, y, test_size=0.25, random_state=42, stratify=y)
X_train = pd.get_dummies(raw_train, dtype=int)
X_test = pd.get_dummies(raw_test, dtype=int).reindex(columns=X_train.columns, fill_value=0)
X = pd.concat([X_train, X_test]).reindex(g.index)
kf = KFold(n_splits=5, shuffle=True, random_state=42)
```

### starter
```python
import numpy as np
```

### check
```python
_g, _X, _y, _Xtr, _Xte, _ytr, _yte, _k = _ref()
_r = _Xtr['days_since_last'] > 45
_b = round(_np0.mean([(_ytr.iloc[te] == 0).mean() for tr, te in _k.split(_Xtr)]), 3)
_q = round(_np0.mean([(_r.iloc[te] == _ytr.iloc[te]).mean() for tr, te in _k.split(_Xtr)]), 3)
assert close(need('base_cv'), _b, 0.0011), f'base_cv = {need("base_cv")}, а ожидалось {_b}. Фолды — kf.split(X_train).'
assert close(need('rule_cv'), _q, 0.0011), f'rule_cv = {need("rule_cv")}, а ожидалось {_q}. Правило — X_train["days_since_last"] > 45, сравнивайте с y_train на тех же номерах.'
```

### hint
Урок «Честное сравнение моделей»: цикл `for tr, te in kf.split(X_train):` и `.iloc[te]`.

### hint
`y_train` — числа 1/0, а правило — `True/False`; сравнение `rule.iloc[te] == y_train.iloc[te]` работает, потому что `True == 1`.

### solution
```python
import numpy as np
rule = X_train["days_since_last"] > 45
base_cv = round(np.mean([(y_train.iloc[te] == 0).mean() for tr, te in kf.split(X_train)]), 3)
rule_cv = round(np.mean([(rule.iloc[te] == y_train.iloc[te]).mean() for tr, te in kf.split(X_train)]), 3)
print(base_cv, rule_cv)
```

### explain
По доле правильных ответов правило давности обгоняет прогноз «никто не уйдёт» примерно на 4 п.п. В акции фиксирован бюджет. На одинаковых валидационных фолдах сравните, сколько будущих уходов попадает в первые 10 % по риску модели и по давности визита. До открытия теста выберите критерий и способ разбирать ничью.

## task: depth | Шаг 6. Глубина дерева | base

Подберите глубину дерева кросс-валидацией на обучающей части: для глубин от 1 до 10 посчитайте среднюю долю правильных `DecisionTreeClassifier(max_depth=..., random_state=0)` по фолдам `kf`. Сохраните словарь `cv_depth` (глубина → среднее), `best_depth` (при равенстве — меньшая) и `best_cv` — среднее для неё (3 знака).

### setup
```python
import pandas as _pd0
import numpy as _np0
from sklearn.model_selection import train_test_split as _tts0, KFold as _KF0, cross_val_score as _cvs0
def _ref():
    _g = _pd0.read_csv('guests_churn.csv')
    _g['avg_check'] = _g['avg_check'].fillna(0)
    _y = _g['churned']
    _raw = _g.drop(columns=['guest_id', 'churned', 'card_blocked'])
    _tr, _te, _ytr, _yte = _tts0(_raw, _y, test_size=0.25, random_state=42, stratify=_y)
    _Xtr = _pd0.get_dummies(_tr, dtype=int)
    _Xte = _pd0.get_dummies(_te, dtype=int).reindex(columns=_Xtr.columns, fill_value=0)
    _X = _pd0.concat([_Xtr, _Xte]).reindex(_g.index)
    return _g, _X, _y, _Xtr, _Xte, _ytr, _yte, _KF0(n_splits=5, shuffle=True, random_state=42)
import pandas as pd
from sklearn.model_selection import train_test_split, KFold
g = pd.read_csv("guests_churn.csv")
g["avg_check"] = g["avg_check"].fillna(0)
y = g["churned"]
raw = g.drop(columns=["guest_id", "churned", "card_blocked"])
raw_train, raw_test, y_train, y_test = train_test_split(raw, y, test_size=0.25, random_state=42, stratify=y)
X_train = pd.get_dummies(raw_train, dtype=int)
X_test = pd.get_dummies(raw_test, dtype=int).reindex(columns=X_train.columns, fill_value=0)
X = pd.concat([X_train, X_test]).reindex(g.index)
kf = KFold(n_splits=5, shuffle=True, random_state=42)
```

### starter
```python
from sklearn.model_selection import cross_val_score
from sklearn.tree import DecisionTreeClassifier
cv_depth = {}
```

### check
```python
from sklearn.tree import DecisionTreeClassifier as _T
_g, _X, _y, _Xtr, _Xte, _ytr, _yte, _k = _ref()
_w = {d: _cvs0(_T(max_depth=d, random_state=0), _Xtr, _ytr, cv=_k).mean() for d in range(1, 11)}
_c = dict(need('cv_depth'))
assert sorted(_c) == list(range(1, 11)), f'Ключи cv_depth: {sorted(_c)}, а нужны глубины от 1 до 10.'
for d in range(1, 11):
    assert close(_c[d], _w[d], 0.0006), f'Для глубины {d} в cv_depth {_c[d]}, а ожидалось около {_w[d]:.3f}. Кросс-валидация на X_train, y_train с cv=kf.'
_b = max(_w, key=_w.get)
assert need('best_depth') == _b, f'best_depth = {need("best_depth")}, а лучшая глубина по cv_depth — другая.'
assert close(need('best_cv'), round(_w[_b], 3)), f'best_cv = {need("best_cv")}, а ожидалось {round(_w[_b], 3)}.'
```

### hint
Урок «Честное сравнение моделей»: `cross_val_score(DecisionTreeClassifier(max_depth=depth, random_state=0), X_train, y_train, cv=kf).mean()`.

### hint
`max(cv_depth, key=cv_depth.get)` при равных значениях возвращает первый ключ, то есть меньшую глубину, — именно так требует условие. Округлять значения в словаре не нужно: округлите только `best_cv`.

### solution
```python
from sklearn.model_selection import cross_val_score
from sklearn.tree import DecisionTreeClassifier
cv_depth = {}
for depth in range(1, 11):
    model = DecisionTreeClassifier(max_depth=depth, random_state=0)
    cv_depth[depth] = cross_val_score(model, X_train, y_train, cv=kf).mean()
best_depth = max(cv_depth, key=cv_depth.get)
best_cv = round(cv_depth[best_depth], 3)
print(best_depth, best_cv)
```

### explain
По средней accuracy выигрывает дерево глубины 4. Его оценка примерно на 3 п.п. выше accuracy правила «45 дней». При увеличении глубины валидационная accuracy снижается. В самостоятельном отчёте по очередям каждую глубину оцените заново по числу попаданий в бюджет.

## task: models | Шаг 7. Лес и логистическая регрессия | plus

Курс сохранил лучшую глубину из шага 6 в `best_depth`. Сравните на фолдах `kf` по обучающей части три модели:

- `"дерево"` — `DecisionTreeClassifier(max_depth=best_depth, random_state=0)`;
- `"лес"` — `RandomForestClassifier(n_estimators=100, min_samples_leaf=3, random_state=0)`;
- `"логрегрессия"` — `LogisticRegression(max_iter=2000)`.

По пяти значениям accuracy посчитайте среднее и стандартное отклонение с делителем 5 (`ddof=0`). Сохраните таблицу `table` с названиями моделей в индексе и столбцами `mean` и `std`. Упорядочьте по убыванию среднего и округлите оба столбца до трёх знаков. В `winner` сохраните название модели с наибольшим средним до округления.

### setup
```python
import pandas as _pd0
import numpy as _np0
from sklearn.model_selection import train_test_split as _tts0, KFold as _KF0, cross_val_score as _cvs0
def _ref():
    _g = _pd0.read_csv('guests_churn.csv')
    _g['avg_check'] = _g['avg_check'].fillna(0)
    _y = _g['churned']
    _raw = _g.drop(columns=['guest_id', 'churned', 'card_blocked'])
    _tr, _te, _ytr, _yte = _tts0(_raw, _y, test_size=0.25, random_state=42, stratify=_y)
    _Xtr = _pd0.get_dummies(_tr, dtype=int)
    _Xte = _pd0.get_dummies(_te, dtype=int).reindex(columns=_Xtr.columns, fill_value=0)
    _X = _pd0.concat([_Xtr, _Xte]).reindex(_g.index)
    return _g, _X, _y, _Xtr, _Xte, _ytr, _yte, _KF0(n_splits=5, shuffle=True, random_state=42)
import pandas as pd
from sklearn.model_selection import train_test_split, KFold
g = pd.read_csv("guests_churn.csv")
g["avg_check"] = g["avg_check"].fillna(0)
y = g["churned"]
raw = g.drop(columns=["guest_id", "churned", "card_blocked"])
raw_train, raw_test, y_train, y_test = train_test_split(raw, y, test_size=0.25, random_state=42, stratify=y)
X_train = pd.get_dummies(raw_train, dtype=int)
X_test = pd.get_dummies(raw_test, dtype=int).reindex(columns=X_train.columns, fill_value=0)
X = pd.concat([X_train, X_test]).reindex(g.index)
kf = KFold(n_splits=5, shuffle=True, random_state=42)
from sklearn.model_selection import cross_val_score
from sklearn.tree import DecisionTreeClassifier
_cv0 = {k: cross_val_score(DecisionTreeClassifier(max_depth=k, random_state=0), X_train, y_train, cv=kf).mean() for k in range(1, 11)}
best_depth = max(_cv0, key=_cv0.get)
```

### starter
```python
import numpy as np
import pandas as pd
from sklearn.model_selection import cross_val_score
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
```

### check
```python
from sklearn.tree import DecisionTreeClassifier as _T
from sklearn.ensemble import RandomForestClassifier as _RF
from sklearn.linear_model import LogisticRegression as _LR
_g, _X, _y, _Xtr, _Xte, _ytr, _yte, _k = _ref()
_dd = {d: _cvs0(_T(max_depth=d, random_state=0), _Xtr, _ytr, cv=_k).mean() for d in range(1, 11)}
_bd = max(_dd, key=_dd.get)
_res = {'дерево': _cvs0(_T(max_depth=_bd, random_state=0), _Xtr, _ytr, cv=_k),
        'лес': _cvs0(_RF(n_estimators=100, min_samples_leaf=3, random_state=0), _Xtr, _ytr, cv=_k),
        'логрегрессия': _cvs0(_LR(max_iter=2000), _Xtr, _ytr, cv=_k)}
_w = {n: (round(s.mean(), 3), round(s.std(), 3)) for n, s in _res.items()}
_t = need('table', _pd0.DataFrame)
assert set(_t.index) == set(_w), f'В индексе table: {list(_t.index)}, а нужны {list(_w)}.'
for n, (m, s) in _w.items():
    assert close(_t.loc[n, 'mean'], m, 0.0011) and close(_t.loc[n, 'std'], s, 0.0011), f'{n}: mean, std = {_t.loc[n, "mean"]}, {_t.loc[n, "std"]}, а ожидалось {m}, {s}. Используйте пять оценок accuracy на X_train с cv=kf и std с ddof=0.'
assert list(_t['mean']) == sorted(_t['mean'], reverse=True), 'Строки table должны идти по убыванию mean.'
assert need('winner') == max(_res, key=lambda n: _res[n].mean()), f'winner = {need("winner")!r}. Сравните средние accuracy до округления.'
```

### hint
Соберите словарь «название → оценки», как в уроке «Честное сравнение моделей». Для каждой пятёрки оценок вызовите `np.mean(scores)` и `np.std(scores, ddof=0)`.

### hint
Сначала отсортируйте таблицу по `mean` и возьмите `table.index[0]`. Затем округлите значения для вывода.

### solution
```python
import numpy as np
import pandas as pd
from sklearn.model_selection import cross_val_score
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
models = {
    "дерево": DecisionTreeClassifier(max_depth=best_depth, random_state=0),
    "лес": RandomForestClassifier(n_estimators=100, min_samples_leaf=3, random_state=0),
    "логрегрессия": LogisticRegression(max_iter=2000),
}
results = {name: cross_val_score(m, X_train, y_train, cv=kf) for name, m in models.items()}
table = pd.DataFrame({name: [np.mean(s), np.std(s, ddof=0)] for name, s in results.items()},
                     index=["mean", "std"]).T
table = table.sort_values("mean", ascending=False)
winner = table.index[0]
table = table.round(3)
table
```

### explain
В браузере средняя accuracy дерева — 0,856, стандартное отклонение по пяти фолдам — 0,018. У леса получились 0,865 и 0,028. Лес выигрывает по средней accuracy, хотя его оценки сильнее меняются между фолдами. Он использует сочетания доступных признаков, например давности, частоты визитов и жалоб. Из выигрыша можно судить о качестве прогноза на этих данных.

Если на тех же браузерных фолдах взять по 36 мест, эти три модели находят по 151 будущему уходу из 180 мест, а очередь по давности — 131. При запуске в локальном Python число у леса может отличаться. В отчёте покажите свои расчёты и версии библиотек. Для выбора глубины по очереди сравните все десять глубин по этому критерию.

## task: final | Шаг 8. Финальная проверка на тесте | base

В карточках для финальной проверки берём лес из шага 7 по средней accuracy на общих фолдах. Обучите `RandomForestClassifier(n_estimators=100, min_samples_leaf=3, random_state=0)` на всех 1 800 обучающих строках и сохраните в `model`. Один раз посчитайте на отложенных 600 гостях три значения accuracy и округлите до трёх знаков.

- `test_acc` — долю правильных ответов леса;
- `base_test` — модели «никто не уйдёт»;
- `rule_test` — правила `days_since_last > 45`.

### setup
```python
import pandas as _pd0
import numpy as _np0
from sklearn.model_selection import train_test_split as _tts0, KFold as _KF0, cross_val_score as _cvs0
def _ref():
    _g = _pd0.read_csv('guests_churn.csv')
    _g['avg_check'] = _g['avg_check'].fillna(0)
    _y = _g['churned']
    _raw = _g.drop(columns=['guest_id', 'churned', 'card_blocked'])
    _tr, _te, _ytr, _yte = _tts0(_raw, _y, test_size=0.25, random_state=42, stratify=_y)
    _Xtr = _pd0.get_dummies(_tr, dtype=int)
    _Xte = _pd0.get_dummies(_te, dtype=int).reindex(columns=_Xtr.columns, fill_value=0)
    _X = _pd0.concat([_Xtr, _Xte]).reindex(_g.index)
    return _g, _X, _y, _Xtr, _Xte, _ytr, _yte, _KF0(n_splits=5, shuffle=True, random_state=42)
import pandas as pd
from sklearn.model_selection import train_test_split, KFold
g = pd.read_csv("guests_churn.csv")
g["avg_check"] = g["avg_check"].fillna(0)
y = g["churned"]
raw = g.drop(columns=["guest_id", "churned", "card_blocked"])
raw_train, raw_test, y_train, y_test = train_test_split(raw, y, test_size=0.25, random_state=42, stratify=y)
X_train = pd.get_dummies(raw_train, dtype=int)
X_test = pd.get_dummies(raw_test, dtype=int).reindex(columns=X_train.columns, fill_value=0)
X = pd.concat([X_train, X_test]).reindex(g.index)
kf = KFold(n_splits=5, shuffle=True, random_state=42)
```

### starter
```python
from sklearn.ensemble import RandomForestClassifier
```

### check
```python
from sklearn.ensemble import RandomForestClassifier as _RF
_g, _X, _y, _Xtr, _Xte, _ytr, _yte, _k = _ref()
_m = need('model')
assert isinstance(_m, _RF) and _m.n_estimators == 100 and _m.min_samples_leaf == 3, 'model — RandomForestClassifier(n_estimators=100, min_samples_leaf=3, random_state=0).'
assert hasattr(_m, 'n_features_in_') and _m.n_features_in_ == _Xtr.shape[1], 'model нужно обучить: .fit(X_train, y_train).'
_columns=list(getattr(_m,'feature_names_in_',[]))
assert len(_columns)==len(_Xtr.columns) and set(_columns)==set(_Xtr.columns), 'model: сохраните все признаки из prepare; их порядок может быть любым, но согласованным.'
_Xtr=_Xtr.reindex(columns=_columns)
_Xte=_Xte.reindex(columns=_columns)
_w = round(_RF(n_estimators=100, min_samples_leaf=3, random_state=0).fit(_Xtr, _ytr).score(_Xte, _yte), 3)
assert close(need('test_acc'), _w), f'test_acc = {need("test_acc")}, а ожидалось {_w}. Учим на X_train, проверяем на X_test.'
assert close(need('base_test'), round((_yte == 0).mean(), 3)), f'base_test = {need("base_test")}. «Никто не уйдёт» права там, где в y_test стоит 0.'
assert close(need('rule_test'), round(((_Xte['days_since_last'] > 45) == _yte).mean(), 3)), f'rule_test = {need("rule_test")}: правило на X_test, сравнение с y_test.'
_actual = _m.predict(_Xte)
_ref_prediction = _RF(n_estimators=100, min_samples_leaf=3, random_state=0).fit(_Xtr, _ytr).predict(_Xte)
assert _np0.array_equal(_actual, _ref_prediction), 'Переданная model выдаёт другие прогнозы. Проверьте обучение по настоящим y_train, а не сохранённое число accuracy.'
assert close(need('test_acc'), round((_actual == _yte).mean(), 3)), 'test_acc должна быть пересчитана из прогнозов переданной model.'
```

### hint
`model.score(X_test, y_test)`; для правила — `(X_test["days_since_last"] > 45) == y_test`.

### hint
«Никто не уйдёт» — постоянный ответ 0, поэтому он прав там, где `y_test == 0`. Правило даёт маску True/False, её сравнение с `y_test` — тоже маска, и `.mean()` превращает её в долю. Тест считается один раз, в самом конце: после этого параметры модели больше не меняют.

### solution
```python
from sklearn.ensemble import RandomForestClassifier
model = RandomForestClassifier(n_estimators=100, min_samples_leaf=3, random_state=0).fit(X_train, y_train)
test_acc = round(model.score(X_test, y_test), 3)
base_test = round((y_test == 0).mean(), 3)
rule_test = round(((X_test["days_since_last"] > 45) == y_test).mean(), 3)
print(test_acc, base_test, rule_test)
```

### explain
В браузере на тесте лес прав в 90 % случаев, правило — в 85 %, «никто не уйдёт» — в 78 %. Accuracy леса на этих 600 гостях выше его среднего результата на пяти фолдах. Модель была выбрана до этой оценки.

У списка своя метрика. В следующей карточке сравним число уходов в двух очередях по 60 мест. Порог 45 дней отметил 65 гостей. Для очереди по давности упорядочим весь тест, а при равной давности первым поставим меньший `guest_id`.

Рабочую выдачу для отдельного пула на 2026-12-01 построим в следующем шаге. Исторический top60 служит оценкой качества по уже созревшим меткам.

## task: top | Шаг 9. Две очереди на тесте и список для акции | plus

Курс обучил лес из шага 8 — он в `model`. Бюджета хватает на 10 % гостей. Отберите их по риску на тестовой части:

- `risk` — Series с вероятностью ухода (`predict_proba(X_test)[:, 1]`) и индексом `X_test`;
- `top` — 10 % тестовых гостей по убыванию риска. При равенстве первым идёт меньший `guest_id`. Сохраните вероятности в Series или в столбце `risk` таблицы. Гостя укажите через исходный индекс строки, индекс из `guest_id` или столбец `guest_id` таблицы;
- `top_ids` — список их `guest_id` (из `g`) в том же порядке;
- `top_rate` — доля ушедших среди них (3 знака);
- `lift` — отношение доли ушедших в очереди к доле ушедших во всём тесте (1 знак после деления исходных долей);
- `already_gone` — доля гостей в `top` с давностью визита больше 45 дней (3 знака).

В `risk` порядок строк может быть любым, если каждому исходному индексу соответствует вероятность своего гостя. В `top` и `top_ids` порядок задаёт очередь по риску.

Теперь отберите 60 гостей по давности из всего теста. В `rule_top_ids` запишите их ID по убыванию `days_since_last`, при равенстве — по возрастанию `guest_id`. В `rule_top_rate` запишите долю ушедших среди этих гостей (3 знака) и сравните её с `top_rate` модели.

Для рабочего пула `guests_current.csv` на 2026-12-01 сохраните также:

- `current_risk` — Series вероятностей той же `model`, индекс — `guest_id` рабочего файла;
- `current_ids` — список верхних `int(len(current) * 0.1)` гостей: риск по убыванию, при равенстве `guest_id` по возрастанию (для 2400 строк — 240 ID).

Для декабрьского прогноза используйте лес шага 8, обученный на 1 800 октябрьских гостях. Храните `guest_id` как ключ, уберите из признаков `snapshot_date`, заполните пустой `avg_check` нулём, закодируйте категории и выровняйте признаки по столбцам обучения. Декабрьский файл содержит свои ID и признаки на дату среза.

### setup
```python
import pandas as _pd0
import numpy as _np0
from sklearn.model_selection import train_test_split as _tts0, KFold as _KF0, cross_val_score as _cvs0
def _ref():
    _g = _pd0.read_csv('guests_churn.csv')
    _g['avg_check'] = _g['avg_check'].fillna(0)
    _y = _g['churned']
    _raw = _g.drop(columns=['guest_id', 'churned', 'card_blocked'])
    _tr, _te, _ytr, _yte = _tts0(_raw, _y, test_size=0.25, random_state=42, stratify=_y)
    _Xtr = _pd0.get_dummies(_tr, dtype=int)
    _Xte = _pd0.get_dummies(_te, dtype=int).reindex(columns=_Xtr.columns, fill_value=0)
    _X = _pd0.concat([_Xtr, _Xte]).reindex(_g.index)
    return _g, _X, _y, _Xtr, _Xte, _ytr, _yte, _KF0(n_splits=5, shuffle=True, random_state=42)
import pandas as pd
from sklearn.model_selection import train_test_split, KFold
g = pd.read_csv("guests_churn.csv")
g["avg_check"] = g["avg_check"].fillna(0)
y = g["churned"]
raw = g.drop(columns=["guest_id", "churned", "card_blocked"])
raw_train, raw_test, y_train, y_test = train_test_split(raw, y, test_size=0.25, random_state=42, stratify=y)
X_train = pd.get_dummies(raw_train, dtype=int)
X_test = pd.get_dummies(raw_test, dtype=int).reindex(columns=X_train.columns, fill_value=0)
X = pd.concat([X_train, X_test]).reindex(g.index)
kf = KFold(n_splits=5, shuffle=True, random_state=42)
from sklearn.ensemble import RandomForestClassifier
model = RandomForestClassifier(n_estimators=100, min_samples_leaf=3, random_state=0).fit(X_train, y_train)
```

### starter
```python
import pandas as pd
```

### check
```python
from sklearn.ensemble import RandomForestClassifier as _RF
_g, _X, _y, _Xtr, _Xte, _ytr, _yte, _k = _ref()
_m = need('model')
assert isinstance(_m,_RF) and _m.n_estimators==100 and _m.min_samples_leaf==3 and _m.random_state==0, 'Используйте лес шага final, обученный только на train.'
_columns=list(getattr(_m,'feature_names_in_',[]))
assert len(_columns)==len(_Xtr.columns) and set(_columns)==set(_Xtr.columns), 'model: признаки должны совпадать с prepare.'
_Xtr=_Xtr.reindex(columns=_columns)
_Xte=_Xte.reindex(columns=_columns)
_reference_model=_RF(n_estimators=100,min_samples_leaf=3,random_state=0).fit(_Xtr,_ytr)
assert _np0.allclose(_m.predict_proba(_Xte),_reference_model.predict_proba(_Xte),rtol=0,atol=1e-12), 'Возьмите ту же model, которую обучили на X_train и y_train в шаге final.'
_r = _pd0.Series(_m.predict_proba(_Xte)[:, 1], index=_Xte.index)
_t = _r.loc[_g.loc[_r.index].sort_values('guest_id').index].sort_values(ascending=False, kind='stable').head(60)
_x = need('risk', _pd0.Series)
assert _x.index.is_unique and set(_x.index) == set(_Xte.index), 'risk: сохраните исходные индексы всех гостей X_test без повторов и пропусков. Порядок строк может быть любым.'
_risk_values = _x.reindex(_Xte.index).to_numpy(dtype=float)
assert _np0.isfinite(_risk_values).all(), 'risk: для каждого гостя нужна конечная вероятность, без пропусков и бесконечностей.'
assert _np0.allclose(_risk_values, _r.to_numpy(dtype=float), rtol=0, atol=1e-9), 'risk — вероятность класса 1 (уйдёт) для каждого гостя по его исходному индексу: второй столбец predict_proba. Не переставляйте одни вероятности между ID.'
_top = need('top', (_pd0.Series, _pd0.DataFrame))
_top_key = _top.index
if isinstance(_top, _pd0.DataFrame):
    assert _top.columns.is_unique and 'risk' in _top, 'top: в таблице нужен отдельный столбец risk с вероятностью ухода.'
    _top_values = _top['risk']
else:
    _top_values = _top
_expected_ids = _pd0.Index(_g.loc[_t.index, 'guest_id'])
if isinstance(_top, _pd0.DataFrame) and 'guest_id' in _top:
    _keys_ok = _pd0.Index(_top['guest_id']).equals(_expected_ids)
else:
    _keys_ok = _top_key.equals(_t.index) or _top_key.equals(_expected_ids)
assert _keys_ok, 'top: проверьте 60 гостей и порядок строк — сначала больший риск, при равенстве меньший guest_id.'
assert _pd0.api.types.is_numeric_dtype(_top_values) and _np0.allclose(_top_values.to_numpy(dtype=float), _t, rtol=0, atol=1e-9), 'top: каждой строке должна соответствовать вероятность ухода этого гостя из risk.'
assert list(need('top_ids')) == list(_g.loc[_t.index, 'guest_id']), 'top_ids — список guest_id гостей из top. Если в top уже есть guest_id, возьмите его из столбца или индекса. Если индекс обозначает строку исходной таблицы, найдите по нему guest_id в g. Сверьте порядок при равном риске.'
_tr = _yte.loc[_t.index].mean()
assert close(need('top_rate'), round(_tr, 3)), f'top_rate = {need("top_rate")}, а ожидалось {round(_tr, 3)}. По top_ids найдите в g исходные индексы гостей и выберите по ним строки y_test.'
assert close(need('lift'), round(_tr / _yte.mean(), 1)), f'lift = {need("lift")}, а ожидалось {round(_tr / _yte.mean(), 1)}.'
assert close(need('already_gone'), round((_Xte.loc[_t.index, 'days_since_last'] > 45).mean(), 3)), f'already_gone = {need("already_gone")}. По top_ids найдите в g исходные индексы гостей, выберите по ним days_since_last из X_test и посчитайте долю значений больше 45.'
_current = _pd0.read_csv('guests_current.csv').set_index('guest_id')
assert 'churned' not in _current and 'card_blocked' not in _current, 'В рабочем срезе нет будущей метки и блокировки.'
_current['avg_check'] = _current['avg_check'].fillna(0)
_current_X = _pd0.get_dummies(_current.drop(columns='snapshot_date'), dtype=int).reindex(columns=_Xtr.columns, fill_value=0)
assert _np0.allclose(_m.predict_proba(_current_X),_reference_model.predict_proba(_current_X),rtol=0,atol=1e-12), 'Рабочие вероятности должны получаться из того же леса, обученного только на train.'
_current_w = _pd0.Series(_m.predict_proba(_current_X)[:,1], index=_current.index)
_current_got = need('current_risk', _pd0.Series)
assert _current_got.index.is_unique and set(_current_got.index) == set(_current_w.index), 'current_risk: сохраните guest_id всех рабочих кандидатов без повторов и пропусков; порядок строк может быть любым.'
assert _np0.allclose(_current_got.reindex(_current_w.index), _current_w), 'current_risk: каждому guest_id должна соответствовать вероятность переданной модели по свежим признакам. Не переставляйте одни вероятности между гостями.'
_order = _current_w.sort_index().sort_values(ascending=False, kind='stable').head(int(len(_current) * 0.1)).index.tolist()
assert list(need('current_ids')) == _order, 'Рабочий список: 10 % рабочего пула по риску, при равенстве меньший guest_id.'

_rule = _Xte.loc[_g.loc[_Xte.index].sort_values('guest_id').index, 'days_since_last'].sort_values(ascending=False, kind='stable').head(60)
assert list(need('rule_top_ids')) == _g.loc[_rule.index, 'guest_id'].tolist(), 'Правило и модель сравниваем при одинаковых 60 местах и составе кандидатов, при ничьей меньший guest_id.'
assert close(need('rule_top_rate'), round(_yte.loc[_rule.index].mean(), 3)), 'Пересчитайте долю уходов в том же бюджете правила.'
```

### hint
Урок «Логистическая регрессия и вероятности»: `model.predict_proba(X_test)[:, 1]` — вероятность класса 1. Оберните в `pd.Series(..., index=X_test.index)`.

### hint
Если в `top` сохранился исходный индекс строки, возьмите `rows = top.index`. Если гости указаны по `guest_id` в индексе или столбце, найдите исходные индексы через `rows = g.index[g["guest_id"].isin(top_ids)]`. Затем `y_test.loc[rows].mean()` — доля ушедших, а `X_test.loc[rows, "days_since_last"]` — давность визита выбранных гостей.

### solution
```python
import pandas as pd
risk = pd.Series(model.predict_proba(X_test)[:, 1], index=X_test.index)
top = risk.loc[g.loc[risk.index].sort_values("guest_id").index].sort_values(ascending=False, kind="stable").head(60)
top_ids = list(g.loc[top.index, "guest_id"])
selected_churn_rate = y_test.loc[top.index].mean()
top_rate = round(selected_churn_rate, 3)
lift = round(selected_churn_rate / y_test.mean(), 1)
already_gone = round((X_test.loc[top.index, "days_since_last"] > 45).mean(), 3)
print(top_ids[:5], top_rate, lift, already_gone)
current = pd.read_csv('guests_current.csv').set_index('guest_id')
current['avg_check'] = current['avg_check'].fillna(0)
current_X = pd.get_dummies(current.drop(columns='snapshot_date'), dtype=int).reindex(columns=X_train.columns, fill_value=0)
current_risk = pd.Series(model.predict_proba(current_X)[:,1], index=current.index)
current_ids = current_risk.sort_index().sort_values(ascending=False, kind='stable').head(int(len(current) * 0.1)).index.tolist()

rule_top = X_test.loc[g.loc[X_test.index].sort_values('guest_id').index, 'days_since_last'].sort_values(ascending=False, kind='stable').head(60)
rule_top_ids = g.loc[rule_top.index, 'guest_id'].tolist()
rule_top_rate = round(y_test.loc[rule_top.index].mean(), 3)

```

### explain
В браузере в очереди леса 56 будущих уходов на 60 мест, в очереди по давности — 52 на 60. В локальном Python лес может дать другой результат, например 57 уходов на 60 мест. Доля уходов в браузерной очереди леса примерно в четыре раза выше доли на всём тесте. `already_gone` показывает, какая доля выбранных моделью гостей уже прошла порог в 45 дней.

Две октябрьские очереди оценены на одних и тех же 600 гостях с созревшими метками. Список из 240 декабрьских ID построен по отдельным признакам той же моделью. Качество на этом срезе можно измерить после 30 января. Насколько бонус меняет вероятность визита, проверяют в эксперименте с контролем.

## task: quiet | Шаг 10. Тихий риск | star

Отдел лояльности хочет изучить гостей, которые были у нас не более 45 дней назад. Бинарное правило относит их к тем, кто останется. Возьмите таких гостей тестовой части (`days_since_last <= 45`) и сохраните:

- `quiet_rate` — долю ушедших среди них (3 знака);
- `k` — 10 % от их числа, `int(len(...) * 0.1)`;
- `model_rate` — долю ушедших среди `k` гостей с наибольшим риском по модели (`nlargest(k)`, 3 знака);
- `days_rate` — то же, если отобрать `k` гостей с наибольшим `days_since_last` (тоже `nlargest(k)`, 3 знака) — «правило, доведённое до предела».

Лес из шага 8 — в `model`.


Для обоих списков при равенстве риска или давности берите меньший `guest_id`. Сначала упорядочите кандидатов по `g.loc[... , "guest_id"]`, затем используйте стабильную сортировку по показателю либо `nlargest(k, keep="first")`. Исходный числовой индекс — ключ строки, он не заменяет гостевой ID.

### setup
```python
import pandas as _pd0
import numpy as _np0
from sklearn.model_selection import train_test_split as _tts0, KFold as _KF0, cross_val_score as _cvs0
def _ref():
    _g = _pd0.read_csv('guests_churn.csv')
    _g['avg_check'] = _g['avg_check'].fillna(0)
    _y = _g['churned']
    _raw = _g.drop(columns=['guest_id', 'churned', 'card_blocked'])
    _tr, _te, _ytr, _yte = _tts0(_raw, _y, test_size=0.25, random_state=42, stratify=_y)
    _Xtr = _pd0.get_dummies(_tr, dtype=int)
    _Xte = _pd0.get_dummies(_te, dtype=int).reindex(columns=_Xtr.columns, fill_value=0)
    _X = _pd0.concat([_Xtr, _Xte]).reindex(_g.index)
    return _g, _X, _y, _Xtr, _Xte, _ytr, _yte, _KF0(n_splits=5, shuffle=True, random_state=42)
import pandas as pd
from sklearn.model_selection import train_test_split, KFold
g = pd.read_csv("guests_churn.csv")
g["avg_check"] = g["avg_check"].fillna(0)
y = g["churned"]
raw = g.drop(columns=["guest_id", "churned", "card_blocked"])
raw_train, raw_test, y_train, y_test = train_test_split(raw, y, test_size=0.25, random_state=42, stratify=y)
X_train = pd.get_dummies(raw_train, dtype=int)
X_test = pd.get_dummies(raw_test, dtype=int).reindex(columns=X_train.columns, fill_value=0)
X = pd.concat([X_train, X_test]).reindex(g.index)
kf = KFold(n_splits=5, shuffle=True, random_state=42)
from sklearn.ensemble import RandomForestClassifier
model = RandomForestClassifier(n_estimators=100, min_samples_leaf=3, random_state=0).fit(X_train, y_train)
```

### starter
```python
import pandas as pd
```

### check
```python
from sklearn.ensemble import RandomForestClassifier as _RF
_g, _X, _y, _Xtr, _Xte, _ytr, _yte, _k = _ref()
_m = _RF(n_estimators=100, min_samples_leaf=3, random_state=0).fit(_Xtr, _ytr)
_q = _Xte['days_since_last'] <= 45
_xq, _yq = _Xte[_q], _yte[_q]
assert close(need('quiet_rate'), round(_yq.mean(), 3)), f'quiet_rate = {need("quiet_rate")}, а ожидалось {round(_yq.mean(), 3)}. Гости теста с days_since_last <= 45.'
_kk = int(len(_xq) * 0.1)
assert need('k') == _kk, f'k = {need("k")}, а ожидалось {_kk}.'
_risk = _pd0.Series(_m.predict_proba(_xq)[:, 1], index=_xq.index)
_order = _g.loc[_xq.index].sort_values('guest_id').index
_r = _risk.loc[_order].sort_values(ascending=False, kind='stable').head(_kk)
assert close(need('model_rate'), round(_yq.loc[_r.index].mean(), 3)), f'model_rate = {need("model_rate")}, а ожидалось {round(_yq.loc[_r.index].mean(), 3)}. Риск считайте только для «тихих» гостей и берите nlargest(k).'
_dd = _xq.loc[_order, 'days_since_last'].sort_values(ascending=False, kind='stable').head(_kk)
assert close(need('days_rate'), round(_yq.loc[_dd.index].mean(), 3)), f'days_rate = {need("days_rate")}, а ожидалось {round(_yq.loc[_dd.index].mean(), 3)}. nlargest(k) по days_since_last среди тех же гостей.'
```

### hint
Маска `quiet = X_test["days_since_last"] <= 45`; дальше `X_test[quiet]`, `y_test[quiet]`.

### hint
Сначала `order = g.loc[Xq.index].sort_values("guest_id").index`. Риск — `pd.Series(model.predict_proba(Xq)[:, 1], index=Xq.index).loc[order].nlargest(k, keep="first")`; доля — `yq.loc[....index].mean()`. Для давности тоже используйте `.loc[order]` до отбора.

### solution
```python
import pandas as pd
quiet = X_test["days_since_last"] <= 45
Xq, yq = X_test[quiet], y_test[quiet]
quiet_rate = round(yq.mean(), 3)
k = int(len(Xq) * 0.1)
order = g.loc[Xq.index].sort_values("guest_id").index
risk = pd.Series(model.predict_proba(Xq)[:, 1], index=Xq.index)
by_model = risk.loc[order].sort_values(ascending=False, kind="stable").head(k)
model_rate = round(yq.loc[by_model.index].mean(), 3)
by_days = Xq.loc[order, "days_since_last"].sort_values(ascending=False, kind="stable").head(k)
days_rate = round(yq.loc[by_days.index].mean(), 3)
print(quiet_rate, k, model_rate, days_rate)
```

### explain
У 535 гостей последний визит был не более 45 дней назад. Среди них уходит около 15 %. В двух очередях по 53 места на этом срезе лес находит больше будущих уходов. В его прогнозе участвуют доступные на дату среза сигналы, включая число визитов, жалобы и стаж. Результат сравнения описывает отбор на этих гостях.

Гипотеза для новой проверки — среди недавно приходивших гостей очередь по риску даёт больше попаданий, чем очередь по давности. Проверьте её на другом срезе с созревшими метками. Влияние бонуса на визиты можно измерить отдельным A/B-тестом. В главе 7 появятся метрики для разбора ошибок отбора и автоматический подбор настроек через `GridSearchCV`.
