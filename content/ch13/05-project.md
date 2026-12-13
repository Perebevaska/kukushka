---
title: "Проект: о чём жалуются гости"
files: [reviews_text.csv, reviews_new.csv, reviews_new_gold.csv]
lead: "По учебным отзывам с карт найдите точку и неделю, где изменилась доля сигналов модели. Сравните долю сигналов и их основные темы в двух периодах, прочитайте примеры и предложите управляющей действие, которое поможет проверить причину."
recap:
  - "Сначала оцените модель на отложенных текстах. После оценки обучите её на полной исторической выборке."
  - "Проверьте F1 каждой темы, macro-F1 и количество прогнозов. Балансировка классов меняет и счётчики, и качество. Сравните их на одном тесте."
  - "Разметка карт может отличаться от ранних звёзд в приложении. Для вывода о реальных жалобах нужны независимо размеченные людьми отзывы из обоих периодов."
  - "У точки с самой большой долей сигналов в октябре и у точки с наибольшим приростом к сентябрю могут быть разные ID."
  - "Сначала определите, где изменилась доля сигналов. Проверьте гипотезу о причине по независимому операционному источнику."
  - "Поправка (p − FPR) / (TPR − FPR) требует переносимых на новую цель и период частот ошибок и ненулевого знаменателя."
  - "Покажите числители, знаменатели и исходные ID цитат. Цитата помогает понять конкретную ситуацию; распространённость темы оценивают по всем подходящим строкам."
---

## Задача

> С сентября собираем отзывы о наших кофейнях с онлайн-карт: файл `reviews_new.csv`, около 4800 отзывов за сентябрь и октябрь. Оценок там нет, тем тоже — только текст, дата и точка. Читать всё вручную некому.
>
> Хочу понимать: в какой кофейне гости стали недовольнее, чем раньше, с какой недели и на что жалуются. Подкрепите выводы цитатами — их я перешлю управляющим точек.
>
> *Управляющая сетью*

Для проекта пригодится первая сводка из [урока о разметке](03b-labels.html#первая-записка-управляющей). В ней вы сравнивали доли по отзывам и возвращались к тексту по ID. Здесь вы сами получите прогнозы для новой партии, выберете точку и неделю и подготовите письмо.

Для локальной работы скачайте [шаблон анализа отзывов](../notebooks/ch13-project-template.ipynb). В начале положите в папку `data/` только `reviews_text.csv` и `reviews_new.csv`. В браузере пройдите пять карточек от «Двух моделей» до «Тем и цитат». Для сохранения файлов перенесите свои расчёты в блокнот или локальный скрипт.

## Оцените две модели на истории

Обучите по одному конвейеру для низкого рейтинга (`rating <= 3`) и основной темы. Оба используют TF-IDF слов и биграмм и логистическую регрессию. Сначала разделите строки для каждой цели и оцените обе модели на отложенной четверти. Сохраните прогнозы на тесте, чтобы на них же сравнить знакомые и новые формулировки.

### Проверьте разбиение по тексту

Отзывы 41 и 73 могут иметь одинаковый текст. При разбиении по тексту они должны оказаться по одну сторону границы обучения. На общем групповом разбиении заново обучите обе модели и сравните оценки с первым тестом. Сохраните таблицу качества и ID группового теста. Это первая пауза. При возвращении к проекту по записи должно быть понятно, на каких отзывах получена каждая метрика.

{{practice: models}}

Карточку о редкой теме можно выполнить по желанию. Доля правильных ответов усредняет результат по отзывам, а macro-F1 даёт всем темам одинаковый вес.

{{practice: rare}}

## Выпустите прогнозы для новых отзывов

После оценки обучите оба финальных конвейера на всей истории. Примените их к `reviews_new.csv` и зафиксируйте порог сигнала 0,5. Если прогнозы вернулись в порядке 73, 41, первый принадлежит отзыву 73. Сохраните ID рядом с массивом прогнозов в порядке подачи текстов. При соединении используйте исходный `review_id` (`JOIN … USING (review_id)`).

Сохраните `predictions.csv` в UTF-8. В файле должно быть 4 800 строк данных и ровно одна строка на каждый исходный `review_id`. Одинаковые тексты с разными ID остаются отдельными публикациями. Ниже пример формата с условными значениями.

```csv
review_id,p_neg,neg,topic
N-50001,0.73152,1,доставка
N-50002,0.11234,0,кофе
```

`p_neg` — оценка вероятности низкого рейтинга, `neg` — целый флаг по порогу, `topic` — основная тема. Сохраните вероятность с исходной точностью. Проверьте число строк, уникальность и множество ID, а также соответствие флага вероятности. Например, для готовой таблицы `n` можно взять четыре указанные колонки и вызвать `.to_csv("predictions.csv", index=False)`. В браузерной карточке проверяется таблица `n`; CSV сохраните локально.

{{practice: score}}

## Выберите точку и понедельник

Возьмите сохранённые прогнозы. Сравните доли сентября и октября для всех точек. Запишите лидера по октябрьской доле и лидера по приросту. Затем выберите точку для проверки и объясните критерий. Для выбранной точки найдите понедельник скачка и сравните соседние недели по числу сигналов и общему числу отзывов. Проверьте, полная ли неделя и удерживается ли доля дальше. Если выбор меняется из-за малого объёма или неполной недели, запишите обе границы и обоснуйте ту, которую используете в письме.

{{practice: shops, weekly}}

## Сохраните сводную и письмо

Для поиска скачка вы сравнивали две соседние недели. В карточке «Темы и цитаты» возьмите весь поток. В «до» войдут все даты раньше выбранного понедельника, в «после» — сам понедельник и все даты до конца наблюдений. Чтобы понять, сохранилось ли изменение, посмотрите ещё и на каждую полную неделю после скачка. Если для письма вы выбрали только две недели, подпишите обе даты начала и конца и посчитайте обе доли заново для этих недель.

Выберите границу до чтения контрольных меток. В сводной для каждого периода у выбранной точки запишите две дроби:

- Число сигналов / все отзывы точки.
- Число сигналов выбранной темы / все сигналы точки.

Сохраните сводную как `summary.csv`. Например, столбцы могут называться `shop_id,change_date,period,reviews,signals,topic,topic_signals`. Для каждой дроби сохраните оба счётчика; долю можно добавить отдельной колонкой. Строка с условными значениями для периода «до» может выглядеть так: `A,2026-09-14,до,40,12,доставка,5`. Она даёт долю сигналов 12/40 и долю доставки среди сигналов 5/12. Единица подсчёта — опубликованный отзыв. Для доли недовольных гостей потребовались бы ID гостей и сведения о числе посетителей.

{{practice: why}}

Сохраните `letter.md` для управляющей. Укажите точку, понедельник начала периода «после» и обе дроби для каждого периода. Отметьте малые группы, если они меняют вывод. Приведите дословную цитату, её `review_id` и неделю. Какую деталь не передаёт основная тема модели? Какой факт управляющая может проверить в журнале заказа? Например, журнал доставок позволит отдельно посчитать долю опозданий среди всех доставок точки за эти недели. Для оценки обоснованных жалоб в реальном потоке опишите, как независимо разметить выборки обоих периодов по одной инструкции и оценить неопределённость.

Это вторая пауза. К этому моменту должны быть сохранены прогнозы, сводная и письмо. Сверьте одну цепочку от исходного ID до прогноза, недели и цитаты. Для этой части проекта понадобились только история и новые отзывы.

## После проекта

### Поправка по учебной разметке по желанию

Открывайте `reviews_new_gold.csv` после сохранения выпуска, сводной и письма. Сверьте метки с прогнозами по `review_id`. Если метки есть только у части отзывов, считайте частоты и доли среди совпавших ID и укажите охват. В карточке ниже используется одна учебная дата, чтобы сравнить способы расчёта. В письме остаётся ваша граница.

Рассмотрим 1 000 отзывов. Из них 100 содержат жалобу. Модель отметила 90 из этих 100 (TPR = 90 %) и ошибочно отметила 45 из 900 отзывов без жалобы (FPR = 5 %).

::: figure share-adjust
В примере модель дала 135 сигналов на 1 000 отзывов, доля сигналов 13,5 %. По известным частотам ошибок восстанавливается доля отзывов с жалобой 10 %.
:::

::: quiz
На что опираться, чтобы скорректировать долю сигналов модели при выборочной проверке отзывов?

- [x] Частоты обнаружений и ложных срабатываний по эталонной разметке
  > По эталону оцените FPR и TPR. Для переноса поправки на другие недели нужно проверить применимость частот ошибок и учесть неопределённость оценки.
- [ ] Число сигналов до и после выбранной даты без проверки исходных отзывов
  > Можно посчитать изменение доли сигналов. Для поправки сведений об ошибках пока нет.
- [ ] Размер словаря модели и среднюю длину отзыва в каждом из двух периодов
  > Эти величины описывают тексты. По ним нельзя посчитать, сколько жалоб модель пропустила.
- [ ] Долю отмеченных моделью отзывов, для которых менеджер подтвердил жалобу
  > Проверка только отмеченных отзывов не показывает, сколько жалоб пропущено среди остальных.
:::

{{practice: adjust}}

### Перенос в службу поддержки

За каждую из двух недель поддержка получила по 1 000 обращений. В первую неделю прежняя версия классификатора отметила 100 обращений. Со второй недели работает новая версия, она отметила 140. Руководитель предлагает написать «доля обоснованных жалоб выросла на 4 процентных пункта» и перевести сотрудника из другой очереди.

Какое решение вы подпишете сегодня? Что запросите для следующего решения? Обоснуйте ответ числами. Запишите ответ перед открытием разбора.

<details>
<summary>Разбор после собственного решения</summary>

Очередь выросла со 100 до 140 сигналов на 1000 обращений. Если каждый сигнал проверяет сотрудник, нагрузка выросла на 40 проверок. Чтобы решить, выросла ли доля обоснованных жалоб, независимо разметьте выборки из всех обращений обеих недель, включая обращения без сигнала. Используйте одно определение жалобы и оцените неопределённость разницы. Прогон обеих версий по одним и тем же ID поможет отдельно измерить влияние смены классификатора.

</details>

## task: models | Шаг 1. Две модели | base

**1. Разбиения по строкам.** Оцените на отложенной четверти (`train_test_split(..., test_size=0.25, random_state=42, stratify=...)`) две модели вида `make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(max_iter=1000))`: тональность (цель `(rating <= 3).astype(int)`) и тему (цель `topic`). Сохраните `acc_sent` и `acc_topic` — доли правильных на тесте (3 знака). Сохраните прогнозы каждого теста, чтобы посчитать метрики для разных групп без повторного обучения.

**2. Проверка повторов.** Сохраните `text_quality` — DataFrame с индексом `повторы`, `новые`, `без пересечения` и колонками `n_sent`, `acc_sent`, `n_topic`, `acc_topic`, `macro_f1_topic`. В первых двух строках разделите тест каждой модели по точному совпадению текста с обучением. В третьей используйте общие индексы `GroupShuffleSplit(n_splits=1, test_size=.25, random_state=42)` с `groups=r["text"]`: одинаковая фраза целиком попадает на одну сторону. Сохраните список ID из этой контрольной части в `group_test_ids`. Для каждой строки считайте macro-F1 по полному списку тем, с `zero_division=0`. Числа округлите до трёх знаков.

**3. Финальное обучение.** Создайте два новых конвейера `sent` и `topic_model` и обучите их на всех 2 400 отзывах для следующего шага.

### starter
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score

r = pd.read_csv("reviews_text.csv")
y = (r["rating"] <= 3).astype(int)

def new_model():
    return make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(max_iter=1000))

