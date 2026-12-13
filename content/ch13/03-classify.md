---
title: Классификация текстов
files: [reviews_text.csv]
lead: "Модель по тексту предсказывает, оставлен ли рейтинг 3 или ниже. Разбираем веса слов и случаи, когда прогноз расходится со звёздами, затем предсказываем одну из шести основных тем."
recap:
  - "`make_pipeline(TfidfVectorizer(), LogisticRegression())` — конвейер «текст → признаки → модель»; fit и predict принимают сырые тексты."
  - "Веса логистической регрессии по словам объясняют модель: слова с большим положительным весом тянут к классу 1, отрицательным — к классу 0."
  - "MultinomialNB (наивный Байес) — быстрый классический классификатор текстов, хорошая базовая модель."
  - "Сверяйте прогноз с рейтингом, затем перечитывайте текст. Уверенное расхождение — повод независимо проверить метку."
  - "Для нескольких тем — та же модель (softmax), анализ — по матрице ошибок."
  - "Смешанные отзывы («вкусно, но долго») — естественный предел модели «одна тема на отзыв»."
---

## Конвейер для текстов

Векторайзер — шаг предобработки, поэтому его ставят в `Pipeline` вместе с моделью (глава 7). Тогда `fit` сам обучит словарь только на обучающих текстах, а `predict` примет сырые строки.

```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

r = pd.read_csv("reviews_text.csv")
y = (r["rating"] <= 3).astype(int)           # 1 — не больше трёх звёзд
X_train, X_test, y_train, y_test = train_test_split(r["text"], y, test_size=0.25, random_state=42, stratify=y)

model = make_pipeline(TfidfVectorizer(), LogisticRegression(max_iter=1000))
model.fit(X_train, y_train)
pred = model.predict(X_test)
print("доля правильных:", round(accuracy_score(y_test, pred), 3), "| F1:", round(f1_score(y_test, pred), 3))
print(model.predict(["Курьер опоздал, кофе остыл", "Очень уютно, вернусь"]))
```

**Что здесь происходит:**

- `y = (r["rating"] <= 3).astype(int)` — целевая переменная: 1, если оценка 3 и ниже (целевая метка низкого рейтинга), иначе 0.
- `train_test_split(r["text"], y, ...)` — разбиваем **тексты**, а не готовую матрицу: векторайзер внутри конвейера сам обучится только на обучающих текстах (урок «Мешок слов и TF-IDF», задача «Обучение векторайзера без утечки»).
- `make_pipeline(TfidfVectorizer(), LogisticRegression(...))` — два шага: тексты → матрица TF-IDF → модель. `fit` обучает оба шага по очереди.
- `model.predict(["...", "..."])` — на вход подаются **сырые строки**: конвейер сам превратит их в признаки тем же словарём.
- `accuracy_score` — доля верных ответов; `f1_score` — баланс точности и полноты для класса 1 (глава 7).

94 % правильных ответов — против 80 % у правила «не или но» из урока «Текст как данные: очистка и токены» (там правило считали на всех отзывах; на этом же тесте оно даёт 78 %). Для «Курьер опоздал, кофе остыл» модель выдаёт класс низкого рейтинга. На два слова «курьер опоздал» она реагирует иначе: даёт вероятность класса 1 около 0,41, ниже порога 0,5.

{{practice: pipe, baseline, recall95}}

## На что смотрит модель

Модель линейная, и каждое слово получает вес (глава 7). Посмотрим на самые сильные:

```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

r = pd.read_csv("reviews_text.csv")
y = (r["rating"] <= 3).astype(int)
X_train, X_test, y_train, y_test = train_test_split(r["text"], y, test_size=0.25, random_state=42, stratify=y)
model = make_pipeline(TfidfVectorizer(), LogisticRegression(max_iter=1000)).fit(X_train, y_train)

vec, lr = model[0], model[-1]
w = pd.Series(lr.coef_[0], index=vec.get_feature_names_out()).sort_values()
print("за довольного:", w.head(6).round(2).to_dict())
print("за недовольного:", w.tail(6).round(2).to_dict())
```

**Что здесь происходит:**

- `model[0]`, `model[-1]` — первый и последний шаги конвейера: векторайзер и модель.
- `lr.coef_[0]` — веса логистической регрессии, по одному на столбец TF-IDF, то есть на слово. Порядок весов совпадает с порядком `get_feature_names_out()`.
- `sort_values()` — от самых отрицательных (тянут к классу 0, «доволен») к самым положительным (класс 1, «недоволен»).

Как веса превращаются в ответ для одного отзыва: каждое слово отзыва даёт вклад «вес TF-IDF × вес модели», вклады складываются со свободным членом, и сумма проходит через сигмоиду (глава 7).

::: figure text-logreg-contrib
У строки из теста «Курьер вежливый, но выпечка вчерашняя.» рейтинг ≤3. «Курьер» и «вежливый» сдвигают прогноз в сторону оценок 4–5. Вклад «но» и «вчерашняя» перевешивает: вероятность рейтинга ≤3 равна 0,85.
:::

Самые «недовольные» слова — «но» и «не», затем «грубил», «разочарована», «слишком», «шумно» (чуть ниже — «горький» и «пересушены»). Самые «довольные» — «спасибо», «ещё» (из «приду ещё»), «всем» (из «всем советую»). Модель по сути выучила правило «не или но» и десятки уточнений к нему.

::: tip
Список весов — первое, что стоит показать заказчику. Если среди важных слов есть странные (название кофейни, имя сотрудника, артефакт выгрузки), модель выучила что-то, кроме смысла, — это повод разобраться до внедрения.
:::

