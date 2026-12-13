---
title: "Dropout, BatchNorm и smoke-test"
lead: "Проверяем сеть перед долгим запуском. Разбираем dropout и BatchNorm, чтобы выбрать режим для обучения и прогноза, и проводим smoke-test на небольшом наборе."
files: [guests_churn.csv]
recap:
  - "Dropout на обучении случайно выключает долю нейронов — регуляризация против переобучения."
  - "BatchNorm нормирует выход каждого нейрона по батчу и возвращает масштаб обучаемыми γ и β; на прогнозе (`model.eval()`) использует скользящие средние, накопленные при обучении."
  - "Модель и каждый батч — на одно устройство: `.to(device)`. Перед долгим обучением — smoke-test: формы и nan, стартовая потеря ≈ ln 2 (ln K), переобучение на 16–32 объектах до потери около нуля."
---

В предыдущем уроке одна строка вероятностей помогала проверить выход, а две матрицы — обновление весов. Перед долгим запуском проверьте, что форма выхода и начальная потеря разумны, а сеть способна запомнить несколько строк. Для прогноза на этой же партии понадобится отдельный режим: теперь некоторые слои ведут себя по-разному при обучении и оценке. Задачи выполняются в браузере на NumPy. Примеры с `torch` выполняются в своём блокноте, в том числе на CPU.

## Dropout

Кроме `alpha` и ранней остановки, для борьбы с переобучением используют **dropout**. При обучении маска случайно обнуляет отдельные элементы скрытого слоя. Каждый оставленный элемент делят на вероятность сохранения $1 - \text{rate}$, чтобы его среднее по многим маскам сохранилось. При прогнозе слой передаёт все значения без масштабирования. В задаче «Dropout против переобучения» вы проверите по валидации, даёт ли он выигрыш на данном разбиении полумесяцев.

::: tip Аналогия
Это как смена в кофейне, где каждый день случайный бариста берёт выходной: команда не может держаться на одном незаменимом человеке, и каждый учится подхватывать чужие участки. В день ревизии — на прогнозе — выходят все. Отличие: нейроны ничего не «подхватывают» сознательно — выходы оставшихся просто умножают на поправочный множитель, чтобы средний сигнал не изменился, а устойчивость возникает сама, потому что веса учатся без опоры на какой-то один нейрон.
:::

```python static
model = nn.Sequential(
    nn.Linear(64, 128), nn.ReLU(), nn.Dropout(0.3),
    nn.Linear(128, 10),
)
model.train()   # режим обучения: dropout включён
model.eval()    # режим прогноза: dropout выключен
```

**Что здесь происходит:**

- `nn.Dropout(0.3)` — обнуляет каждый элемент с вероятностью 30 % при прямом проходе в режиме обучения. Оставшиеся значения умножает на 1 / 0.7.
- `model.train()` и `model.eval()` переключают режим всех слоёв сети сразу.

Проверьте режим на одной строке скрытого слоя с выходами `[0, 3, 6]`. При `rate = 0.25` и маске `[1, 0, 1]` выход на обучении будет `[0, 0, 8]`. С теми же весами в режиме оценки слой дважды подряд вернёт `[0, 3, 6]`. В PyTorch `model.eval()` переключает поведение слоёв, а `torch.no_grad()` отключает запись операций для обратного прохода.

::: figure nn-dropout
На обучении на каждом шаге выключается свой случайный набор нейронов (здесь 3 из 10), выходы остальных умножаются на 1 / 0.7. На прогнозе работают все нейроны без множителя. Какие именно нейроны выключены — условно.
:::

::: warn Типичные ошибки
- **Dropout на выходном слое.** `nn.Dropout` после последнего `nn.Linear` случайно обнуляет сам прогноз. Его ставят между скрытыми слоями, после активации.
- **Слишком большая доля.** При `p = 0.8` на каждом шаге остаётся пятая часть нейронов, и маленькая сеть на табличных данных просто недообучается. Обычный диапазон — 0.1…0.5; подбирают по валидации, как `alpha`.
:::

{{practice: dropout, dropout-net}}

## BatchNorm: нормировка внутри сети

**Зачем.** Признаки перед сетью мы масштабируем (`StandardScaler`, глава 7), иначе спуск идёт плохо. Но после первого слоя масштаб снова «плывёт»: выходы нейронов могут быть в сотнях у одного и в сотых у другого, и он меняется по мере обучения весов предыдущих слоёв. **Batch normalization** (BatchNorm, BN) — слой, который нормирует выходы каждого нейрона прямо внутри сети, на каждом батче. С ним глубокие сети учатся быстрее и меньше зависят от удачного шага `lr` и инициализации.

::: tip Аналогия
Это как приводить отчёты всех кофеен к общей шкале перед общим совещанием: выручку Перми и Казани показывают не в рублях, а в «насколько выше или ниже среднего по сети», и уже потом каждый руководитель может домножить на свой коэффициент. Но есть разница: сеть сама учится, какой коэффициент и сдвиг вернуть каждому нейрону (γ и β ниже), а среднее берётся не по всей сети, а только по текущему батчу.
:::

**Игрушечный пример руками.** Один нейрон, батч из четырёх гостей, выходы 2, 4, 6 и 8:

1. среднее батча $\mu = (2 + 4 + 6 + 8) / 4 = 5$;
2. дисперсия $\sigma^2 = (9 + 1 + 1 + 9) / 4 = 5$, отклонение $\sqrt{5} \approx 2.236$;
3. нормировка: $(2 - 5) / 2.236 = -1.342$, затем $-0.447$, $0.447$, $1.342$ — среднее 0, отклонение 1;
4. обучаемые масштаб $\gamma = 2$ и сдвиг $\beta = 1$: $2 \cdot (-1.342) + 1 = -1.683$, затем 0.106, 1.894, 3.683.

$$
\hat{x} = \frac{x - \mu_B}{\sqrt{\sigma_B^2 + \varepsilon}}, \qquad y = \gamma \cdot \hat{x} + \beta
$$

Здесь $x$ — выход нейрона у объекта батча, $\mu_B$ и $\sigma_B^2$ — среднее и дисперсия этого нейрона по батчу, $\varepsilon$ — крошечное число (обычно $10^{-5}$), чтобы не делить на ноль, $\gamma$ и $\beta$ — обучаемые параметры слоя (по паре на нейрон): сеть может вернуть любой нужный ей масштаб, в том числе отменить нормировку.