```

### check
```python
import pandas as _pd
from sklearn.model_selection import GroupShuffleSplit as _GSS, train_test_split as _split
from sklearn.pipeline import make_pipeline as _pipe
from sklearn.feature_extraction.text import TfidfVectorizer as _TF
from sklearn.linear_model import LogisticRegression as _LR
from sklearn.metrics import f1_score as _f1

def _model():
    return _pipe(_TF(ngram_range=(1, 2)), _LR(max_iter=1000))

_history = _pd.read_csv("reviews_text.csv")
_text = _history["text"]
_low_rating = (_history["rating"] <= 3).astype(int)
_group_train, _group_test = next(_GSS(n_splits=1, test_size=.25, random_state=42).split(_history, groups=_text))
_ids = list(need("group_test_ids"))
assert len(_ids) == len(_group_test) and set(_ids) == set(_history.iloc[_group_test]["review_id"]), (
    "Сверьте ID из тестовой части общего разбиения по текстам."
)
_quality = need("text_quality", _pd.DataFrame)
_groups = {"повторы", "новые", "без пересечения"}
_metrics = {"n_sent", "acc_sent", "n_topic", "acc_topic", "macro_f1_topic"}
assert _quality.index.is_unique and _groups <= set(_quality.index), "Сверьте три подписи групп в text_quality."
assert _quality.columns.is_unique and _metrics <= set(_quality.columns), "Сверьте названия показателей text_quality."

_new_texts = _pd.read_csv("reviews_new.csv")["text"]
for _label, _target, _final_name in [("sent", _low_rating, "sent"), ("topic", _history["topic"], "topic_model")]:
    _train, _test = _split(_history.index, test_size=.25, random_state=42, stratify=_target)
    _prediction = _model().fit(_text.iloc[_train], _target.iloc[_train]).predict(_text.iloc[_test])
    _truth = _target.iloc[_test].to_numpy()
    _acc = f"acc_{_label}"
    assert close(need(_acc), (_prediction == _truth).mean(), .00050001), f"{_acc}: доля правильных на полном обычном тесте."
    _repeated = _text.iloc[_test].isin(_text.iloc[_train]).to_numpy()
    _group_prediction = _model().fit(_text.iloc[_group_train], _target.iloc[_group_train]).predict(_text.iloc[_group_test])
    for _group, _pred, _true in [
        ("повторы", _prediction[_repeated], _truth[_repeated]),
        ("новые", _prediction[~_repeated], _truth[~_repeated]),
        ("без пересечения", _group_prediction, _target.iloc[_group_test].to_numpy()),
    ]:
        assert _quality.loc[_group, f"n_{_label}"] == len(_true), f"{_group}: проверьте число текстов для {_label}."
        assert close(_quality.loc[_group, _acc], (_pred == _true).mean(), .00050001), f"{_group}: пересчитайте accuracy для {_label}."
        if _label == "topic":
            _macro = _f1(_true, _pred, labels=sorted(_target.unique()), average="macro", zero_division=0)
            assert close(_quality.loc[_group, "macro_f1_topic"], _macro, .00050001), f"{_group}: пересчитайте macro-F1 на этой же выборке."

    _reference = _model().fit(_text, _target).predict(_new_texts)
    _final_prediction = need(_final_name).predict(_new_texts)
    assert (_final_prediction == _reference).mean() > 0.99, f"{_final_name}: обучите финальную модель на всей истории."
```

### hint
Используйте `new_model()` шесть раз: два обучения на обычных разбиениях, два на общем разбиении по тексту и два на полной истории. Для строк «повторы» и «новые» разделите уже полученные прогнозы обычного теста по маске.

### hint
Для отметки дословных повторов удобно использовать `X_test.isin(X_train)`. Индексы разбиения по группам возвращает `next(splitter.split(r, groups=r["text"]))`. Два разбиения строк: для тональности `stratify=y`, для темы `stratify=r["topic"]`. Финальные модели: `new_model().fit(r["text"], y)` и `new_model().fit(r["text"], r["topic"])`.

### solution
```python
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