{{practice: top-words}}

## Разбор ошибок

```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

r = pd.read_csv("reviews_text.csv")
y = (r["rating"] <= 3).astype(int)
X_train, X_test, y_train, y_test = train_test_split(r["text"], y, test_size=0.25, random_state=42, stratify=y)
model = make_pipeline(TfidfVectorizer(), LogisticRegression(max_iter=1000)).fit(X_train, y_train)
pred = model.predict(X_test)

errors = pd.DataFrame({"текст": X_test, "оценка": r.loc[X_test.index, "rating"], "модель": pred})[pred != y_test]
print("ошибок:", len(errors))
print(errors.head(6).to_string())
```

**Что здесь происходит:**

- `pd.DataFrame({...})` — таблица с текстом, исходной оценкой гостя и ответом модели. Индекс у неё — индекс тестовых строк, поэтому оценку берём через `r.loc[X_test.index, "rating"]`.
- `[pred != y_test]` — оставляем только строки, где модель ошиблась.
- `.to_string()` — печать без обрезания длинных текстов.

«Круассаны свежие. Рекомендую.» с оценкой 2 и «Доставили через полтора часа. Не советую.» с оценкой 4 дают разные сигналы в тексте и звёздах. В тесте 28 из 600 оценок расходятся с уверенным прогнозом модели (вероятность выбранного класса выше 0,8). Генератор иногда заменяет рейтинг на 6 минус исходное число звёзд. Для реального отзыва уверенность модели не раскрывает мотив гостя.

::: note
Сначала отметьте, какой класс по звёздам пропустила модель. Затем отдельно прочитайте текст. Если задача — найти жалобы на ожидание в кофейне, ожидание у кассы засчитайте, опоздание курьера отнесите к доставке. Когда место ожидания неясно, отправьте отзыв на уточнение. Сохраните звёзды и прогноз, а метку жалобы запишите отдельно.
:::

::: predict
```python static
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB
m = make_pipeline(CountVectorizer(), MultinomialNB())
m.fit(["вкусно спасибо", "грубо долго", "вкусно уютно", "долго холодно"], [0, 1, 0, 1])
print(m.predict(["долго и холодно"]).tolist())
```

- `[0]`
- [x] `[1]`
- `Ошибка ValueError`

Почему: «долго» и «холодно» встречались только в отзывах класса 1. Незнакомое «и» (однобуквенное слово) векторайзер вообще не видит.
:::

::: quiz
Модель тональности ошиблась на отзыве «Вкусно, но долго ждали и грубили». Что разумно сделать при разборе ошибок?

- [x] Сверить текст, звёзды и слова, повлиявшие на прогноз.
  > Сначала проверьте, где именно расходятся прогноз и класс по звёздам. Слова по обе стороны «но» могут указывать на разные оценки внутри одного отзыва.
- [ ] Убрать отзыв из теста, раз в нём несколько сигналов.
  > Трудные примеры — самые полезные для улучшения модели.
- [ ] Настроить порог так, чтобы классифицировать этот отзыв.
  > Подгонка порога под один отзыв испортит остальные.
- [ ] Добавить этот отзыв в обучение и снова посчитать метрики.
  > Тест — не для обучения.
:::

{{practice: errors, unsure}}

## Наивный Байес

Классическая модель для текстов — **наивный Байес** (`MultinomialNB`). Он считает, как часто каждое слово встречается в отзывах каждого класса, и предполагает («наивно»), что при известном классе слова не зависят друг от друга. Обучается мгновенно, на коротких текстах работает почти как логистическая регрессия (у нас 93.8 % против 94.3 %) — хорошая первая модель. В этом примере используем счётчики (`CountVectorizer`). `MultinomialNB` принимает и неотрицательные веса TF-IDF.

Как он рассуждает, видно на игрушечном примере из вопроса выше. В отзывах класса 1 («грубо долго», «долго холодно») слово «долго» — 2 раза из 4 слов, «холодно» — 1 из 4. В отзывах класса 0 этих слов нет совсем. Для нового отзыва «долго холодно» Байес перемножает «насколько типично каждое слово для класса» и сравнивает классы: для класса 1 оба слова типичны, для класса 0 — нет. Побеждает класс 1. Чтобы слово, ни разу не встреченное в классе, не обнуляло всё произведение, к каждому счётчику прибавляют единицу (сглаживание, параметр `alpha=1`).

::: figure nb-toy
Тот же игрушечный пример числами: счётчики слов по классам, вероятности со сглаживанием +1, произведение по словам нового отзыва. Ответ совпадает с `predict_proba` sklearn.
:::

::: tip Аналогия
Наивный Байес рассуждает как бариста, угадывающий заказ по паре слов гостя: «овсяное» чаще слышно от любителей латте, «двойной» — от любителей эспрессо; бариста перемножает впечатления от каждого слова и выбирает, что вероятнее. «Наивность» в том, что внутри каждого класса слова считаются независимыми. Например, «не» и «советую» оцениваются по отдельности, хотя смысл у них общий.
:::