**Обучение и прогноз ведут себя по-разному.** На прогнозе батча может не быть — например, оценить надо одного гостя. Поэтому во время обучения BN копит **скользящие** среднее и дисперсию: после каждого батча `running = 0.9 · running + 0.1 · батч` (0.1 называется momentum), а в режиме прогноза нормирует ими.

::: figure nn-batchnorm
Пример с четырьмя гостями из списка выше: нормировка по батчу, затем обучаемые γ и β. Внизу — чем режимы обучения и прогноза отличаются для этого слоя.
:::

Посмотрим на признаках гостей:

```python
import numpy as np
import pandas as pd

g = pd.read_csv("guests_churn.csv")
X = g[["tenure_months", "visits_90d", "days_since_last", "complaints"]].to_numpy(float)

def batchnorm_train(Xb, gamma, beta, run_mean, run_var, momentum=0.1, eps=1e-5):
    mu, var = Xb.mean(axis=0), Xb.var(axis=0)             # статистики ЭТОГО батча
    out = gamma * (Xb - mu) / np.sqrt(var + eps) + beta
    run_mean = (1 - momentum) * run_mean + momentum * mu   # скользящие средние — на будущее
    run_var = (1 - momentum) * run_var + momentum * var
    return out, run_mean, run_var

def batchnorm_eval(X, gamma, beta, run_mean, run_var, eps=1e-5):
    return gamma * (X - run_mean) / np.sqrt(run_var + eps) + beta

k = X.shape[1]
gamma, beta = np.ones(k), np.zeros(k)                      # обучаемые: масштаб и сдвиг
run_mean, run_var = np.zeros(k), np.ones(k)
order = np.random.default_rng(0).permutation(len(X))
for start in range(0, len(X), 64):                         # одна эпоха батчами по 64
    out, run_mean, run_var = batchnorm_train(X[order[start:start + 64]], gamma, beta, run_mean, run_var)

print("до BN, отклонения столбцов:", X.std(axis=0).round(1))
print("после BN, последний батч: среднее", out.mean(axis=0).round(2) + 0.0, "отклонение", out.std(axis=0).round(2))
print("скользящее среднее:", run_mean.round(1))
print("среднее по всем:   ", X.mean(axis=0).round(1))
one = batchnorm_eval(X[:1], gamma, beta, run_mean, run_var)
print("гость G-10001 в режиме прогноза:", one.round(2))
```

**Что здесь происходит:**

- `batchnorm_train` нормирует по статистикам текущего батча (`axis=0` — по объектам, отдельно для каждого столбца) и обновляет скользящие средние.
- `batchnorm_eval` не смотрит на батч вообще: только на `run_mean` и `run_var`. Поэтому один гость нормируется так же, как в составе любого батча.
- Цикл по батчам по 64 — одна эпоха (38 батчей).

**Как читать результат:** до BN разброс столбцов — от 0.3 (жалобы) до 35.6 (дней с последнего визита). После BN у батча среднее 0 и отклонение 1 по каждому столбцу. Скользящее среднее за эпоху почти догнало среднее по всем гостям (17.8 против 18.0 месяцев стажа): от стартового нуля осталось $0.9^{38} \approx 2\%$, плюс шум последних батчей. Гостю G-10001 в режиме прогноза достались числа от −0.27 до −0.46 — по всем четырём признакам он чуть ниже среднего, но в пределах полуотклонения.

В PyTorch BN ставят между линейным слоем и активацией:

```python static
model = nn.Sequential(
    nn.Linear(8, 32), nn.BatchNorm1d(32), nn.ReLU(),
    nn.Linear(32, 1),
)
bn = nn.BatchNorm1d(1)
x = torch.tensor([[2.0], [4.0], [6.0], [8.0]])
bn.train(); print(bn(x).detach().squeeze())       # [-1.342, -0.447, 0.447, 1.342]
print(bn.running_mean, bn.running_var)           # tensor([0.5000]) tensor([1.5667])
bn.eval();  print(bn(x).detach().squeeze())       # [1.198, 2.796, 4.394, 5.992]
```

После одного батча скользящее среднее — только $0.9 \cdot 0 + 0.1 \cdot 5 = 0.5$, и в режиме `eval()` числа получаются совсем другими. Поэтому BN в режиме прогноза честен только после того, как сеть обучилась на многих батчах.

::: deep Тонкости BatchNorm в PyTorch
- **Дисперсия с делением на $n - 1$.** В `running_var` PyTorch кладёт дисперсию батча с делением на $n - 1$, а не на $n$: $0.9 \cdot 1 + 0.1 \cdot 20/3 = 1.5667$ вместо $0.9 + 0.1 \cdot 5 = 1.4$. На батчах из десятков объектов разница незаметна.
- **Очень маленькие батчи (2–8 объектов).** Среднее и дисперсия по батчу шумные, BN мешает больше, чем помогает. Для таких случаев есть `nn.LayerNorm` — нормировка по нейронам одного объекта, без батча.
:::

::: quiz
После обучения сети с BatchNorm нужно получить прогноз для одного гостя. В режиме `model.train()` PyTorch сообщает `Expected more than 1 value per channel when training`. Как получить прогноз, который не зависит от соседних строк в пакете?

- [x] Переключить модель в режим `model.eval()` и подать признаки гостя.
  > BatchNorm возьмёт среднее и дисперсию, накопленные на обучении.
- [ ] Оставить `model.train()`, обернув прогноз гостя в `torch.no_grad()`.
  > Запись градиентов отключится, а BatchNorm продолжит брать статистики текущего пакета.
- [ ] Увеличить `eps` в BatchNorm и передать ту же строку с признаками.
  > `eps` защищает от деления на ноль. Проверка размера пакета сработает и при большем `eps`.
- [ ] Собрать пакет с другими гостями и сделать прогноз в `model.train()`.
  > Сообщение исчезнет, но прогноз гостя будет зависеть от соседей по пакету, а накопленные статистики изменятся.
:::