r = pd.read_csv("reviews_text.csv")
texts = r["text"]
y = (r["rating"] <= 3).astype(int)
topics = r["topic"]

def new_model():
    return make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(max_iter=1000))

# Обычные разбиения для двух целей.
targets = {"sent": y, "topic": topics}
ordinary_tests = {}
for label, target in targets.items():
    train, test = train_test_split(r.index, test_size=.25, random_state=42, stratify=target)
    prediction = new_model().fit(texts.iloc[train], target.iloc[train]).predict(texts.iloc[test])
    ordinary_tests[label] = (train, test, prediction)

sent_test = ordinary_tests["sent"][1]
topic_test = ordinary_tests["topic"][1]
acc_sent = round(accuracy_score(y.iloc[sent_test], ordinary_tests["sent"][2]), 3)
acc_topic = round(accuracy_score(topics.iloc[topic_test], ordinary_tests["topic"][2]), 3)
print(acc_sent, acc_topic)

# Общий групповой тест и сравнение с обычными тестами.
splitter = GroupShuffleSplit(n_splits=1, test_size=.25, random_state=42)
group_train, group_test = next(splitter.split(r, groups=texts))
group_test_ids = r.iloc[group_test]["review_id"].tolist()
assert set(texts.iloc[group_train]).isdisjoint(texts.iloc[group_test])

text_quality = pd.DataFrame(index=["повторы", "новые", "без пересечения"])
for label, target in targets.items():
    train, test, prediction = ordinary_tests[label]
    repeated = texts.iloc[test].isin(texts.iloc[train]).to_numpy()
    group_prediction = new_model().fit(texts.iloc[group_train], target.iloc[group_train]).predict(texts.iloc[group_test])
    for subset, test_ids, predicted in [
        ("повторы", test[repeated], prediction[repeated]),
        ("новые", test[~repeated], prediction[~repeated]),
        ("без пересечения", group_test, group_prediction),
    ]:
        truth = target.iloc[test_ids]
        text_quality.loc[subset, "n_" + label] = len(truth)
        text_quality.loc[subset, "acc_" + label] = round(accuracy_score(truth, predicted), 3)
        if label == "topic":
            text_quality.loc[subset, "macro_f1_topic"] = round(f1_score(
                truth, predicted, average="macro", labels=sorted(topics.unique()), zero_division=0), 3)
print(text_quality)

# Обучение перед выпуском на новых отзывах.
sent = new_model().fit(texts, y)
topic_model = new_model().fit(texts, topics)
```

### explain
В случайном тесте по тональности accuracy равна 0,939 на 82 дословных повторах и 0,944 на 518 новых текстах. По теме на 81 повторе accuracy и macro-F1 равны 1,000, а на 519 новых текстах они равны 0,792 и 0,761. При разбиении по самой формулировке все 592 проверочных отзыва содержат фразы, отсутствующие в обучении. Здесь accuracy по тональности составила 0,953, по теме — 0,816, macro-F1 тем — 0,794. Размеры групп различаются, потому что случайные разбиения стратифицированы отдельно по каждой цели. Для отчёта о переносе на следующие формулировки укажите способ разделения вместе с результатом и единицей подсчёта.

## task: rare | Шаг 1 б. Редкая тема: F1 вместо доли правильных | star

Доля правильных у модели тем — около 82 %, но в отчёте управляющей будут **счётчики по темам**, и важна каждая тема, в том числе редкая. Доля правильных усредняет по отзывам: частая тема «кофе» тянет её вверх, а провал на редкой теме почти не виден. Поэтому смотрят F1 по каждому классу и **macro-F1** — простое среднее F1 по классам, где редкая тема весит столько же, сколько частая.

На том же разбиении, что в шаге 1 (тема, `stratify=r["topic"]`), обучите модель `new_model()` и сохраните:

- `f1_by_topic` — словарь «тема → F1 на тесте» (3 знака), `macro_f1` (3 знака);
- `rarest` — тему, которой меньше всего в тесте, и `worst` — тему с наименьшим F1;
- `count_ratio` — отношение числа прогнозов редчайшей темы к числу её тестовых меток: число отзывов, которые модель **назвала** этой темой, делённое на настоящее число в тесте (3 знака);
- `f1_rare_balanced` — F1 редчайшей темы у той же модели с `LogisticRegression(max_iter=1000, class_weight="balanced")` (3 знака).


При расчёте F1 передавайте полный список шести тем через `labels=sorted(r["topic"].unique())` и `zero_division=0`. Тема без верных прогнозов получает F1 = 0; в macro-F1 она сохраняет тот же вес, что остальные.

### starter
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score

r = pd.read_csv("reviews_text.csv")

def new_model(class_weight=None):
    return make_pipeline(TfidfVectorizer(ngram_range=(1, 2)),
                         LogisticRegression(max_iter=1000, class_weight=class_weight))

X_train, X_test, t_train, t_test = train_test_split(
    r["text"], r["topic"], test_size=0.25, random_state=42, stratify=r["topic"])

```

### check
```python
import pandas as _pd
from sklearn.model_selection import train_test_split as _tts
from sklearn.pipeline import make_pipeline as _mp
from sklearn.feature_extraction.text import TfidfVectorizer as _TF
from sklearn.linear_model import LogisticRegression as _LR
from sklearn.metrics import f1_score as _f1
r0 = _pd.read_csv('reviews_text.csv')
a, b, c, d = _tts(r0['text'], r0['topic'], test_size=0.25, random_state=42, stratify=r0['topic'])
p = _mp(_TF(ngram_range=(1, 2)), _LR(max_iter=1000)).fit(a, c).predict(b)
labs = sorted(r0['topic'].unique())
f = dict(zip(labs, [round(float(v), 3) for v in _f1(d, p, average=None, labels=labs)]))
got = need('f1_by_topic', dict)
assert all(k in got and close(got[k], v, 0.0015) for k, v in f.items()), f'f1_by_topic = {got}, а нужно {f}. f1_score(..., average=None, labels=...) возвращает F1 по каждому классу в порядке labels.'
assert close(need('macro_f1'), round(float(_f1(d, p, average="macro")), 3), 0.0015), f'macro_f1 = {need("macro_f1")}.'
rare = d.value_counts().idxmin()
assert need('rarest') == rare, f'rarest = {need("rarest")!r}. Считайте по тесту: t_test.value_counts().'
assert need('worst') == min(f, key=f.get), f'worst = {need("worst")!r}.'
cr = round(float((p == rare).sum() / (d == rare).sum()), 3)
assert close(need('count_ratio'), cr, 0.0015), f'count_ratio = {need("count_ratio")}, а нужно {cr}: (pred == тема).sum() / (t_test == тема).sum().'
pb = _mp(_TF(ngram_range=(1, 2)), _LR(max_iter=1000, class_weight='balanced')).fit(a, c).predict(b)
fb = round(float(_f1(d, pb, labels=[rare], average=None)[0]), 3)
assert close(need('f1_rare_balanced'), fb, 0.0015), f'f1_rare_balanced = {need("f1_rare_balanced")}, а нужно {fb}.'
```

### hint
F1 по каждой теме сразу — `f1_score(t_test, pred, average=None, labels=labels)`, где `labels = sorted(r["topic"].unique())`; результат — массив в том же порядке, что `labels`. Macro-F1 — `average="macro"`.

### hint
Редчайшая тема — `t_test.value_counts().idxmin()`, худшая по F1 — `min(f1_by_topic, key=f1_by_topic.get)`. Сколько раз модель назвала тему: `(pred == rarest).sum()`.