::: warn Типичные ошибки
- **TF-IDF вместо счётчиков по привычке.** `MultinomialNB` построен на модели «сколько раз слово встретилось»; на TF-IDF он обучится и иногда работает не хуже, но начинать стоит со счётчиков (`CountVectorizer`), а замену проверять на отложенной части.
- **Верить вероятностям Байеса.** Перемножение по словам, которые на деле зависят друг от друга, считает одну улику несколько раз, и вероятности получаются слишком близкими к 0 или 1. Проверьте на отложенных данных, как хорошо модель поднимает отзывы с низкими оценками в начало очереди. Если решение зависит от самой вероятности, проверьте и её калибровку. Например, среди отзывов с прогнозом около 0,7 доля низких оценок должна быть близка к 70 %. Такая проверка полезна и для логистической регрессии.
:::

{{practice: p-nb, compare}}

## Темы отзывов

Тема — задача на шесть классов. Конвейер тот же: `LogisticRegression` сама перейдёт в многоклассовый режим — вместо одного набора весов учит по набору на каждый класс, а вероятности классов получает обобщением сигмоиды на несколько классов (его называют softmax):

```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

r = pd.read_csv("reviews_text.csv")
X_train, X_test, y_train, y_test = train_test_split(r["text"], r["topic"], test_size=0.25, random_state=42, stratify=r["topic"])
model = make_pipeline(TfidfVectorizer(), LogisticRegression(max_iter=1000)).fit(X_train, y_train)
pred = model.predict(X_test)
print("доля правильных:", round((pred == y_test).mean(), 3))
pd.crosstab(y_test, pred, rownames=["тема"], colnames=["модель"])
```

**Что здесь происходит:**

- Целевая переменная теперь — текстовый столбец `topic` с шестью значениями; `stratify=r["topic"]` сохраняет доли тем в обеих частях.
- Для нескольких классов логистическая регрессия учит по набору весов на каждый класс и выбирает класс с наибольшей вероятностью.
- `pd.crosstab(правда, ответ)` — матрица ошибок с подписями: строки — настоящие темы, столбцы — ответы модели.

Около 79 % — заметно хуже тональности. В матрице ошибок видно, где именно: хуже всего находятся редкие темы — модель узнаёт только 32 из 58 отзывов про атмосферу (полнота 0.55) и 38 из 61 про цену (0.62), а кофе — 163 из 176. Самый частый неверный ответ — «кофе»: 36 из 129 ошибок, по нескольку отзывов из каждой темы. Один источник расхождений виден в смешанных отзывах. В предложении «кофе отличный, но курьер опоздал» затронуты и кофе, и доставка, а исходная метка только одна. Если управляющей нужны обе темы, для этого понадобится разметка всех тем в каждом отзыве (multi-label классификация).

::: quiz
В отзыве «кофе отличный, но курьер опоздал» модель выбрала «кофе», а в таблице стоит «доставка». Что следует проверить в постановке задачи?

- [x] Одна метка на отзыв теряет вторую тему.
  > Если для работы важны и кофе, и доставка, оба класса нужно сохранить в разметке этого текста.
- [ ] Логистическая регрессия поддерживает только две темы.
  > Для нескольких классов она сама учит набор весов на каждый класс — это обычный режим работы.
- [ ] На TF-IDF обучают модель только для задачи тональности.
  > TF-IDF используется в обоих конвейерах. Ограничение на число ответов задаёт классификатор с одной меткой на отзыв.
- [ ] В обучении мало примеров с меткой «кофе».
  > Здесь модель выбрала «кофе». Из одного расхождения с эталоном нельзя определить, сколько примеров этого класса не хватает.
:::

{{practice: topics}}

## Практика

## task: pipe | Конвейер тональности | warmup

Соберите конвейер `make_pipeline(TfidfVectorizer(), LogisticRegression(max_iter=1000))`, обучите на обучающей части и сохраните `acc`, `f1` на тесте (3 знака) и `preds` — прогнозы для трёх новых отзывов из заготовки (список 0/1).

### starter
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

r = pd.read_csv("reviews_text.csv")
y = (r["rating"] <= 3).astype(int)
X_train, X_test, y_train, y_test = train_test_split(r["text"], y, test_size=0.25, random_state=42, stratify=y)
new = ["Бариста грубил, кофе холодный", "Всё понравилось, спасибо", "Вкусно, но очень долго ждали"]

```

### check
```python
import pandas as _pd
from sklearn.model_selection import train_test_split as _tts
from sklearn.pipeline import make_pipeline as _mp
from sklearn.feature_extraction.text import TfidfVectorizer as _TF
from sklearn.linear_model import LogisticRegression as _LR
from sklearn.metrics import accuracy_score as _acc, f1_score as _f1
r0 = _pd.read_csv('reviews_text.csv'); y0 = (r0['rating'] <= 3).astype(int)
a, b, c, d = _tts(r0['text'], y0, test_size=0.25, random_state=42, stratify=y0)
m = _mp(_TF(), _LR(max_iter=1000)).fit(a, c); p = m.predict(b)
assert close(need('acc'), round(_acc(d, p), 3), 0.002) and close(need('f1'), round(_f1(d, p), 3), 0.002), f'acc, f1 = {need("acc")}, {need("f1")}.'
w = [int(v) for v in m.predict(['Бариста грубил, кофе холодный', 'Всё понравилось, спасибо', 'Вкусно, но очень долго ждали'])]
assert [int(v) for v in need('preds')] == w, f'preds = {need("preds")}, а нужно {w}.'
```

### hint
Конвейер обучается одной строкой: `model = make_pipeline(...).fit(X_train, y_train)`; доля верных — `accuracy_score(y_test, model.predict(X_test))`.

### hint
`model.predict(new)` принимает список строк; `.tolist()` превратит ответ в обычный список.

### solution
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

r = pd.read_csv("reviews_text.csv")
y = (r["rating"] <= 3).astype(int)
X_train, X_test, y_train, y_test = train_test_split(r["text"], y, test_size=0.25, random_state=42, stratify=y)
new = ["Бариста грубил, кофе холодный", "Всё понравилось, спасибо", "Вкусно, но очень долго ждали"]

model = make_pipeline(TfidfVectorizer(), LogisticRegression(max_iter=1000)).fit(X_train, y_train)
pred = model.predict(X_test)
acc = round(accuracy_score(y_test, pred), 3)
f1 = round(f1_score(y_test, pred), 3)
preds = [int(v) for v in model.predict(new)]
```