::: warn Типичные ошибки
- **Забыли `model.eval()`.** BN в режиме обучения нормирует по текущему батчу: прогноз гостя зависит от того, с кем он попал в батч, и меняется от запуска к запуску. Плюс скользящие средние продолжают «уезжать» на тестовых данных.
- **Батч из одного объекта при обучении.** Падает `ValueError: Expected more than 1 value per channel when training`. Чаще всего это последний короткий батч эпохи: у `DataLoader` есть `drop_last=True`.
:::

{{practice: batchnorm}}

## Видеокарта и smoke-test

**Зачем.** Сеть для распознавания анкет или текстов отзывов «Зерна» на процессоре может учиться часами. Видеокарта (GPU) считает умножения матриц параллельно и ускоряет это в разы, а иногда в десятки раз. Но долгий запуск страшен другим: через три часа выясняется, что в цикле была ошибка. Поэтому перед любым долгим обучением делают **smoke-test** — «дымовую проверку»: короткий прогон, который за минуту ловит грубые ошибки.

::: tip Аналогия
Название пришло от электроники: собрал плату, включил — если не задымилось, можно проверять всерьёз. В кофейне то же самое перед открытием новой точки: варят первые десять чашек для своих, а не сразу встречают очередь. Отличие: «не задымилось» ещё не значит «работает правильно» — smoke-test ловит поломки, а качество модели проверяет только валидация.
:::

**Как перенести вычисления на видеокарту.** В PyTorch и модель, и каждый батч явно отправляют на одно и то же устройство:

```python static
import torch

if torch.cuda.is_available():
    device = "cuda"                       # видеокарта NVIDIA
elif torch.backends.mps.is_available():
    device = "mps"                        # видеоядро Mac на Apple Silicon
else:
    device = "cpu"

model = ChurnNet(n_in=8).to(device)      # веса — на устройство один раз (ChurnNet — из урока про PyTorch)
for xb, yb in train_loader:
    xb, yb = xb.to(device), yb.to(device) # каждый батч — на то же устройство
    ...
preds = model(X_test.to(device)).detach().cpu().numpy()   # назад в numpy — через .cpu()
```

**Что здесь происходит:**

- `torch.cuda.is_available()` — есть ли видеокарта NVIDIA с драйверами; `mps` — ускоритель на Mac с процессором Apple. Если ускоритель недоступен, выбирается CPU. Быстродействие сравнивают на одинаковых данных.
- `.to(device)` у модели переносит все её параметры; у тензора возвращает **копию** на устройстве — поэтому `xb = xb.to(device)`, а не просто `xb.to(device)`.
- `.cpu()` перед `.numpy()` — numpy живёт только в обычной памяти.

Своей видеокарты нет — подойдёт облачный блокнот с GPU (например, Google Colab или Kaggle Notebooks): если среде выделено совместимое устройство и установлен PyTorch с CUDA, `torch.cuda.is_available()` вернёт `True`. Код, написанный с `device`, переносится туда без правок.

**Smoke-test — четыре проверки за минуту:**

1. **Один батч вперёд:** проверьте форму, которую ждёт функция потерь. Для бинарной задачи в примере ниже это одна оценка на строку. Для десяти цифр это десять логитов на строку и один индекс класса в метках. Проверьте, что выходы конечны.
2. **Стартовая потеря:** при примерно равных вероятностях правильному классу достаётся около $1/K$, как в предыдущем уроке. Тогда потеря близка к $\ln K$: $\ln 2 \approx 0.693$ для бинарной задачи, $\ln 10 \approx 2.303$ для десяти цифр. При большом расхождении проверьте масштаб весов и признаков, метки и функцию потерь.
3. **Обучение на крошечном куске:** возьмите 16–32 объекта, выключите dropout и сделайте несколько сотен шагов на одних и тех же строках. Ожидайте заметного снижения потери. Если она застряла, проверьте обновление обоих слоёв, данные и темп обучения.
4. **Короткая эпоха на 1 % данных:** засечь время и умножить — станет ясно, сколько ждать полного обучения, и не упадёт ли что-то на сохранении результатов.

::: figure nn-smoke-test
Четыре проверки по порядку и что искать, если проверка не прошла. Синим — результаты проверок 1–3 на numpy-сети с полумесяцами из кода ниже.
:::

Проверки 1–3 на нашей numpy-сети с полумесяцами:

```python
import numpy as np
from sklearn.datasets import make_moons

X, y = make_moons(400, noise=0.2, random_state=0)

def init(hidden=16, seed=0):
    rng = np.random.default_rng(seed)
    return [rng.normal(size=(2, hidden)) * np.sqrt(2 / 2), np.zeros(hidden),   # He для слоя 2 → 16
            rng.normal(size=hidden) * np.sqrt(1 / hidden), 0.0]               # Xavier для выхода

def logits(params, X):
    W1, b1, w2, b2 = params
    return np.maximum(0, X @ W1 + b1) @ w2 + b2

def loss_of(params, X, y):
    z = logits(params, X)
    return float(np.mean(np.logaddexp(0, z) - y * z))                        # BCE по логитам

def step(params, X, y, lr):
    W1, b1, w2, b2 = params
    Z1 = X @ W1 + b1
    H = np.maximum(0, Z1)
    p = 1 / (1 + np.exp(-(H @ w2 + b2)))
    d2 = (p - y) / len(y)
    dH = np.outer(d2, w2) * (Z1 > 0)
    return [W1 - lr * X.T @ dH, b1 - lr * dH.sum(axis=0), w2 - lr * H.T @ d2, b2 - lr * d2.sum()]

params = init()
z = logits(params, X[:32])
print("1) форма выхода:", z.shape, "| выходы конечны:", bool(np.isfinite(z).all()))
print("2) стартовая потеря:", round(loss_of(params, X, y), 3), "| ориентир ln 2 =", round(float(np.log(2)), 3))
Xs, ys = X[:16], y[:16]
for _ in range(300):
    params = step(params, Xs, ys, 0.5)
print("3) потеря на 16 объектах после 300 шагов:", round(loss_of(params, Xs, ys), 3))
```

**Что здесь происходит:**