### hint
```python
pred = new_model().fit(X_train, t_train).predict(X_test)
labels = sorted(r["topic"].unique())
f1_by_topic = {k: round(float(v), 3) for k, v in zip(labels, f1_score(t_test, pred, average=None, labels=labels))}
...
pred_b = new_model("balanced").fit(X_train, t_train).predict(X_test)
f1_rare_balanced = round(float(f1_score(t_test, pred_b, labels=[rarest], average=None)[0]), 3)
```

### solution
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score

r = pd.read_csv("reviews_text.csv")

def new_model(class_weight=None):
    return make_pipeline(TfidfVectorizer(ngram_range=(1, 2)),
                         LogisticRegression(max_iter=1000, class_weight=class_weight))

X_train, X_test, t_train, t_test = train_test_split(
    r["text"], r["topic"], test_size=0.25, random_state=42, stratify=r["topic"])

pred = new_model().fit(X_train, t_train).predict(X_test)
labels = sorted(r["topic"].unique())
f1_by_topic = {k: round(float(v), 3) for k, v in zip(labels, f1_score(t_test, pred, average=None, labels=labels, zero_division=0))}
macro_f1 = round(float(f1_score(t_test, pred, average="macro", labels=labels, zero_division=0)), 3)
rarest = t_test.value_counts().idxmin()
worst = min(f1_by_topic, key=f1_by_topic.get)
count_ratio = round(float((pred == rarest).sum() / (t_test == rarest).sum()), 3)

pred_b = new_model("balanced").fit(X_train, t_train).predict(X_test)
f1_rare_balanced = round(float(f1_score(t_test, pred_b, labels=[rarest], average=None, zero_division=0)[0]), 3)
print(f1_by_topic, macro_f1, rarest, worst, count_ratio, f1_rare_balanced)
```

### explain
Самая редкая тема — «атмосфера» (58 отзывов в тесте), и у неё же худший F1 — около 0.74 против 0.89 у «кофе». Macro-F1 около 0.79 — ниже доли правильных 0.82: среднее по классам честнее показывает слабые места. Главное для отчёта — `count_ratio` около 0.69: модель редко ошибается, когда говорит «атмосфера» (точность 0.90), но пропускает почти 40 % таких отзывов, и модель присвоила эту тему примерно на 31 % меньшему числу отзывов, чем указано в метках. С `class_weight="balanced"` ошибка на редком классе стоит дороже, полнота «атмосферы» растёт до 0.76, F1 — до 0.76, а общая доля правильных падает до 0.81: модель жертвует частым «кофе». Какую модель брать, зависит от вопроса: для **счётчиков по темам** важнее не занижать редкие темы, для **одного прогноза на отзыв** — общая точность. Ошибка, которую легко сделать: смотреть `average="weighted"` — оно взвешивает по числу отзывов и почти совпадает с долей правильных, то есть прячет ту же проблему.

## task: score | Шаг 2. Разметка новых отзывов | base

Модели `sent` и `topic_model` уже обучены и доступны в редакторе. Для этого проекта порог сигнала задан заранее — 0,5. Присоединяйте вероятности и темы по `review_id`, сохраняя исходные `shop_id`, дату и текст. Перестановка прогнозов в отдельной таблице не должна менять, чьему отзыву они принадлежат. Загрузите `reviews_new.csv` в `n` (дата — `datetime`) и добавьте колонки: `p_neg` — оценка моделью вероятности низкого рейтинга (не выше трёх звёзд), `neg` — 1, если `p_neg >= 0.5`, иначе 0, `topic` — предсказанная тема, `period` — `"после"` для дат с 2026-10-01 включительно и `"до"` для остальных. Сохраните `n_after` — число отзывов в периоде «после».

### setup
```python
import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
_r = pd.read_csv("reviews_text.csv")
sent = make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(max_iter=1000)).fit(_r["text"], (_r["rating"] <= 3).astype(int))
topic_model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(max_iter=1000)).fit(_r["text"], _r["topic"])
```

### starter
```python
import numpy as np
import pandas as pd

n = pd.read_csv("reviews_new.csv", parse_dates=["date"])

```

### check
```python
import numpy as _np
import pandas as _pd
from sklearn.pipeline import make_pipeline as _pipe
from sklearn.feature_extraction.text import TfidfVectorizer as _TF
from sklearn.linear_model import LogisticRegression as _LR

def _model():
    return _pipe(_TF(ngram_range=(1, 2)), _LR(max_iter=1000))

_history = _pd.read_csv("reviews_text.csv")
n0 = _pd.read_csv("reviews_new.csv", parse_dates=["date"])
_low_rating = (_history["rating"] <= 3).astype(int)
_prob = _model().fit(_history["text"], _low_rating).predict_proba(n0["text"])[:, 1]
_topics = _model().fit(_history["text"], _history["topic"]).predict(n0["text"])

n = need("n", _pd.DataFrame)
_columns = {"review_id", "date", "shop_id", "text", "p_neg", "neg", "topic", "period"}
assert n.columns.is_unique and _columns <= set(n.columns), "Сверьте обязательные колонки n."
assert n["review_id"].is_unique and set(n["review_id"]) == set(n0["review_id"]), (
    "Сохраните все исходные review_id без пропусков и дублей."
)
n = n.set_index("review_id").reindex(n0["review_id"])
assert _pd.api.types.is_datetime64_any_dtype(n["date"]), 'Колонка date должна быть датой: parse_dates=["date"].'
for _column in ("date", "shop_id", "text"):
    assert n[_column].tolist() == n0[_column].tolist(), f"{_column}: исходное значение не соответствует review_id."
assert _np.allclose(n["p_neg"], _prob, atol=1e-6, rtol=0), (
    "p_neg — вероятность низкого рейтинга по модели, обученной на всей истории. Сохраните соответствие review_id."
)
assert _np.array_equal(n["neg"], _prob >= .5), "Для каждого review_id запишите флаг 0/1 по порогу 0,5."
assert _np.array_equal(n["topic"], _topics), "Присоедините к каждому review_id прогноз темы по его тексту."
want = _np.where(n0["date"] >= "2026-10-01", "после", "до")
assert _np.array_equal(n["period"], want), "period: «после» начинается 1 октября включительно."
assert need("n_after") == int((want == "после").sum()), "n_after: число отзывов за октябрь."
```

### hint
Модели уже обучены — здесь только применение: `predict_proba` для вероятности, `predict` для темы.

### hint
`sent.predict_proba(n["text"])[:, 1]`; `np.where(n["date"] >= "2026-10-01", "после", "до")`.

### solution
```python
import numpy as np
import pandas as pd