## task: p-nb | Наивный Байес | warmup

Соберите конвейер наивного Байеса и напечатайте долю правильных ответов на тесте (3 знака).

### parsons
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB
r = pd.read_csv("reviews_text.csv")
y = (r["rating"] <= 3).astype(int)
X_train, X_test, y_train, y_test = train_test_split(r["text"], y, test_size=0.25, random_state=42, stratify=y)
model = make_pipeline(CountVectorizer(), MultinomialNB()).fit(X_train, y_train)
print(round(float((model.predict(X_test) == y_test).mean()), 3))
```

### check
```python
import pandas as _pd
from sklearn.model_selection import train_test_split as _tts
from sklearn.pipeline import make_pipeline as _mp
from sklearn.feature_extraction.text import CountVectorizer as _CV
from sklearn.naive_bayes import MultinomialNB as _NB
r0 = _pd.read_csv('reviews_text.csv'); y0 = (r0['rating'] <= 3).astype(int)
a, b, c, d = _tts(r0['text'], y0, test_size=0.25, random_state=42, stratify=y0)
w = round(float((_mp(_CV(), _NB()).fit(a, c).predict(b) == d).mean()), 3)
assert _lines == [str(w)], f'Сейчас: {_lines}.'
```

### hint
Данные → разбиение → конвейер → печать.

### hint
В этой карточке конвейер начинается с `CountVectorizer`, который даёт счётчики слов.

## task: baseline | С чем сравнивать | base

Прежде чем радоваться точности модели, сравните её с базовой. Обучите `DummyClassifier(strategy="most_frequent")` на тех же обучающих текстах и посчитайте на тесте `acc_dummy`, `f1_dummy` (`zero_division=0`) и те же метрики конвейера TF-IDF + логистическая регрессия — `acc_model`, `f1_model` (все — 3 знака). В `share_bad` сохраните долю отзывов с оценкой от одной до трёх звёзд во всём архиве (3 знака).

### starter
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, f1_score

r = pd.read_csv("reviews_text.csv")
y = (r["rating"] <= 3).astype(int)
X_train, X_test, y_train, y_test = train_test_split(r["text"], y, test_size=0.25, random_state=42, stratify=y)

```

### check
```python
import pandas as _pd
from sklearn.model_selection import train_test_split as _tts
from sklearn.pipeline import make_pipeline as _mp
from sklearn.feature_extraction.text import TfidfVectorizer as _TV
from sklearn.linear_model import LogisticRegression as _LR
from sklearn.dummy import DummyClassifier as _D
from sklearn.metrics import accuracy_score as _acc, f1_score as _f1
r0 = _pd.read_csv('reviews_text.csv'); y0 = (r0['rating'] <= 3).astype(int)
a, b, c, d = _tts(r0['text'], y0, test_size=0.25, random_state=42, stratify=y0)
pd_ = _D(strategy='most_frequent').fit(a, c).predict(b); pm = _mp(_TV(), _LR(max_iter=1000)).fit(a, c).predict(b)
for k, v in {'acc_dummy': _acc(d, pd_), 'f1_dummy': _f1(d, pd_, zero_division=0), 'acc_model': _acc(d, pm), 'f1_model': _f1(d, pm), 'share_bad': y0.mean()}.items():
    assert close(need(k), round(v, 3), 0.0011), f'{k} = {need(k)}, а нужно {round(v, 3)}.'
```

### hint
У `DummyClassifier` тот же интерфейс: `fit(X_train, y_train)` и `predict(X_test)` — тексты он даже не читает.

### hint
`f1_score(y_test, pred, zero_division=0)` — формула для F1 класса 1 даёт 0, если базовая модель не нашла ни одного отзыва этого класса.

### solution
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, f1_score

r = pd.read_csv("reviews_text.csv")
y = (r["rating"] <= 3).astype(int)
X_train, X_test, y_train, y_test = train_test_split(r["text"], y, test_size=0.25, random_state=42, stratify=y)

dummy = DummyClassifier(strategy="most_frequent").fit(X_train, y_train)
pd_ = dummy.predict(X_test)
model = make_pipeline(TfidfVectorizer(), LogisticRegression(max_iter=1000)).fit(X_train, y_train)
pm = model.predict(X_test)
acc_dummy = round(accuracy_score(y_test, pd_), 3)
f1_dummy = round(f1_score(y_test, pd_, zero_division=0), 3)
acc_model = round(accuracy_score(y_test, pm), 3)
f1_model = round(f1_score(y_test, pm), 3)
share_bad = round(y.mean(), 3)
```

### explain
В архиве 46 % отзывов с низким рейтингом. Постоянный прогноз класса 0 даёт 54 % верных ответов и F1 = 0 для класса 1. На тех же строках у модели 94 % верных ответов и F1 около 0,94. Одинаковые обучающая и тестовая части делают это сравнение сопоставимым. Повторы текстов между частями могут повлиять на оценку переноса на новые формулировки.

## task: top-words | Слова-сигналы | base

Для конвейера из задачи «Конвейер тональности» (обучен в заготовке) сохраните `weights` — Series весов с индексом-словами, `top_bad` — 5 слов с наибольшим весом (по убыванию) и `top_good` — 5 с наименьшим (от самого отрицательного). В `w_ne` — вес слова «не» (2 знака).

### setup
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
r = pd.read_csv("reviews_text.csv")
y = (r["rating"] <= 3).astype(int)
X_train, X_test, y_train, y_test = train_test_split(r["text"], y, test_size=0.25, random_state=42, stratify=y)
model = make_pipeline(TfidfVectorizer(), LogisticRegression(max_iter=1000)).fit(X_train, y_train)
```