- `init` — веса по He и Xavier (урок «Граф вычислений, инициализация и обрезка градиента»), `logits` — прямой проход без сигмоиды, `loss_of` — устойчивая логистическая потеря по логитам (раздел «Выход и потеря под тип задачи» урока «Softmax, выход под задачу и мини-батчи»), `step` — один шаг обучения из урока «Обучение сети: обратное распространение ошибки».
- Проверка 1 — один батч из 32 объектов: выход формы (32,), все числа конечны.
- Проверка 2 — потеря до обучения сравнивается с $\ln 2$.
- Проверка 3 — 300 шагов только на 16 объектах.

Стартовая потеря 0.687 близка к ориентиру 0.693. После 300 шагов потеря на 16 объектах равна 0.048. Сеть способна запомнить этот кусок. Если две версии шага дают одинаковый старт, а после обучения одна застряла около 0.4, сравните, как изменились обе матрицы после первого обновления. Совпадение формы выхода и стартовой потери проверяет в основном прямой проход.

В PyTorch тот же тест — десяток строк перед долгим запуском:

```python static
xb, yb = next(iter(train_loader))                 # один батч
xb, yb = xb.to(device), yb.to(device)
smoke_model = ChurnNet(n_in=xb.shape[1], p_drop=0).to(device)
with torch.no_grad():
    logits = smoke_model(xb)
    assert logits.shape == yb.shape and torch.isfinite(logits).all()
    print("стартовая потеря:", loss_fn(logits, yb).item())      # ориентир ln 2 ≈ 0.693

opt = torch.optim.Adam(smoke_model.parameters(), lr=1e-2)
smoke_model.train()
for _ in range(300):                               # зазубрить один батч
    opt.zero_grad()
    loss = loss_fn(smoke_model(xb), yb)
    loss.backward()
    opt.step()
smoke_model.eval()
with torch.no_grad():
    print("после 300 шагов на одном батче:", loss_fn(smoke_model(xb), yb).item())
```

Здесь `ChurnNet` из урока про PyTorch создаётся заново для проверки, с `p_drop=0`. Потери до и после обучения измеряются на одном пакете, последняя считается с весами после 300-го обновления. Для полноценного обучения создайте свежую сеть с выбранной настройкой dropout.

::: warn Типичные ошибки
- **`Expected all tensors to be on the same device`.** Модель на `cuda`, а батч остался на `cpu` (или наоборот). Каждый тензор, который входит в модель или в потерю, — через `.to(device)`.
- **`xb.to(device)` без присвоения.** Метод тензора возвращает копию, исходный тензор остаётся на старом месте — та же ошибка про устройства.
- **Smoke-test пропущен «потому что код маленький».** Сеть с ошибкой в градиентах часто всё равно учится — медленнее и хуже, и без теста это выглядит как «плохие гиперпараметры». Часы подбора `lr` вместо минуты проверки.
:::

{{practice: start-loss, smoke-test}}

## Готовый блокнот: всё вместе

Теперь у вас есть всё, что нужно для полной сети на PyTorch: класс `nn.Module` и цикл обучения (урок «PyTorch: то же самое, но в промышленном масштабе»), выход, потеря и мини-батчи (урок «Softmax, выход под задачу и мини-батчи»), dropout, BatchNorm и smoke-test (этот урок). Всё это вместе собрано в готовом блокноте [ch11-pytorch-tabular.ipynb](../notebooks/extra/ch11-pytorch-tabular.ipynb): сеть на PyTorch предсказывает минуты доставки «Зерна», с классом `nn.Module`, функцией `train_loop` (сохраняет веса лучшей эпохи), загрузкой данных через `DataLoader`, smoke-тестом, журналом экспериментов в DataFrame и честным сравнением с бустингом.

В архиве курса блокнот лежит в папке `notebooks/extra/`, данные (`deliveries.csv`) он находит сам в папке `data` курса. Поставьте `torch` (`uv add torch`, глава 2) и выполняйте сверху вниз; время выполнения зависит от устройства.

Ширину, эпоху и dropout выбирайте по валидации. В конце блокнота передайте коллеге файл весов выбранной модели и описание её архитектуры, порядок входных столбцов, параметры масштабирования и обратного перевода прогноза в минуты. Приложите 16 контрольных входов, ожидаемые прогнозы в минутах и команду запуска. Коллега создаёт новый экземпляр сети и сверяет все 16 значений. В отчёте укажите максимальное расхождение в минутах.

## Практика

## task: dropout | Dropout руками | base

Напишите функцию `dropout(H, rate, rng)`: маска «оставить» — `rng.random(H.shape) >= rate`, результат — `H * mask / (1 - rate)`. Примените к матрице из единиц 1000 × 50 с `rate = 0.3` и генератором `np.random.default_rng(0)`. Сохраните `kept_share` — долю ненулевых элементов (3 знака) и `mean_after` — среднее результата (3 знака).

### starter
```python
import numpy as np
H = np.ones((1000, 50))

```

### check
```python
import numpy as _np
_drop = need('dropout')
_activations = _np.array([[0.0, 2.0, 6.0], [1.0, 4.0, 3.0]])
_rate = 0.45
_mask = _np.random.default_rng(17).random(_activations.shape) >= _rate
_expected = _activations * _mask / (1 - _rate)
_actual = _np.asarray(_drop(_activations.copy(), _rate, _np.random.default_rng(17)))
assert _actual.shape == _expected.shape and _np.allclose(_actual, _expected), 'Проверьте dropout на матрице с нулями и разными значениями. Умножьте саму матрицу на маску и используйте переданный rate в маске и масштабе.'
m = _np.random.default_rng(0).random((1000, 50)) >= 0.3
out = m / 0.7
assert close(need('kept_share'), round((out != 0).mean(), 3), 0.0011), f'kept_share = {need("kept_share")}.'
assert close(need('mean_after'), round(out.mean(), 3), 0.0011), f'mean_after = {need("mean_after")}.'
```

### hint
`mask = rng.random(H.shape) >= rate`; генератор создайте один раз и передайте в функцию.

### hint
Оставшиеся значения масштабируйте: `H * mask / (1 - rate)`.

### solution
```python
import numpy as np
H = np.ones((1000, 50))

def dropout(H, rate, rng):
    mask = rng.random(H.shape) >= rate
    return H * mask / (1 - rate)

out = dropout(H, 0.3, np.random.default_rng(0))
kept_share = round((out != 0).mean(), 3)
mean_after = round(out.mean(), 3)
```