n = pd.read_csv("reviews_new.csv", parse_dates=["date"])
n["p_neg"] = sent.predict_proba(n["text"])[:, 1]
n["neg"] = (n["p_neg"] >= 0.5).astype(int)
n["topic"] = topic_model.predict(n["text"])
n["period"] = np.where(n["date"] >= "2026-10-01", "после", "до")
n_after = int((n["period"] == "после").sum())
print(n.sample(5, random_state=1)[["text", "p_neg", "topic"]])
```

### explain
Цель старой модели — низкая оценка (`rating <= 3`), цель нового отчёта — жалоба в смысле текста по согласованной инструкции. Эти определения могут расходиться: низкая звезда без жалобы и жалоба с высокой звездой требуют отдельной ручной разметки. Перед любыми выводами стоит прочитать пару десятков размеченных строк: новые отзывы пришли из другого источника, и если бы там писали иначе (длиннее, с жаргоном, на другие темы), модель могла бы тихо ошибаться. Похожесть текстов не доказывает перенос качества: независимо и вслепую разметьте часть новой партии из обоих периодов по одному правилу; покажите численности и знаменатели.

## task: shops | Шаг 3. Уровень и рост | base

Таблица `n` с исходными отзывами, датами, точками и сигналом модели уже загружена в редактор. Для первой сверки сравните сентябрь и октябрь. Посчитайте по каждой точке долю отзывов с сигналом модели (`neg`) до 1 октября и начиная с этой даты. Сохраните `by_shop` — DataFrame с индексом `shop_id` и колонками `до`, `после`, `рост` (`после − до`), все — 3 знака, отсортированный по `рост` по убыванию. В `worst_level` — точку с наибольшей долей «после», в `worst_growth` — с наибольшим ростом.

### setup
```python
import numpy as np
import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
_r = pd.read_csv("reviews_text.csv")
sent = make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(max_iter=1000)).fit(_r["text"], (_r["rating"] <= 3).astype(int))
topic_model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(max_iter=1000)).fit(_r["text"], _r["topic"])
n = pd.read_csv("reviews_new.csv", parse_dates=["date"])
n["p_neg"] = sent.predict_proba(n["text"])[:, 1]
n["neg"] = (n["p_neg"] >= 0.5).astype(int)
n["topic"] = topic_model.predict(n["text"])
n["period"] = np.where(n["date"] >= "2026-10-01", "после", "до")
```

### starter
```python
by_shop = ...
```

### check
```python
import numpy as _np
import pandas as _pd
from sklearn.pipeline import make_pipeline as _pipe
from sklearn.feature_extraction.text import TfidfVectorizer as _TF
from sklearn.linear_model import LogisticRegression as _LR

def _model():
    return _pipe(_TF(ngram_range=(1, 2)), _LR(max_iter=1000))

_history = _pd.read_csv("reviews_text.csv")
n0 = _pd.read_csv("reviews_new.csv", parse_dates=["date"])
_low_rating = (_history["rating"] <= 3).astype(int)
_prob = _model().fit(_history["text"], _low_rating).predict_proba(n0["text"])[:, 1]
n0["neg"] = _prob >= .5
n0["period"] = _np.where(n0["date"] >= "2026-10-01", "после", "до")
w = n0.groupby(['shop_id', 'period'])['neg'].mean().unstack()[['до', 'после']]
w['рост'] = w['после'] - w['до']
w = w.round(3).sort_values('рост', ascending=False)
b = need('by_shop', _pd.DataFrame)
assert b.columns.is_unique and set(b.columns) == {"до", "после", "рост"}, f"Колонки: {list(b.columns)}."
assert list(b.index) == list(w.index), f'Порядок точек: {list(b.index)}, а нужно {list(w.index)}.'
assert ((b - w).abs() < 0.0015).all().all(), 'Значения долей не совпадают.'
assert need('worst_level') == w['после'].idxmax(), f'worst_level = {need("worst_level")!r}.'
assert need('worst_growth') == w['рост'].idxmax(), f'worst_growth = {need("worst_growth")!r}.'
```

### hint
`n.groupby(["shop_id", "period"])["neg"].mean().unstack()` даст таблицу точки × периоды.

### hint
Рост — новый столбец `после − до`; сортировка — `.sort_values("рост", ascending=False)`; лидеры — `.idxmax()` по нужному столбцу.

### solution
```python
by_shop = n.groupby(["shop_id", "period"])["neg"].mean().unstack()[["до", "после"]]
by_shop["рост"] = by_shop["после"] - by_shop["до"]
by_shop = by_shop.round(3).sort_values("рост", ascending=False)
worst_level = by_shop["после"].idxmax()
worst_growth = by_shop["рост"].idxmax()
print(by_shop, worst_level, worst_growth)
```

### explain
Сравните лидера столбца «после» с лидером прироста. Доля сигналов модели относится к поступившим отзывам. Чтобы найти неделю изменения, понадобится другая группировка; граница календарных месяцев служила для предварительной сверки.

## task: weekly | Шаг 4. С какой недели | base

Таблица `n` с исходными отзывами, датами, точками и сигналом модели уже загружена в редактор. Соберите `weekly`: индекс — понедельник недели, столбцы — точки, значение — доля отзывов с сигналом модели. Выберите точку `focus_shop` и найдите её `jump_week` — неделю наибольшего роста относительно предшествующей. Перед расчётом разностей расположите недели по датам. В `sept_max` сохраните максимум недельной доли этой точки до `jump_week` (три знака). Постройте график и посмотрите, сколько отзывов было в неделю скачка и удержался ли уровень позже. Запишите, какую точку и дату возьмёте для разбора тем.


На графике покажите ту же зависимость: календарные недели и долю сигналов выбранной точки. Можно использовать линию или столбцы. Подписи, если вы их добавляете, должны соответствовать долям и выбранной точке. Порядок строк таблицы произвольный, если значения сохраняют свои даты и точки.


После вычисления `weekly` и самостоятельного выбора `focus_shop` в браузере для столбцов используйте прямой matplotlib:

```python static
fig, ax = plt.subplots()
ax.bar(weekly.index.to_pydatetime(), weekly[focus_shop].to_numpy(), width=4)
ax.set(xlabel="Понедельник недели", ylabel="Доля сигналов", title=str(focus_shop))
```

В текущей браузерной версии pandas `Series.plot(kind="bar")` с `DatetimeIndex` может завершиться `ValueError` ещё до проверки. Пример выше показывает ту же зависимость через matplotlib и не выбирает точку за вас.

### setup
```python
import numpy as np
import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
_r = pd.read_csv("reviews_text.csv")
sent = make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(max_iter=1000)).fit(_r["text"], (_r["rating"] <= 3).astype(int))
n = pd.read_csv("reviews_new.csv", parse_dates=["date"])
n["p_neg"] = sent.predict_proba(n["text"])[:, 1]
n["neg"] = (n["p_neg"] >= 0.5).astype(int)
```

### starter
```python
import pandas as pd
import matplotlib.pyplot as plt

```

### check
```python
import pandas as _pd
from sklearn.pipeline import make_pipeline as _pipe
from sklearn.feature_extraction.text import TfidfVectorizer as _TF
from sklearn.linear_model import LogisticRegression as _LR

def _model():
    return _pipe(_TF(ngram_range=(1, 2)), _LR(max_iter=1000))

_history = _pd.read_csv("reviews_text.csv")
n0 = _pd.read_csv("reviews_new.csv", parse_dates=["date"])
_low_rating = (_history["rating"] <= 3).astype(int)
_prob = _model().fit(_history["text"], _low_rating).predict_proba(n0["text"])[:, 1]
n0["neg"] = _prob >= .5
n0['week'] = n0['date'].dt.to_period('W').dt.start_time
w = n0.pivot_table(index='week', columns='shop_id', values='neg', aggfunc='mean')
got = need('weekly', _pd.DataFrame)
assert got.shape == w.shape, f'weekly.shape = {got.shape}, а нужно {w.shape}.'
assert got.index.is_unique and got.columns.is_unique and set(got.index)==set(w.index) and set(got.columns)==set(w.columns), 'weekly: сохраните уникальные даты недель и точки.'
assert ((got.reindex(index=w.index,columns=w.columns).values-w.values)**2).max()<1e-12, 'Доли должны соответствовать своей неделе и точке.'
_shop=need('focus_shop')
assert _shop in w.columns, 'Выберите точку из weekly.'
jw = w[_shop].diff().idxmax()
assert _pd.Timestamp(need('jump_week')) == jw, f'jump_week = {need("jump_week")}, а нужно {jw.date()}.'
sm = round(float(w.loc[w.index < jw, _shop].max()), 3)
assert close(need('sept_max'), sm, 0.0015), f'sept_max = {need("sept_max")}, а нужно {sm}.'