### starter
```python
# уже есть: model — конвейер TF-IDF + логистическая регрессия, обученный на тональности
import pandas as pd

```

### check
```python
import pandas as _pd
w0 = _pd.Series(model[-1].coef_[0], index=model[0].get_feature_names_out())
wt = need('weights', _pd.Series)
assert set(wt.index) == set(w0.index), 'Индекс weights — слова get_feature_names_out().'
assert list(need('top_bad')) == list(w0.sort_values(ascending=False).index[:5]), f'top_bad = {need("top_bad")}.'
assert list(need('top_good')) == list(w0.sort_values().index[:5]), f'top_good = {need("top_good")}.'
assert close(need('w_ne'), round(w0['не'], 2), 0.006), f'w_ne = {need("w_ne")}.'
import numpy as _np
assert wt.index.is_unique and _np.allclose(wt.reindex(w0.index).to_numpy(),w0.to_numpy(),atol=1e-7,rtol=0), 'Каждому слову в weights должен соответствовать его коэффициент модели.'
```

### hint
Векторайзер — `model[0]`, регрессия — `model[-1]`.

### hint
`weights = pd.Series(model[-1].coef_[0], index=model[0].get_feature_names_out())`; дальше `sort_values(ascending=False).head(5)` для «плохих» слов и `sort_values().head(5)` для «хороших».

### hint
Вес одного слова — `weights["не"]`.

### solution
```python
import pandas as pd
weights = pd.Series(model[-1].coef_[0], index=model[0].get_feature_names_out())
top_bad = list(weights.sort_values(ascending=False).index[:5])
top_good = list(weights.sort_values().index[:5])
w_ne = round(weights["не"], 2)
```

### explain
У логистической регрессии каждое слово — отдельный вес: положительный тянет к классу «негатив», отрицательный — к «позитиву». Самые «плохие» слова — «но» (6.85) и «не» (4.59): в отзывах «вкусно, но…» и «не понравилось» главное идёт после них. Самые «хорошие» — «спасибо», «ещё», «всем», «10», «вкусный»: «приду ещё», «советую всем», «10 из 10». Такой список — быстрая проверка модели на здравый смысл. Если бы наверху оказались название кофейни или номер заказа, это был бы признак утечки или перекоса в данных.

## task: errors | Расхождения со звёздами | warmup

На всех строках теста найдите расхождения прогноза с классом по звёздам. Посчитайте `n_errors`, число всех расхождений, и `n_confident`, сколько из них модель предсказала с вероятностью выбранного класса больше 0.8. В `confident_share` сохраните долю уверенных среди всех расхождений (3 знака).

### setup
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
r = pd.read_csv("reviews_text.csv")
y = (r["rating"] <= 3).astype(int)
X_train, X_test, y_train, y_test = train_test_split(r["text"], y, test_size=0.25, random_state=42, stratify=y)
model = make_pipeline(TfidfVectorizer(), LogisticRegression(max_iter=1000)).fit(X_train, y_train)
_test_proba = model.predict_proba(X_test)
_test_labels = y_test.to_numpy(copy=True)
```

### starter
```python
# уже есть: model, X_test, y_test
import numpy as np

```

### check
```python
import numpy as _np
pr = _test_proba
p = pr.argmax(1)
err = p != _test_labels
conf = err & (pr.max(1) > 0.8)
assert need('n_errors') == int(err.sum()) and need('n_confident') == int(conf.sum()), f'n_errors, n_confident = {need("n_errors")}, {need("n_confident")}.'
assert close(need('confident_share'), round(conf.sum() / err.sum(), 3), 0.002), f'confident_share = {need("confident_share")}.'
```

### hint
Ошибки — строки теста, где `model.predict(X_test) != y_test`.

### hint
`proba = model.predict_proba(X_test)`; уверенность в выбранном классе — `proba.max(axis=1)`.

### hint
«Уверенная ошибка» — ошибка, где уверенность больше порога из условия: `(conf[wrong] > порог).sum()`.

### solution
```python
import numpy as np
proba = model.predict_proba(X_test)
pred = proba.argmax(axis=1)
errors = pred != y_test.values
confident = errors & (proba.max(axis=1) > 0.8)
n_errors = int(errors.sum())
n_confident = int(confident.sum())
confident_share = round(n_confident / n_errors, 3)
```

### explain
Уверенное расхождение с рейтингом — повод перечитать отзыв. Исходные звёзды сохраните. Если нужна классификация жалоб, независимо присвойте тексту эту отдельную метку и сопоставьте её с прогнозом.

## task: unsure | Где модель сомневается | base

Для конвейера тональности (обучен в заготовке) сохраните в `p` оценки вероятности низкого рейтинга на тесте. Разделите тестовые отзывы на «уверенные» (`p < 0.2` или `p > 0.8`) и «сомнительные» (остальные). Сохраните `share_unsure` — долю сомнительных (3 знака), `acc_sure` и `acc_unsure` — долю верных ответов (по порогу 0.5) в каждой группе (3 знака), и `unsure_examples` — тексты трёх сомнительных отзывов с вероятностью, ближайшей к 0.5.

### setup
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
r = pd.read_csv("reviews_text.csv")
y = (r["rating"] <= 3).astype(int)
X_train, X_test, y_train, y_test = train_test_split(r["text"], y, test_size=0.25, random_state=42, stratify=y)
model = make_pipeline(TfidfVectorizer(), LogisticRegression(max_iter=1000)).fit(X_train, y_train)
_test_proba = model.predict_proba(X_test)
_test_labels = y_test.to_numpy(copy=True)
_test_texts = X_test.to_numpy(copy=True)
```