### explain
Выключено около 30 % значений. Среднее осталось около 1, потому что сохранённые значения выросли в 1 / 0.7 раза. Для входа из разных чисел маска задаёт, какие значения останутся. Например, исходный ноль останется нулём при любом элементе маски.

## task: dropout-net | Dropout против переобучения | plus

Проверьте, как dropout влияет на качество сети с 64 скрытыми нейронами на полумесяцах с шумом. Данные уже разделены. Обучайте на 60 точках `X_train, y_train`. Сравнивайте настройки на 390 точках `X_validation, y_validation`. Оставшиеся 150 точек отложены для финальной оценки. В заготовке есть функция обучения с параметром `rate`. Добавьте dropout на скрытом слое.

- после `H = np.maximum(0, Z1)`: маска `M = (rng.random(H.shape) >= rate) / (1 - rate)` и `H = H * M` — как в задаче «Dropout руками»;
- в обратном проходе ошибка идёт только через оставленные нейроны и с тем же множителем: `dH = np.outer(d2, w2) * (Z1 > 0) * M`;
- при `rate = 0` dropout не применяется (`M = 1.0`).

Готовая функция `accuracy(params, X, y)` возвращает долю верных ответов для выбранной пары массивов. При прогнозе она использует полный скрытый слой. Обучите сети с `rate` = 0, 0.3 и 0.5 (`lr=0.5`, `steps=2000`, `seed=0`) и сохраните `res` — словарь `{rate: (доля верных на обучении, доля верных на валидации)}`, 3 знака, и `best_rate` — `rate` с наибольшей долей верных на валидации.

### setup
```python
import numpy as np
from sklearn.datasets import make_moons
from sklearn.model_selection import train_test_split
X, y = make_moons(600, noise=0.3, random_state=1)
X, X_final, y, y_final = train_test_split(X,y,test_size=.25,random_state=42)
X_train, X_validation, y_train, y_validation = train_test_split(X, y, train_size=60, random_state=0)
# Имена из предыдущей версии сохранены для старых решений.
X_test, y_test = X_validation, y_validation

def accuracy(params, X, y):
    W1, b1, w2, b2 = params
    return round(float(((np.maximum(0, X @ W1 + b1) @ w2 + b2 > 0) == y).mean()), 3)
```

### starter
```python
import numpy as np

def train_drop(X, y, hidden, lr, steps, seed, rate=0.0):
    rng = np.random.default_rng(seed)
    W1 = rng.normal(size=(X.shape[1], hidden)) * 0.5
    b1 = np.zeros(hidden)
    w2 = rng.normal(size=hidden) * 0.5
    b2 = 0.0
    for _ in range(steps):
        Z1 = X @ W1 + b1
        H = np.maximum(0, Z1)
        # здесь — маска dropout M (или M = 1.0 при rate = 0)
        p = 1 / (1 + np.exp(-(H @ w2 + b2)))
        d2 = (p - y) / len(y)
        dH = np.outer(d2, w2) * (Z1 > 0)
        w2 = w2 - lr * H.T @ d2
        b2 = b2 - lr * d2.sum()
        W1 = W1 - lr * X.T @ dH
        b1 = b1 - lr * dH.sum(axis=0)
    return W1, b1, w2, b2

res = {}

```

### check
```python
import numpy as _np
from sklearn.datasets import make_moons as _make_moons
from sklearn.model_selection import train_test_split as _split

_features, _labels = _make_moons(600, noise=0.3, random_state=1)
_features, _, _labels, _ = _split(_features, _labels, test_size=0.25, random_state=42)
Xa, Xb, ya, yb = _split(_features, _labels, train_size=60, random_state=0)

def _tr(X, y, hidden, lr, steps, seed, rate):
    rng = _np.random.default_rng(seed)
    W1 = rng.normal(size=(X.shape[1], hidden)) * 0.5
    b1 = _np.zeros(hidden)
    w2 = rng.normal(size=hidden) * 0.5
    b2 = 0.0
    for _ in range(steps):
        Z1 = X @ W1 + b1
        H = _np.maximum(0, Z1)
        if rate > 0:
            M = (rng.random(H.shape) >= rate) / (1 - rate)
            H = H * M
        else:
            M = 1.0
        p = 1 / (1 + _np.exp(-(H @ w2 + b2)))
        d2 = (p - y) / len(y)
        dH = _np.outer(d2, w2) * (Z1 > 0) * M
        W1 = W1 - lr * X.T @ dH
        b1 = b1 - lr * dH.sum(axis=0)
        w2 = w2 - lr * H.T @ d2
        b2 = b2 - lr * d2.sum()
    return W1, b1, w2, b2

def _accuracy(params, X, y):
    W1, b1, w2, b2 = params
    logits = _np.maximum(0, X @ W1 + b1) @ w2 + b2
    return round(float(((logits > 0) == y).mean()), 3)

_train = need('train_drop')
for _rate in (0, 0.4):
    _args = (Xa[:8], ya[:8], 5, 0.2, 3, 11, _rate)
    _expected = _tr(*_args)
    _actual = tuple(_train(*_args))
    assert len(_actual) == 4, 'train_drop должна вернуть W1, b1, w2 и b2.'
    for _name, _got, _want in zip(('W1', 'b1', 'w2', 'b2'), _actual, _expected):
        assert _np.shape(_got) == _np.shape(_want) and _np.allclose(_got, _want), f'Проверьте обновление {_name} в коротком запуске с rate={_rate}. Используйте переданные параметры и одну маску для прямого и обратного проходов.'

want = {}
got = need('res', dict)
score = need('accuracy')
for rate in (0, 0.3, 0.5):
    params = _tr(Xa, ya, 64, 0.5, 2000, 0, rate)
    want[rate] = (_accuracy(params, Xa, ya), _accuracy(params, Xb, yb))
    actual_scoring = (score(params, Xa, ya), score(params, Xb, yb))
    assert _np.allclose(actual_scoring, want[rate], rtol=0, atol=0.00051), 'При оценке оставьте готовую accuracy или посчитайте логиты по всему скрытому слою без маски. Долю верных считайте по переданным меткам.'
    values = _np.asarray(got.get(rate))
    assert values.shape == (2,), f'Сохраните в res[{rate}] пару долей: обучение, затем валидация.'
    assert _np.allclose(values, want[rate], rtol=0, atol=0.0011), f'Сверьте res[{rate}]: одна и та же обученная сеть оценивается на обучении и валидации с выключенным dropout.'
assert need('best_rate') == max(want, key=lambda r: want[r][1]), f'best_rate = {need("best_rate")}.'
```