import numpy as _np
import matplotlib.dates as _md
from matplotlib.container import BarContainer as _BarContainer
_expected_dates = list(w.index)
_expected_values = w[_shop].to_numpy()
def _calendar_values(x, complete=True, axis=None, categorical=False):
    values=list(x)
    if not values: return None
    candidates=[]
    try: candidates.append([_pd.Timestamp(v.end_time).normalize() if isinstance(v,_pd.Period) else _pd.Timestamp(v).normalize() for v in values])
    except (ValueError,TypeError,OverflowError): pass
    try: candidates.append([_pd.Timestamp(_md.num2date(float(v))).tz_localize(None).normalize() for v in values])
    except (ValueError,TypeError,OverflowError): pass
    if categorical and axis is not None:
        try:
            locations=_np.asarray(axis.get_xticks(),dtype=float)
            labels=axis.get_xticklabels()
            mapped=[]
            for coordinate in values:
                matches=_np.flatnonzero(_np.isclose(locations,float(coordinate),rtol=0,atol=1e-8))
                if len(matches)!=1:
                    raise ValueError('Категориальный столбец должен иметь одну подпись даты на своей позиции.')
                text=labels[int(matches[0])].get_text().strip()
                mapped.append(_pd.Timestamp(text).normalize())
            candidates.append(mapped)
        except (ValueError,TypeError,OverflowError,IndexError):
            pass
    for dates in candidates:
        if complete and len(dates)==len(_expected_dates) and set(dates)==set(_expected_dates): return dates
        if not complete and all(date in _expected_dates for date in dates): return dates
    return None
def _matches_plot(x,y,shop=_shop,complete=True,axis=None,categorical=False):
    dates=_calendar_values(x,complete=complete,axis=axis,categorical=categorical)
    if dates is None: return False
    try:
        values=_np.asarray(y,dtype=float)
        expected=w.loc[dates,shop].to_numpy()
        return values.shape==expected.shape and _np.allclose(values,expected,atol=1e-6,rtol=0)
    except (ValueError,TypeError): return False
_plot_ok=False
for _fig in figs:
    for _ax in _fig.axes:
        _labels=' '.join([_ax.get_title(),*[_t.get_text() for _t in (_ax.get_legend().texts if _ax.get_legend() else [])]])
        _units=_ax.get_ylabel().lower()
        _mentioned_shops={str(_key) for _key in w.columns if str(_key) in _labels}
        if _mentioned_shops and _shop not in _mentioned_shops: continue
        if _units and not any(_unit in _units for _unit in ['дол','share','fraction']): continue
        for _line in _ax.lines:
            _named_shop=_line.get_label()
            if _named_shop in w.columns:
                assert _matches_plot(_line.get_xdata(orig=True),_line.get_ydata(),shop=_named_shop,complete=False), 'Каждая серия с названием точки должна показывать её действительные доли по датам, включая выделенную линию.'
            if _matches_plot(_line.get_xdata(orig=True),_line.get_ydata()): _plot_ok=True
        for _container in _ax.containers:
            if isinstance(_container,_BarContainer):
                _named_shop=_container.get_label()
                if _named_shop in w.columns:
                    assert _matches_plot([b.get_x()+b.get_width()/2 for b in _container.patches],[b.get_height() for b in _container.patches],shop=_named_shop,complete=False,axis=_ax,categorical=True), 'Каждая серия столбцов с названием точки должна показывать её действительные доли по датам.'
                if _matches_plot([b.get_x()+b.get_width()/2 for b in _container.patches],[b.get_height() for b in _container.patches],axis=_ax,categorical=True): _plot_ok=True
assert _plot_ok, 'Покажите недельные доли выбранной точки по реальным датам; подписи, если они есть, должны сохранять долю и выбранную точку. Подойдёт линия или столбцы.'
```

### hint
Неделя: `n["date"].dt.to_period("W").dt.start_time` — понедельник недели каждой даты.

### hint
`n.pivot_table(index="week", columns="shop_id", values="neg", aggfunc="mean")`; `weekly.sort_index()[focus_shop].diff().idxmax()`.

### solution
```python
import pandas as pd
import matplotlib.pyplot as plt

n["week"] = n["date"].dt.to_period("W").dt.start_time
weekly = n.pivot_table(index="week", columns="shop_id", values="neg", aggfunc="mean")
change_date,focus_shop=weekly.diff().stack().idxmax()
jump_week = weekly[focus_shop].diff().idxmax()
sept_max = round(float(weekly.loc[weekly.index < jump_week, focus_shop].max()), 3)
print(weekly.round(2))
print(jump_week.date(), sept_max)
ax = weekly.plot(figsize=(9, 4), color="lightgray", legend=False)
weekly[focus_shop].plot(ax=ax, color="crimson", lw=3, label=focus_shop)
ax.set_ylabel("доля сигналов модели"); ax.legend()
```

### explain
Положительная разность между неделями показывает момент изменения сигнала. Если в неделе всего два отзыва, одна дополнительная жалоба резко изменит долю. Для письма сравните объёмы до и после, а также несколько недель после скачка.

## task: why | Шаг 5. Темы и цитаты | base

Сохраните выбранную точку в `focus_shop`, дату раздела в `change_date`. Проверьте, что в каждом из двух периодов у точки есть хотя бы 30 отзывов. В редакторе уже есть таблица `n` со всеми прогнозами. Пересчитайте `period` по своей дате для всех отзывов, включая отзывы остальных точек. Для отзывов с сигналом модели посчитайте доли тем по периодам. Числитель — сигналы с данной основной темой, знаменатель — все сигналы соответствующего периода в той же группе. В строках таблиц укажите темы, встречающиеся среди сигналов в этой группе, в столбцах — «до» и «после». Доли можно округлить до трёх знаков. Тему с наибольшим ростом выберите по долям до округления. Для выбранной точки сохраните таблицу `kzn` (имя для сдачи), для остальных точек вместе — `others`. В `cause` запишите тему с наибольшим ростом доли. Из этой темы после границы возьмите до пяти текстов с наибольшей `p_neg` в порядке убывания и их исходные ID в том же порядке (`quotes` и `quote_ids`). Прочтите цитаты: действительно ли текст подтверждает тему модели?

### setup
```python
import numpy as np
import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
_r = pd.read_csv("reviews_text.csv")
sent = make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(max_iter=1000)).fit(_r["text"], (_r["rating"] <= 3).astype(int))
topic_model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(max_iter=1000)).fit(_r["text"], _r["topic"])
n = pd.read_csv("reviews_new.csv", parse_dates=["date"])
n["p_neg"] = sent.predict_proba(n["text"])[:, 1]
n["neg"] = (n["p_neg"] >= 0.5).astype(int)
n["topic"] = topic_model.predict(n["text"])
```

### starter
```python
focus_shop = ...
change_date = ...

```

### check
```python
import pandas as _pd
from sklearn.pipeline import make_pipeline as _pipe
from sklearn.feature_extraction.text import TfidfVectorizer as _TF
from sklearn.linear_model import LogisticRegression as _LR

def _model():
    return _pipe(_TF(ngram_range=(1, 2)), _LR(max_iter=1000))