### starter
```python
import numpy as np
import pandas as pd

p = model.predict_proba(X_test)[:, 1]

```

### check
```python
import numpy as _np
p = _test_proba[:, 1]
uns = (p >= 0.2) & (p <= 0.8)
ok = (p >= 0.5).astype(int) == _test_labels
assert close(need('share_unsure'), round(float(uns.mean()), 3), 0.0011), f'share_unsure = {need("share_unsure")}.'
assert close(need('acc_sure'), round(float(ok[~uns].mean()), 3), 0.0011), f'acc_sure = {need("acc_sure")}.'
assert close(need('acc_unsure'), round(float(ok[uns].mean()), 3), 0.0011), f'acc_unsure = {need("acc_unsure")}.'
idx = _np.argsort(_np.abs(p - 0.5), kind='stable')[:3]
assert list(need('unsure_examples')) == list(_test_texts[idx]), 'unsure_examples — три текста с вероятностью ближе всего к 0.5.'
```

### hint
Маска сомнительных: `unsure = (p >= 0.2) & (p <= 0.8)`; верность ответа — `(p >= 0.5).astype(int) == y_test.values`.

### hint
Доля верных в группе — среднее маски верности по нужным строкам: `ok[unsure].mean()` и `ok[~unsure].mean()`.

### hint
Ближайшие к 0.5: `idx = np.argsort(np.abs(p - 0.5), kind="stable")[:3]`, тексты — `X_test.values[idx]`.

### solution
```python
import numpy as np
import pandas as pd

p = model.predict_proba(X_test)[:, 1]
unsure = (p >= 0.2) & (p <= 0.8)
ok = (p >= 0.5).astype(int) == y_test.values
share_unsure = round(float(unsure.mean()), 3)
acc_sure = round(float(ok[~unsure].mean()), 3)
acc_unsure = round(float(ok[unsure].mean()), 3)
idx = np.argsort(np.abs(p - 0.5), kind="stable")[:3]
unsure_examples = list(X_test.values[idx])
print(share_unsure, acc_sure, acc_unsure, *unsure_examples, sep="\n")
```

### explain
На тесте доли верных прогнозов по рейтингу близки — около 94 % в уверенной группе и 95 % в сомнительной. Прочитайте текст из каждой группы. Если жалоба и похвала соседствуют, одна звезда и одна метка могут отражать разные части отзыва. Отправляя строки на ручную проверку, сохраните обе первоначальные оценки.

## task: recall95 | Не пропустить жалобу | plus

Менеджер формирует очередь для ручного разбора. Цель на валидации — отметить не меньше 95 % отзывов с оценкой от одной до трёх звёзд. Чтобы узнать, сколько обоснованных жалоб попадает в очередь, потребуется отдельная разметка содержания. Для конвейера тональности (обучен в заготовке) на отдельной внутренней валидации найдите наибольший порог `thr` из сетки `np.arange(0.05, 0.96, 0.01)`, при котором полнота ≥ 0.95 (округлите до 2 знаков). Сохраните `precision_at` — точность при этом пороге (3 знака), `n_flagged` — сколько отзывов валидации отправится на разбор и `precision_05`, `recall_05` — точность и полноту при пороге 0.5 (3 знака).


После выбора порога на валидации зафиксируйте его. Для финального теста, отложенного в начале, получите новые вероятности `p_test = model.predict_proba(X_test)[:, 1]`. Сохраните `test_recall` — фактическую полноту при `thr` (3 знака) и `test_flagged` — число отзывов теста в очереди. Сравнивайте `p` с `y_validation`, а `p_test` с `y_test`: обе части содержат по 600 отзывов, но их ID различаются. Даже если размеры очередей совпадут, считайте каждую по её собственным вероятностям.

### setup
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
r = pd.read_csv("reviews_text.csv")
y = (r["rating"] <= 3).astype(int)
X_dev,X_test,y_dev,y_test = train_test_split(r["text"],y,test_size=.25,random_state=42,stratify=y)
X_train,X_validation,y_train,y_validation = train_test_split(X_dev,y_dev,test_size=1/3,random_state=43,stratify=y_dev)
model = make_pipeline(TfidfVectorizer(), LogisticRegression(max_iter=1000)).fit(X_train, y_train)
```

### starter
```python
import numpy as np
from sklearn.metrics import precision_score, recall_score

p = model.predict_proba(X_validation)[:, 1]