### hint
После строки с ReLU: `if rate > 0:` → `M = (rng.random(H.shape) >= rate) / (1 - rate)` и `H = H * M`; `else:` → `M = 1.0`. Генератор — тот же `rng`, что создавал веса.

### hint
В обратном проходе добавьте `* M` в конец строки `dH = ...`. Затем цикл: `for rate in (0, 0.3, 0.5): params = train_drop(X_train, y_train, 64, 0.5, 2000, 0, rate)` и `res[rate] = (accuracy(params, X_train, y_train), accuracy(params, X_validation, y_validation))`.

### solution
```python
import numpy as np

def train_drop(X, y, hidden, lr, steps, seed, rate=0.0):
    rng = np.random.default_rng(seed)
    W1 = rng.normal(size=(X.shape[1], hidden)) * 0.5
    b1 = np.zeros(hidden)
    w2 = rng.normal(size=hidden) * 0.5
    b2 = 0.0
    for _ in range(steps):
        Z1 = X @ W1 + b1
        H = np.maximum(0, Z1)
        if rate > 0:
            M = (rng.random(H.shape) >= rate) / (1 - rate)
            H = H * M
        else:
            M = 1.0
        p = 1 / (1 + np.exp(-(H @ w2 + b2)))
        d2 = (p - y) / len(y)
        dH = np.outer(d2, w2) * (Z1 > 0) * M
        w2 = w2 - lr * H.T @ d2
        b2 = b2 - lr * d2.sum()
        W1 = W1 - lr * X.T @ dH
        b1 = b1 - lr * dH.sum(axis=0)
    return W1, b1, w2, b2

res = {}
for rate in (0, 0.3, 0.5):
    params = train_drop(X_train, y_train, 64, 0.5, 2000, 0, rate)
    res[rate] = (accuracy(params, X_train, y_train), accuracy(params, X_validation, y_validation))
best_rate = max(res, key=lambda r: res[r][1])
print(res, best_rate)
```

### explain
На текущем разбиении доли верных на валидации для rate 0, 0.3 и 0.5 составляют 0.879, 0.874 и 0.872. Поэтому здесь выбираем rate = 0. Результат получен на 390 точках при одной инициализации. На другой выборке, при другой ширине сети или другой доле выключаемых нейронов выбор может измениться.

## task: batchnorm | BatchNorm руками | base

Напишите две функции, как в теории: `batchnorm_train(Xb, gamma, beta, run_mean, run_var, momentum=0.1, eps=1e-5)` возвращает `(out, run_mean, run_var)` — нормированный батч и обновлённые скользящие средние (дисперсию считайте `Xb.var(axis=0)`); `batchnorm_eval(X, gamma, beta, run_mean, run_var, eps=1e-5)` нормирует по скользящим средним.

Данные — первые 6 гостей, три признака (`B` в заготовке), `gamma` и `beta` заданы, стартовые `run_mean` — нули, `run_var` — единицы. Пропустите через `batchnorm_train` сначала батч `B[:3]`, затем `B[3:]`. Сохраните `out1` — выход первого батча (3 знака), `run_mean` и `run_var` после двух батчей (4 знака) и `pred` — `batchnorm_eval` для первого гостя `B[:1]` после двух батчей (3 знака).

### starter
```python
import numpy as np
import pandas as pd
g = pd.read_csv("guests_churn.csv")
B = g[["visits_90d", "days_since_last", "complaints"]].head(6).to_numpy(float)
gamma = np.array([1.0, 2.0, 0.5])
beta = np.array([0.0, 1.0, -1.0])
run_mean, run_var = np.zeros(3), np.ones(3)

```

### check
```python
import numpy as _np
import pandas as _pd
B0 = _pd.read_csv("guests_churn.csv")[["visits_90d", "days_since_last", "complaints"]].head(6).to_numpy(float)
ga, be = _np.array([1.0, 2.0, 0.5]), _np.array([0.0, 1.0, -1.0])
def _bt(Xb, rm, rv):
    mu, var = Xb.mean(0), Xb.var(0)
    return ga * (Xb - mu) / _np.sqrt(var + 1e-5) + be, 0.9 * rm + 0.1 * mu, 0.9 * rv + 0.1 * var
o1, rm, rv = _bt(B0[:3], _np.zeros(3), _np.ones(3)); _, rm, rv = _bt(B0[3:], rm, rv)
pr = ga * (B0[:1] - rm) / _np.sqrt(rv + 1e-5) + be
f = need('batchnorm_train')
t_out, t_rm, t_rv = f(B0[:3], ga, be, _np.zeros(3), _np.ones(3))
assert _np.allclose(t_out, o1, atol=1e-6), 'batchnorm_train нормирует не так: среднее и дисперсия — по объектам батча (axis=0), затем gamma * x̂ + beta.'
assert _np.allclose(t_rm, 0.1 * B0[:3].mean(0)), 'Скользящее среднее: (1 - momentum) * run_mean + momentum * среднее батча.'
assert _np.allclose(need('out1'), o1.round(3), atol=1e-3), f'out1 = {need("out1")}.'
assert _np.allclose(need('run_mean'), rm.round(4), atol=1e-4) and _np.allclose(need('run_var'), rv.round(4), atol=1e-4), f'run_mean = {need("run_mean")}, run_var = {need("run_var")}. Проверьте, что второй батч продолжил обновлять скользящие средние после первого.'
assert _np.allclose(need('pred'), pr.round(3), atol=1e-3), f'pred = {need("pred")}, а нужно {pr.round(3)}. На прогнозе батч не нужен — только run_mean и run_var.'
```

### hint
Внутри `batchnorm_train`: `mu, var = Xb.mean(axis=0), Xb.var(axis=0)`, выход — `gamma * (Xb - mu) / np.sqrt(var + eps) + beta`, затем два обновления скользящих средних.