_history = _pd.read_csv("reviews_text.csv")
n0 = _pd.read_csv("reviews_new.csv", parse_dates=["date"])
_low_rating = (_history["rating"] <= 3).astype(int)
_prob = _model().fit(_history["text"], _low_rating).predict_proba(n0["text"])[:, 1]
_topics = _model().fit(_history["text"], _history["topic"]).predict(n0["text"])
n0["p_neg"] = _prob
n0["neg"] = _prob >= .5
n0["topic"] = _topics
_shop=need('focus_shop');_date=_pd.Timestamp(need('change_date'))
assert _shop in set(n0.shop_id), 'Выберите существующую точку.'
assert n0.date.min() < _date < n0.date.max(), 'Дата разделяет наблюдавшиеся периоды.'
n0['period']=__import__('numpy').where(n0.date>=_date,'после','до')
_counts=n0[n0.shop_id==_shop].groupby('period').size()
assert set(_counts.index)=={'до','после'} and (_counts>=30).all(), 'Для сравнения нужно не меньше 30 отзывов точки в каждом периоде.'
bad=n0[n0['neg']==1]
k0 = bad[bad['shop_id'] == _shop]; o0 = bad[bad['shop_id'] != _shop]
kw = _pd.crosstab(k0['topic'], k0['period'], normalize='columns')
ow = _pd.crosstab(o0['topic'], o0['period'], normalize='columns')
k, o = need('kzn', _pd.DataFrame), need('others', _pd.DataFrame)
for _table, _reference, _scope in [(k, kw, f'точки {_shop}'), (o, ow, f'остальных точек, кроме {_shop}')]:
    assert _table.index.is_unique and set(_table.index) == set(_reference.index), f'Сверьте темы для {_scope}. Каждая тема из этой группы должна занимать одну строку.'
    assert _table.columns.is_unique and {'до', 'после'} <= set(_table.columns), 'Нужны уникальные столбцы «до» и «после».'
    _periods = ['до', 'после']
    _difference = (_table.loc[_reference.index, _periods] - _reference[_periods]).abs()
    assert (_difference <= .00050001).all().all(), f'Для {_scope} разделите число сигналов каждой темы на все сигналы той же группы в том же периоде.'
_rise = kw["после"] - kw["до"]
_cause = need("cause")
assert _cause in _rise.index and close(_rise.loc[_cause], _rise.max()), "Выберите тему с наибольшим ростом доли до округления."
_candidates = k0[(k0["period"] == "после") & (k0["topic"] == _cause)].set_index("review_id")
_best = _candidates["p_neg"].nlargest(5).tolist()
_quote_ids = list(need("quote_ids"))
assert len(_quote_ids) == len(_best) and len(set(_quote_ids)) == len(_quote_ids), (
    "Укажите до пяти разных ID, по одному для каждой цитаты."
)
assert set(_quote_ids) <= set(_candidates.index), "Цитаты должны принадлежать выбранной точке, теме и периоду «после»."
_selected = _candidates.loc[_quote_ids]
assert _selected["p_neg"].tolist() == _best, "Расположите цитаты по p_neg от большей к меньшей и возьмите первые пять."
assert need("quotes", list) == _selected["text"].tolist(), "Тексты цитат должны соответствовать исходным review_id."

```

### hint
Сначала пересчитайте период по `change_date`. Оставьте строки с `neg == 1`, затем разделите их по условию `shop_id == focus_shop`. Для каждой доли знаменатель — число отмеченных отзывов в соответствующей группе и периоде.

### hint
Фильтр по точке и `pd.crosstab(...)`; `cause = (kzn["после"] - kzn["до"]).idxmax()`. Для цитат — фильтр по периоду и теме, `.sort_values("p_neg", ascending=False)`, `.head(5)`.

### solution
```python
import pandas as pd

_weeks=n.assign(week=n['date'].dt.to_period('W').dt.start_time).pivot_table(index='week',columns='shop_id',values='neg',aggfunc='mean')
change_date,focus_shop=_weeks.diff().stack().idxmax()
change_date=pd.Timestamp(change_date)
n=n.copy()
n['period']=__import__('numpy').where(n['date']>=change_date,'после','до')
bad = n[n["neg"] == 1]
kb = bad[bad["shop_id"] == focus_shop]
ob = bad[bad["shop_id"] != focus_shop]
kzn = pd.crosstab(kb["topic"], kb["period"], normalize="columns")
others = pd.crosstab(ob["topic"], ob["period"], normalize="columns")
cause = (kzn["после"] - kzn["до"]).idxmax()
quotes = (kb[(kb["period"] == "после") & (kb["topic"] == cause)]
          .sort_values("p_neg", ascending=False)["text"].head(5).tolist())
print(kzn.round(2), others.round(2), cause, *quotes, sep="\n")
quote_ids = kb[(kb['period']=='после')&(kb['topic']==cause)].sort_values('p_neg',ascending=False)['review_id'].head(5).tolist()

```

### explain
Самая быстрорастущая тема у выбранной точки задаёт гипотезу. Например, жалобы на доставку можно сопоставить с долей опозданий в журнале заказов этой точки за те же недели. Укажите ID подходящих цитат и случаи, где тема модели расходится с содержанием.

## task: adjust | Шаг 6. Поправка на ошибки модели | star

Обозначим через q долю отзывов с жалобой, через p — долю сигналов. Тогда p = q · TPR + (1 − q) · FPR, откуда q = (p − FPR) / (TPR − FPR) при TPR ≠ FPR. Частоты ошибок должны относиться к той же цели, точке и периоду. Если они стабильны и TPR > FPR, рост p соответствует росту q. При TPR < FPR направление обратное. При TPR = FPR сигналы не позволяют восстановить долю жалоб. Смена частот ошибок тоже меняет картину: при доле жалоб 10 %, TPR 80 % и росте FPR с 2,22 % до 6,67 % доля сигналов вырастет с 10 % до 14 % без роста жалоб.

**1. Старый тест со звёздами.** Цель модели — рейтинг ≤ 3. На отложенной четверти размеченных отзывов вычислите `tpr` и `fpr`. Используйте разбиение и модель из шага 1. Примените эти две частоты к долям сигналов в KZN-2 до и после границы, сохраните поправки в словарь `adj = {"до": ..., "после": ...}` с точностью до трёх знаков.

Таблица `n` уже загружена. В `shop_id` записана точка, в `neg` — готовый сигнал модели (0 или 1), в `period` — период по дате отзыва. Используйте эти сигналы для KZN-2 в обеих частях задачи. Граница — **5 октября 2026 года**. Отзывы с этой даты включительно входят в «после». В собственном отчёте из шага `why` укажите выбранную вами дату. В какой период попадёт отзыв от 3 октября при границе 1 октября? А при границе 5 октября?

**2. Новая партия с метками жалоб.** Счётчики в таблице audit укажите точно. Доли можно округлить до трёх знаков после вычислений, поправку считайте по неокруглённым долям. В файле `reviews_new_gold.csv` поле `complaint` равно 1 для размеченной жалобы и 0 для остальных отзывов. Соедините строки из `n` с этой разметкой по `review_id`, затем выберите KZN-2. При частичном охвате в расчёте участвуют только ID с меткой, даже если исходный поток содержит больше строк. Соберите таблицу `audit` с индексом `period` и одной строкой на период.

| Поля | Что рассчитать в каждом периоде |
|---|---|
| `n`, `complaints` | Число размеченных отзывов и число жалоб по разметке. |
| `tpr`, `fpr` | Доля сигналов среди отзывов с жалобой и доля сигналов среди отзывов без жалобы. |
| `observed`, `manual` | Доля сигналов модели и доля жалоб по разметке среди всех размеченных отзывов. |
| `adjusted` | Поправка по частотам ошибок этого периода. |

Здесь метки жалоб создал генератор (`label_source = synthetic_kind_neg_or_mixed`). Почему совпадение с долей жалоб на тех же строках ещё не показывает точность на будущей неделе? Для вывода о реальном потоке потребуются новые отзывы обоих периодов с независимой человеческой разметкой и оценкой неопределённости.

### setup
```python
import numpy as np
import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
_r = pd.read_csv("reviews_text.csv")
sent = make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(max_iter=1000)).fit(_r["text"], (_r["rating"] <= 3).astype(int))
n = pd.read_csv("reviews_new.csv", parse_dates=["date"])
n["p_neg"] = sent.predict_proba(n["text"])[:, 1]
n["neg"] = (n["p_neg"] >= 0.5).astype(int)
n["period"] = np.where(n["date"] >= "2026-10-05", "после", "до")
```

### starter
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix

r = pd.read_csv("reviews_text.csv")
y = (r["rating"] <= 3).astype(int)
X_train, X_test, y_train, y_test = train_test_split(r["text"], y, test_size=0.25, random_state=42, stratify=y)

```