```

### check
```python
import numpy as _np
import pandas as _pd
from sklearn.model_selection import train_test_split as _tts
from sklearn.pipeline import make_pipeline as _mp
from sklearn.feature_extraction.text import TfidfVectorizer as _TF
from sklearn.linear_model import LogisticRegression as _LR
from sklearn.metrics import precision_score as _ps, recall_score as _rs
_source = _pd.read_csv('reviews_text.csv')
_source_y = (_source.rating<=3).astype(int)
_dev,_test,_dev_y,_test_y = _tts(_source.text,_source_y,test_size=.25,random_state=42,stratify=_source_y)
_train,_validation,_train_y,_validation_y = _tts(_dev,_dev_y,test_size=1/3,random_state=43,stratify=_dev_y)
_ref_model = _mp(_TF(),_LR(max_iter=1000)).fit(_train,_train_y)
_p = _ref_model.predict_proba(_validation)[:,1]
_candidates=[t for t in _np.arange(.05,.96,.01) if _rs(_validation_y,_p>=t)>=.95]
_t = max(_candidates)
assert close(need('thr'),round(_t,2),.0051), 'Порог выбирается на исходной валидации, а не на финальном тесте.'
assert close(need('precision_at'),round(_ps(_validation_y,_p>=_t),3),.0011), 'precision_at: точность очереди исходной валидации.'
assert need('n_flagged')==int((_p>=_t).sum()), 'n_flagged: размер очереди исходной валидации.'
assert close(need('precision_05'),round(_ps(_validation_y,_p>=.5),3),.0011) and close(need('recall_05'),round(_rs(_validation_y,_p>=.5),3),.0011), 'precision_05/recall_05: исходная валидация при пороге0.5.'
_test_p = _ref_model.predict_proba(_test)[:,1]
assert close(need('test_recall'),round(_rs(_test_y,_test_p>=need('thr')),3),.00051), 'test_recall: используйте исходные отзывы и метки финального теста; не подменяйте их валидацией.'
assert need('test_flagged')==int((_test_p>=need('thr')).sum()), 'test_flagged: очередь исходного финального теста по фиксированному порогу.'
```

### hint
Перебор: для каждого порога `t` из сетки — `recall_score(y_validation, (p >= t).astype(int))`. Оставьте пороги с полнотой ≥ 0.95 и возьмите наибольший.

### hint
Чем ниже порог, тем больше отзывов помечено и тем выше полнота. Поэтому «наибольший порог с полнотой ≥ 0.95» даёт максимально короткий список при нужной полноте.

### hint
```python
good = [t for t in np.arange(0.05, 0.96, 0.01) if recall_score(y_validation, (p >= t).astype(int)) >= 0.95]
thr = round(max(good), 2)
```

### solution
```python
import numpy as np
from sklearn.metrics import precision_score, recall_score

p = model.predict_proba(X_validation)[:, 1]
good = [t for t in np.arange(0.05, 0.96, 0.01) if recall_score(y_validation, (p >= t).astype(int)) >= 0.95]
t = max(good)
thr = round(t, 2)
pred_t = (p >= t).astype(int)
precision_at = round(precision_score(y_validation, pred_t), 3)
n_flagged = int(pred_t.sum())
pred_05 = (p >= 0.5).astype(int)
precision_05 = round(precision_score(y_validation, pred_05), 3)
recall_05 = round(recall_score(y_validation, pred_05), 3)
print(thr, precision_at, n_flagged, precision_05, recall_05)
p_test=model.predict_proba(X_test)[:,1]
test_recall=round(recall_score(y_test,p_test>=thr),3)
test_flagged=int((p_test>=thr).sum())

```

### explain
Порог 0,23 выбран на валидации. Из 600 отзывов в очередь попали 343, полнота по низким рейтингам составила 0,953, точность — 0,773. На 600 финальных отзывах тот же порог дал 329 сигналов и полноту 0,928. Для планирования ручной работы укажите размер очереди и фактически измеренную полноту.

## task: topics | Темы | plus

Обучите конвейер на темах (`r["topic"]`, разбиение со `stratify` по теме). Сохраните `acc_topic` (3 знака), `cm` — `pd.crosstab(y_test, pred)` и `worst_topic` — тему с наименьшей полнотой (доля правильно найденных отзывов этой темы).

### starter
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
r = pd.read_csv("reviews_text.csv")
X_train, X_test, y_train, y_test = train_test_split(r["text"], r["topic"], test_size=0.25, random_state=42, stratify=r["topic"])

```

### check
```python
import pandas as _pd
from sklearn.model_selection import train_test_split as _tts
from sklearn.pipeline import make_pipeline as _mp
from sklearn.feature_extraction.text import TfidfVectorizer as _TF
from sklearn.linear_model import LogisticRegression as _LR
r0 = _pd.read_csv('reviews_text.csv'); a, b, c, d = _tts(r0['text'], r0['topic'], test_size=0.25, random_state=42, stratify=r0['topic'])
p = _mp(_TF(), _LR(max_iter=1000)).fit(a, c).predict(b)
assert close(need('acc_topic'), round((p == d).mean(), 3), 0.002), f'acc_topic = {need("acc_topic")}.'
rec = _pd.Series({t: (p[d.values == t] == t).mean() for t in d.unique()})
assert need('worst_topic') == rec.idxmin(), f'worst_topic = {need("worst_topic")!r}, а нужно {rec.idxmin()!r}.'
assert need('cm', _pd.DataFrame).values.sum() == len(d), 'cm — crosstab настоящих тем и прогнозов.'
import numpy as _np
_cm = need('cm')
_expected_cm = _pd.crosstab(d,p)
assert _cm.index.is_unique and _cm.columns.is_unique, 'Темы в строках и столбцах cm не должны повторяться.'
assert set(_cm.index)==set(_expected_cm.index) and set(_cm.columns)==set(_expected_cm.columns), 'Строки cm — настоящие темы, столбцы — предсказанные.'
assert _np.array_equal(_cm.reindex(index=_expected_cm.index,columns=_expected_cm.columns).to_numpy(),_expected_cm.to_numpy()), 'Проверьте число отзывов в каждой ячейке cm по паре настоящая/предсказанная тема.'
```