### hint
Два вызова подряд, каждый раз перезаписывая скользящие средние: `out1, run_mean, run_var = batchnorm_train(B[:3], gamma, beta, run_mean, run_var)`, потом то же для `B[3:]`. Округлять — только при сохранении результатов.

### solution
```python
import numpy as np
import pandas as pd
g = pd.read_csv("guests_churn.csv")
B = g[["visits_90d", "days_since_last", "complaints"]].head(6).to_numpy(float)
gamma = np.array([1.0, 2.0, 0.5])
beta = np.array([0.0, 1.0, -1.0])
run_mean, run_var = np.zeros(3), np.ones(3)

def batchnorm_train(Xb, gamma, beta, run_mean, run_var, momentum=0.1, eps=1e-5):
    mu, var = Xb.mean(axis=0), Xb.var(axis=0)
    out = gamma * (Xb - mu) / np.sqrt(var + eps) + beta
    run_mean = (1 - momentum) * run_mean + momentum * mu
    run_var = (1 - momentum) * run_var + momentum * var
    return out, run_mean, run_var

def batchnorm_eval(X, gamma, beta, run_mean, run_var, eps=1e-5):
    return gamma * (X - run_mean) / np.sqrt(run_var + eps) + beta

out1, run_mean, run_var = batchnorm_train(B[:3], gamma, beta, run_mean, run_var)
_, run_mean, run_var = batchnorm_train(B[3:], gamma, beta, run_mean, run_var)
pred = batchnorm_eval(B[:1], gamma, beta, run_mean, run_var).round(3)
out1, run_mean, run_var = out1.round(3), run_mean.round(4), run_var.round(4)
print(out1, run_mean, run_var, pred)
```

### explain
В первом батче у каждого столбца после нормировки среднее 0, а масштаб задают `gamma` и `beta`: второй столбец растянут вдвое и сдвинут на 1. Третий столбец — жалобы — у всех шести гостей нулевой: дисперсия 0, и без `eps` было бы деление 0 / 0 = `nan`; с `eps` выход равен просто `beta` = −1. Скользящие средние после двух батчей ещё далеки от правды: среднее визитов 0.64 при настоящем 3.33 — от стартового нуля ушли только на $1 - 0.9^2 = 19\%$ пути. Поэтому `pred` для первого гостя (2.44 и 1.43) совсем не похож на его же выход в режиме обучения (0.981 и −1.172). Это та же картина, что у PyTorch в теории: режим прогноза BN честен только после многих батчей обучения.

## task: start-loss | Разумная стартовая потеря | warmup

Вторая проверка smoke-теста — стартовая потеря около $\ln K$, где $K$ — число классов. Коллеги прислали стартовые потери четырёх запусков: `runs = {имя: (число классов K, стартовая потеря)}` — словарь в заготовке. Сохраните:

- `ref` — словарь `{имя: ln K}` для каждого запуска (3 знака);
- `suspicious` — список имён запусков, у которых стартовая потеря отличается от $\ln K$ больше чем на 25 % от $\ln K$, в порядке словаря `runs`.

### starter
```python
import numpy as np
runs = {
    "отток": (2, 0.702),
    "цифры в анкетах": (10, 2.297),
    "категории напитков": (4, 9.81),
    "тональность отзывов": (3, 0.012),
}

```

### check
```python
import numpy as _np
R = {"отток": (2, 0.702), "цифры в анкетах": (10, 2.297), "категории напитков": (4, 9.81), "тональность отзывов": (3, 0.012)}
ref = need('ref', dict)
for k, (K, s) in R.items():
    assert k in ref and close(ref[k], round(float(_np.log(K)), 3), 0.0011), f'ref[{k!r}] = {ref.get(k)}, а нужно {round(float(_np.log(K)), 3)}: натуральный логарифм числа классов, np.log(K).'
want = [k for k, (K, s) in R.items() if abs(s - _np.log(K)) > 0.25 * _np.log(K)]
assert list(need('suspicious')) == want, f'suspicious = {need("suspicious")}, а нужно {want}.'
```

### hint
Натуральный логарифм — `np.log(K)`. Отклонение — `abs(start - np.log(K))`, порог — `0.25 * np.log(K)`.

### hint
`ref = {k: round(float(np.log(K)), 3) for k, (K, s) in runs.items()}`, `suspicious = [k for k, (K, s) in runs.items() if abs(s - np.log(K)) > 0.25 * np.log(K)]`.

### solution
```python
import numpy as np
runs = {
    "отток": (2, 0.702),
    "цифры в анкетах": (10, 2.297),
    "категории напитков": (4, 9.81),
    "тональность отзывов": (3, 0.012),
}

ref = {k: round(float(np.log(K)), 3) for k, (K, s) in runs.items()}
suspicious = [k for k, (K, s) in runs.items() if abs(s - np.log(K)) > 0.25 * np.log(K)]
print(ref, suspicious)
```

### explain
Ориентиры: $\ln 2 = 0.693$, $\ln 10 = 2.303$, $\ln 4 = 1.386$, $\ln 3 = 1.099$. Отток и цифры стартуют как надо — сеть пока «не знает» и раздаёт классам почти равные вероятности. У категорий напитков потеря в 7 раз больше ориентира: сеть с первого шага уверенно ошибается — так бывает при слишком крупных начальных весах или нестандартизованных признаках (урок «Граф вычислений, инициализация и обрезка градиента»). Подозрительна и тональность: потеря почти ноль **до** обучения означает, что сеть уже знает ответ, — чаще всего ответ просочился в признаки (утечка — урок «Категориальные признаки и утечки» главы 6) или во всех строках один и тот же класс. Обе ситуации видно за секунду, ещё до долгого запуска.

## task: smoke-test | Smoke-test находит ошибку | plus

Коллега прислал две версии шага обучения сети с полумесяцами из урока «Обучение сети: обратное распространение ошибки» — `step_a` и `step_b` (они уже загружены, код скрыт). Обе выглядят рабочими: на полумесяцах потеря у обеих падает. Найдите версию с ошибкой smoke-тестом. В заготовке есть данные `X`, `y`, функции `init()` и `loss_of(params, X, y)` из теории.