### check
```python
import pandas as _pd
from sklearn.model_selection import train_test_split as _tts
from sklearn.pipeline import make_pipeline as _mp
from sklearn.feature_extraction.text import TfidfVectorizer as _TF
from sklearn.linear_model import LogisticRegression as _LR
r0 = _pd.read_csv('reviews_text.csv'); y0 = (r0['rating'] <= 3).astype(int)
a, b, c, d = _tts(r0['text'], y0, test_size=0.25, random_state=42, stratify=y0)
p = _mp(_TF(ngram_range=(1, 2)), _LR(max_iter=1000)).fit(a, c).predict(b)
t0 = float(((p == 1) & (d == 1)).sum() / (d == 1).sum()); f0 = float(((p == 1) & (d == 0)).sum() / (d == 0).sum())
assert close(need('tpr'), t0, 0.002), f'tpr = {need("tpr")}, а нужно {t0:.3f}.'
assert close(need('fpr'), f0, 0.002), f'fpr = {need("fpr")}, а нужно {f0:.3f}.'
import numpy as _np
_source_n = _pd.read_csv("reviews_new.csv", parse_dates=["date"])
_expected_period = _np.where(_source_n["date"] >= "2026-10-05", "после", "до")
_signal_model = _mp(_TF(ngram_range=(1, 2)), _LR(max_iter=1000)).fit(r0["text"], y0)
_prob = _signal_model.predict_proba(_source_n["text"])[:, 1]
_ref_reviews = _source_n.assign(period=_expected_period, p_neg=_prob, neg=(_prob >= .5).astype(int))
obs = _ref_reviews.loc[_ref_reviews.shop_id == 'KZN-2'].groupby('period')['neg'].mean()
w = {k: round((obs[k] - f0) / (t0 - f0), 3) for k in ['до', 'после']}
got = need('adj', dict)
assert set(got) == set(w), 'В adj нужны ровно два ключа с поправками — до и после.'
assert all(close(got[k], w[k], 0.003) for k in w), f'adj = {got}, а нужно {w}.'
_gold=_pd.read_csv('reviews_new_gold.csv').copy(deep=True)
_labeled=_ref_reviews.merge(_gold[['review_id','complaint']],on='review_id',validate='one_to_one')
_audit=need('audit',_pd.DataFrame)
assert _audit.index.is_unique and set(_audit.index)=={'до','после'}, 'audit: ровно два уникальных периода — до и после.'
assert _audit.columns.is_unique and {'n','complaints','tpr','fpr','observed','manual','adjusted'} <= set(_audit.columns), 'audit: сохраните семь обязательных показателей из условия без дублей; дополнительные диагностические колонки допустимы.'
_expected_audit={}
for _period,_part in _labeled[_labeled.shop_id=='KZN-2'].groupby('period'):
    _target=_part.complaint; _tp=float(_part.loc[_target==1,'neg'].mean()); _fp=float(_part.loc[_target==0,'neg'].mean());_obs=float(_part.neg.mean())
    _want=dict(n=len(_part),complaints=int(_target.sum()),tpr=_tp,fpr=_fp,observed=_obs,manual=float(_target.mean()),adjusted=(_obs-_fp)/(_tp-_fp))
    _expected_audit[_period] = _want.copy()
    for _key,_value in _want.items():
        assert abs(_audit.loc[_period,_key] - _value) <= (0 if _key in ('n','complaints') else .00050001), f'audit {_period}/{_key}: разметка нового потока и исходные знаменатели, не частоты старых звёзд.'
from io import StringIO as _StringIO
_reordered_gold = _gold.sample(frac=1, random_state=29).to_csv(index=False)
_read_csv_original = _pd.read_csv
def _reordered_gold_reader(filepath_or_buffer, *args, **kwargs):
    if str(filepath_or_buffer).replace('\\', '/').rsplit('/', 1)[-1] == "reviews_new_gold.csv":
        filepath_or_buffer = _StringIO(_reordered_gold)
    return _read_csv_original(filepath_or_buffer, *args, **kwargs)
try:
    _pd.read_csv = _reordered_gold_reader
    _rerun = rerun_with(n=_ref_reviews.copy(deep=True), sent=_signal_model)
finally:
    _pd.read_csv = _read_csv_original
_rerun_audit=_rerun.get('audit')
assert isinstance(_rerun_audit,_pd.DataFrame) and _rerun_audit.index.is_unique and set(_rerun_audit.index)=={'до','после'}, 'На переставленных строках разметки audit сохраняет оба периода.'
for _period,_values in _expected_audit.items():
    for _key,_value in _values.items():
        assert abs(_rerun_audit.loc[_period,_key] - _value) <= (0 if _key in ('n','complaints') else .00050001), 'Соединяйте разметку по review_id: порядок строк gold не должен менять audit.'
```

### hint
TPR и FPR считаются на **старых размеченных** отзывах: обучите модель на обучающей части и предскажите отложенную.

### hint
`tn, fp, fn, tp = confusion_matrix(y_test, pred).ravel()`; `tpr = tp / (tp + fn)`, `fpr = fp / (fp + tn)`.

### solution
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix

r = pd.read_csv("reviews_text.csv")
y = (r["rating"] <= 3).astype(int)
X_train, X_test, y_train, y_test = train_test_split(r["text"], y, test_size=0.25, random_state=42, stratify=y)
pred = make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(max_iter=1000)).fit(X_train, y_train).predict(X_test)
tn, fp, fn, tp = confusion_matrix(y_test, pred).ravel()
tpr, fpr = tp / (tp + fn), fp / (fp + tn)

obs = n[n["shop_id"] == "KZN-2"].groupby("period")["neg"].mean()
adj = {k: round((obs[k] - fpr) / (tpr - fpr), 3) for k in ["до", "после"]}
print(round(tpr, 3), round(fpr, 3), obs.round(3).to_dict(), adj)
gold = pd.read_csv('reviews_new_gold.csv')
labeled = n.merge(gold[['review_id','complaint']],on='review_id',validate='one_to_one')
rows=[]
for period,part in labeled[labeled.shop_id=='KZN-2'].groupby('period'):
    target=part.complaint
    tpr_new=float(part.loc[target==1,'neg'].mean())
    fpr_new=float(part.loc[target==0,'neg'].mean())
    observed=float(part.neg.mean())
    rows.append(dict(period=period,n=len(part),complaints=int(target.sum()),tpr=tpr_new,fpr=fpr_new,observed=observed,manual=float(target.mean()),adjusted=(observed-fpr_new)/(tpr_new-fpr_new) if abs(tpr_new-fpr_new)>1e-6 else float("nan")))
audit=pd.DataFrame(rows).set_index('period')

```

### explain
В `audit` сравните численности и частоты ошибок по синтетическим меткам новой партии по обе стороны границы. Поправка по старым звёздам предполагает перенос ошибок. Если состав отзывов или точность модели изменились, одна поправка на два периода может исказить величину роста.

После расчёта добавьте отдельную заметку к сохранённому письму. Подпишите долю сигналов, долю учебных меток жалобы и результат поправки.

::: tip
Чтобы отчёт был еженедельным, модели сохраняют (`joblib.dump(sent, "sent.joblib")`, глава 15) и раз в неделю прогоняют через них свежую выгрузку. Раз в квартал модель проверяют на свежей ручной разметке пары сотен отзывов — гости могут начать писать иначе.
:::