### hint
Матрица ошибок с подписями — `pd.crosstab(y_test, pred)`.

### hint
Полнота темы t: среди отзывов с настоящей темой t — доля, где модель сказала t. Удобно из `cm`: диагональ / сумма строки.

### hint
`recall = pd.Series(np.diag(cm.values) / cm.values.sum(axis=1), index=cm.index)`; худшая тема — `recall.idxmin()`.

### solution
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
r = pd.read_csv("reviews_text.csv")
X_train, X_test, y_train, y_test = train_test_split(r["text"], r["topic"], test_size=0.25, random_state=42, stratify=r["topic"])

model = make_pipeline(TfidfVectorizer(), LogisticRegression(max_iter=1000)).fit(X_train, y_train)
pred = model.predict(X_test)
acc_topic = round((pred == y_test).mean(), 3)
cm = pd.crosstab(y_test, pred)
recall = pd.Series({t: cm.loc[t, t] / cm.loc[t].sum() for t in cm.index})
worst_topic = recall.idxmin()
```

### explain
Хуже всего модель находит «атмосферу»: отзывов этой темы мало, а в смешанных отзывах про атмосферу почти всегда упоминается и что-то ещё. Редкие классы и размытые границы между ними — частая беда классификации тем.

## task: compare | Сравнение векторайзеров | star

Сравните на тональности кросс-валидацией (`cross_val_score`, `cv=5`, `scoring="f1"`, на обучающей части) четыре конвейера: TF-IDF слов + логрегрессия; TF-IDF слов и биграмм + логрегрессия; символьные n-граммы `TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4))` + логрегрессия; `CountVectorizer` + `MultinomialNB`. Сохраните словарь `cv_f1` с ключами `"words"`, `"bigrams"`, `"chars"`, `"nb"` (средние, 3 знака) и `best`.

### starter
```python
import pandas as pd
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB

r = pd.read_csv("reviews_text.csv")
y = (r["rating"] <= 3).astype(int)
X_train, X_test, y_train, y_test = train_test_split(r["text"], y, test_size=0.25, random_state=42, stratify=y)

```

### check
```python
import pandas as _pd
from sklearn.model_selection import train_test_split as _tts, cross_val_score as _cvs
from sklearn.pipeline import make_pipeline as _mp
from sklearn.feature_extraction.text import TfidfVectorizer as _TF, CountVectorizer as _CV
from sklearn.linear_model import LogisticRegression as _LR
from sklearn.naive_bayes import MultinomialNB as _NB
r0 = _pd.read_csv('reviews_text.csv'); y0 = (r0['rating'] <= 3).astype(int)
a, b, c, d = _tts(r0['text'], y0, test_size=0.25, random_state=42, stratify=y0)
ms = {'words': _mp(_TF(), _LR(max_iter=1000)), 'bigrams': _mp(_TF(ngram_range=(1, 2)), _LR(max_iter=1000)),
      'chars': _mp(_TF(analyzer='char_wb', ngram_range=(2, 4)), _LR(max_iter=1000)), 'nb': _mp(_CV(), _NB())}
w = {k: round(_cvs(m, a, c, cv=5, scoring='f1').mean(), 3) for k, m in ms.items()}
got = need('cv_f1', dict)
assert all(k in got and close(got[k], v, 0.00051) for k, v in w.items()), f'cv_f1 = {got}, а нужно {w}.'
top = max(w.values()); ok_best = sorted(k for k, v in w.items() if v == top)
assert need('best') in ok_best, f'best = {need("best")!r}, а подходит {" или ".join(ok_best)} — у них наибольшее среднее F1 после округления.'
```

### hint
Четыре конвейера удобно положить в словарь `{"words": ..., "bigrams": ..., "chars": ..., "nb": ...}`.

### hint
Словарь конвейеров и цикл с `cross_val_score(model, X_train, y_train, cv=5, scoring="f1").mean()`.

### hint
`best = max(cv_f1, key=cv_f1.get)` — ключ с наибольшим значением.

### solution
```python
import pandas as pd
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB

r = pd.read_csv("reviews_text.csv")
y = (r["rating"] <= 3).astype(int)
X_train, X_test, y_train, y_test = train_test_split(r["text"], y, test_size=0.25, random_state=42, stratify=y)

models = {
    "words": make_pipeline(TfidfVectorizer(), LogisticRegression(max_iter=1000)),
    "bigrams": make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(max_iter=1000)),
    "chars": make_pipeline(TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4)), LogisticRegression(max_iter=1000)),
    "nb": make_pipeline(CountVectorizer(), MultinomialNB()),
}
cv_f1 = {k: round(cross_val_score(m, X_train, y_train, cv=5, scoring="f1").mean(), 3) for k, m in models.items()}
best = max(cv_f1, key=cv_f1.get)
```

### explain
В этом корпусе результаты четырёх подходов близки. У слов и биграмм после округления F1 равен 0,941. На новых длинных текстах сравните те же методы и эмбеддинги на общей отложенной выборке.