Напишите `smoke(step, n=16, steps=300, lr=0.5)`: берёт свежие веса `init()`, считает стартовую потерю на **всех** `X, y`, затем делает `steps` шагов `params = step(params, X[:n], y[:n], lr)` только на первых `n` объектах и возвращает `(стартовая потеря, потеря на этих n объектах после обучения)`. Сохраните:

- `res` — словарь `{"a": …, "b": …}` с парами для обеих версий (3 знака);
- `start_ok` — `True`, если стартовая потеря отличается от $\ln 2$ меньше чем на 0.1;
- `buggy` — `"a"` или `"b"`: у какой версии потеря на 16 объектах не опустилась ниже 0.1;
- `both_learn` — `True`, если у обеих версий потеря на 16 объектах после обучения меньше стартовой.

### setup
```python
import numpy as np
from sklearn.datasets import make_moons
X, y = make_moons(400, noise=0.2, random_state=0)
def init(hidden=16, seed=0):
    rng = np.random.default_rng(seed)
    return [rng.normal(size=(2, hidden)) * np.sqrt(2 / 2), np.zeros(hidden),
            rng.normal(size=hidden) * np.sqrt(1 / hidden), 0.0]
def loss_of(params, X, y):
    W1, b1, w2, b2 = params
    z = np.maximum(0, X @ W1 + b1) @ w2 + b2
    return float(np.mean(np.logaddexp(0, z) - y * z))
def _make_step(mask_sign):
    def step(params, X, y, lr):
        W1, b1, w2, b2 = params
        Z1 = X @ W1 + b1
        H = np.maximum(0, Z1)
        p = 1 / (1 + np.exp(-(H @ w2 + b2)))
        d2 = (p - y) / len(y)
        dH = np.outer(d2, w2) * ((Z1 > 0) if mask_sign > 0 else (Z1 < 0))
        return [W1 - lr * X.T @ dH, b1 - lr * dH.sum(axis=0), w2 - lr * H.T @ d2, b2 - lr * d2.sum()]
    return step
step_a = _make_step(1)
step_b = _make_step(-1)
```

### starter
```python
import numpy as np

def smoke(step, n=16, steps=300, lr=0.5):
    params = init()
    ...

```

### check
```python
import numpy as _np
X0, y0 = need('X'), need('y')
ini, lo = need('init'), need('loss_of')

def _sm(step, n, steps, lr):
    params = ini()
    start = lo(params, X0, y0)
    for _ in range(steps):
        params = step(params, X0[:n], y0[:n], lr)
    return start, lo(params, X0[:n], y0[:n])

f = need('smoke')
res0 = need('res', dict)
want = {}
for k in ('a', 'b'):
    step = need('step_' + k)
    want[k] = _sm(step, 16, 300, 0.5)
    values = _np.asarray(f(step))
    assert values.shape == (2,) and _np.allclose(values, want[k], rtol=0, atol=0.0011), f'Проверьте smoke(step_{k}). Верните стартовую потерю на всех X и итоговую на первых n строках.'
    transfer = _np.asarray(f(step, 5, 2, 0.1))
    assert transfer.shape == (2,) and _np.allclose(transfer, _sm(step, 5, 2, 0.1), rtol=0, atol=0.0011), f'В smoke(step_{k}, 5, 2, 0.1) используйте переданные n, steps и lr.'
    reported = _np.asarray(res0.get(k))
    assert reported.shape == (2,), f'В res[{k!r}] нужна пара: стартовая потеря и потеря после обучения.'
    assert _np.allclose(reported, _np.round(want[k], 3), rtol=0, atol=0.0011), f'Проверьте порядок и округление двух потерь в res[{k!r}].'
assert need('start_ok') == (abs(want['a'][0] - _np.log(2)) < 0.1), f'start_ok = {need("start_ok")}.'
assert need('buggy') == [k for k in want if want[k][1] >= 0.1][0], f'buggy = {need("buggy")!r}.'
assert need('both_learn') == all(want[k][1] < want[k][0] for k in want), f'both_learn = {need("both_learn")}.'
```

### hint
Внутри `smoke`: `start = loss_of(params, X, y)`, цикл `for _ in range(steps): params = step(params, X[:n], y[:n], lr)`, затем `return start, loss_of(params, X[:n], y[:n])`.

### hint
`res = {k: tuple(round(v, 3) for v in smoke(s)) for k, s in {"a": step_a, "b": step_b}.items()}`. Сравнение с $\ln 2$ — через `np.log(2)`.

### hint
`buggy = [k for k in res if res[k][1] >= 0.1][0]`, `both_learn = all(res[k][1] < res[k][0] for k in res)`.

### solution
```python
import numpy as np

def smoke(step, n=16, steps=300, lr=0.5):
    params = init()
    start = loss_of(params, X, y)
    for _ in range(steps):
        params = step(params, X[:n], y[:n], lr)
    return start, loss_of(params, X[:n], y[:n])

res = {k: tuple(round(v, 3) for v in smoke(s)) for k, s in {"a": step_a, "b": step_b}.items()}
start_ok = abs(res["a"][0] - np.log(2)) < 0.1
buggy = [k for k in res if res[k][1] >= 0.1][0]
both_learn = all(res[k][1] < res[k][0] for k in res)
print(res, start_ok, buggy, both_learn)
```

### explain
Стартовая потеря у обеих версий одинаковая — 0.687 (веса одни и те же), и она близка к $\ln 2$: прямой проход и масштабы в порядке. Разница видна только на третьей проверке: версия `a` за 300 шагов «зазубрила» 16 объектов до 0.048, версия `b` застряла на 0.402. При этом обе учатся — потеря у `b` тоже ниже стартовой, — поэтому на графике обычного обучения ошибку легко принять за «неудачный `lr`». В `step_b` перепутана маска ReLU: `(Z1 < 0)` вместо `(Z1 > 0)`. Выходной слой учится правильно, а в скрытом градиент идёт к нейронам, которые на данном объекте выключены (их выход 0, на прогноз они не влияли), и не доходит до включённых. Веса скрытого слоя меняются не туда, и полезную работу делает фактически только последний слой. Числовая проверка градиента (урок «Обучение сети: обратное распространение ошибки») нашла бы эту ошибку точно, smoke-test — быстро и без знания формул.
