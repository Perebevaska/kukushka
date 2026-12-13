---
title: "Проект: прогноз трат на преобразованных признаках"
files: [family_members.csv]
revisions: {c1: train-rank-v2}
lead: "«Зерно» готовит для подрядчика учебную демонстрацию на синтетических анкетах. Вы проверите, сохраняются ли прогнозы трат при замене четырёх признаков их линейными комбинациями, и подготовите вывод о составе передаваемого комплекта."
recap:
  - "Матрица P меняет координаты. Если она обратима, владелец может вернуть свои данные в исходные координаты."
  - "В обычном МНК перенос весов P⁻¹ @ w сохраняет прогноз любой строки. Две независимо обученные модели с intercept дают одинаковые прогнозы на любых новых строках при полном столбцовом ранге обучающей матрицы с единицами."
  - "Ключ проверяют на обратимость (ранг) и обусловленность: почти вырожденная P портит точность вычислений."
  - "Вырожденный ключ может убрать нужную для прогноза компоненту. Удаление копии уже имеющегося признака сохраняет набор достижимых прогнозов."
  - "В синтетическом примере известны порядок признаков и seed. Совпадение прогнозов позволяет проверить модель. Для реальных анкет нужно отдельно согласовать доступ и проверить состав передаваемых данных."
---

## Задача

> Нам нужна модель годовых трат участника семейной программы. Для демонстрации у нас есть синтетические анкеты с четырьмя полями: пол, возраст, доход и размер семьи.
>
> Проверьте обычную линейную регрессию на исходных полях и на их линейных комбинациях. Сравните обе модели на одних и тех же участниках и на новой анкете. Отдельно объясните, что получатель увидит в демонстрационном комплекте и какие вопросы пришлось бы согласовать для работы с реальными данными.
>
> *Руководитель отдела данных*

## Данные

`family_members.csv` содержит 5000 синтетических анкет. Генератор рассчитывает годовые траты по четырём полям анкеты с добавлением шума. Дат анкетирования и периода трат в файле нет. Случайное разбиение оценивает прогноз для других участников этой же учебной выборки.

| столбец | что это |
|---|---|
| `member_id` | номер участника (подрядчику не передаём) |
| `gender` | пол (1 — женщина, 0 — мужчина) |
| `age` | возраст |
| `income_k` | доход по анкете, тыс. ₽ в месяц |
| `family_size` | членов семьи в программе |
| `spend_k` | траты за год, тыс. ₽ (целевой признак) |

## Ваш план перед ориентиром

До чтения разбора запишите, что будете сравнивать и при каком результате сочтёте прогноз сохранённым. Укажите порядок полей, способ разбиения и ключ сверки тестовых анкет. Объясните, как проверите новую анкету и что повторите, если преобразование потеряет ранг. Допустимое расхождение для любого прогноза равно `1e-8` тыс. ₽ при `rtol=0`. Сравнивайте исходные значения до округления.

Отдельно набросайте опись для подрядчика. Какие сведения увидит получатель? Что вы проверите в самих файлах и при каком результате остановите выдачу?

## Как начать в Jupyter

Скачайте [шаблон проекта](../notebooks/ch09-family-template.ipynb) и [check_notebook.py](../notebooks/check_notebook.py). Сохраните блокнот как `family.ipynb`, положите [family_members.csv](../data/family_members.csv) в папку `data/` рядом с ним и запустите первую ячейку с кодом. В архиве курса также подойдёт `../data/`. После каждого раздела с кодом запишите вывод в отдельной Markdown-ячейке перед следующим заголовком. Возьмите уже выполненные расчёты из карточек, если они у вас есть.

1. Возьмите признаки в порядке `gender, age, income_k, family_size`. Сохраните исходный порядок строк перед `train_test_split` с `test_size=0.25` и `random_state=42`. Сохраните ID и используйте одно разбиение для обеих моделей.
2. Обучите две обычные линейные регрессии со свободным членом. Первую обучите на исходных признаках, вторую на `X_train @ P`. Возьмите учебную матрицу `P = np.random.default_rng(42).normal(size=(4, 4))`. Посчитайте её ранг и число обусловленности `np.linalg.cond(P)`. Проверьте восстановление исходных признаков и ранг обучающей матрицы со столбцом единиц. Число обусловленности показывает, насколько обращение матрицы чувствительно к погрешностям.
3. Сравните R² и прогнозы по ID на одних и тех же 1 250 тестовых анкетах. Для второй модели используйте `X_test @ P`. Сверьте прогнозы для новой анкеты, подавая поля по именам и преобразуя её тем же `P`. Затем повторите вызов с вырожденной матрицей. Обучите вторую модель заново на новых смесях, запишите результат и объясните, какая общая гарантия исчезла.

### Файлы владельца

Сохраните рядом с блокнотом файлы из таблицы. В каждом CSV должна быть строка заголовков. Индекс pandas при записи опустите.

| Файл | Что в нём |
|---|---|
| `family.ipynb` | Расчёты и Markdown-выводы. В конце краткое письмо руководителю с результатом на тесте и новой анкете, выводом о вырожденной матрице и решением о допустимости демонстрации. |
| `README.md` | Относительные пути, версии зависимостей и шаги для чистого запуска блокнота и повторного вызова функции. Укажите принятый допуск и перечислите файлы демонстрации. |
| `compare.csv` | Столбцы `member_id,pred_open,pred_mix,abs_diff`. По одной строке на каждый из 1 250 тестовых ID. Оба прогноза и модуль их разности в тыс. ₽ сохраните без округления. |
| `split.csv` | Столбцы `member_id,part`. По одной строке на каждый из 5 000 ID. Значения `part` — `train` или `test`. |
| `family.py` | Модуль для коллеги, который повторяет расчёт в рабочем окружении владельца. |

В `family.py` определите `compare(data, P, member)`. Она принимает исходную таблицу как DataFrame, матрицу 4 × 4 и словарь со значениями новой анкеты по именам четырёх полей. Она возвращает тройку `(table, pred_open, pred_mix)`. `table` — DataFrame со столбцами как в `compare.csv`, ещё два значения — прогнозы для новой анкеты в тыс. ₽. Для локального запуска передайте коллеге `family.py` и укажите путь к учебным данным. Коллега импортирует функцию через `from family import compare` и меняет матрицу и анкету в аргументах. Для вырожденной `P` функция тоже возвращает результаты после повторного обучения. В блокноте покажите такой вызов и поясните результат.

### Демонстрация для подрядчика

Соберите локальную папку `demo/` для учебной репетиции. Используйте исходное разбиение и учебную матрицу от `default_rng(42)`. В ней ровно три CSV.

| Файл | Заголовок | Строки |
|---|---|---|
| `train_features.csv` | `z1,z2,z3,z4` | 3 750 строк с преобразованными признаками обучения |
| `train_target.csv` | `spend_k` | 3 750 годовых трат в том же порядке обучающих строк |
| `test_features.csv` | `z1,z2,z3,z4` | 1 250 строк с преобразованными тестовыми признаками |

Исходная таблица, ID, матрица, ответы теста и файлы владельца остаются за пределами `demo/`. В письме отдельно решите, допустим ли такой показ по учебной договорённости. Проверьте имена, заголовки, фактическое содержимое, состав и порядок строк. Убедитесь, что все строки синтетические и согласованный доступ охватывает именно эти поля. При лишнем поле или несогласованных данных остановите выдачу до исправления и повторной проверки. Все файлы остаются локально.

### Самопроверка

1. Выполните **Restart Kernel and Run All Cells**, сохраните выводы и запустите `python check_notebook.py family.ipynb` в окружении Jupyter. Сверьте, что в `split.csv` 3 750 обучающих и 1 250 тестовых ID без повторов и пересечений. В `compare.csv` должен быть ровно тот же набор тестовых ID.
2. Сопоставьте прогнозы по ID и проверьте модуль каждой разности. Для обратимой учебной матрицы проверьте, что разности для всех тестовых строк и новой анкеты укладываются в `atol=1e-8` при `rtol=0`. Перестановка целых строк с ID сохраняет результат сверки. Если поменять местами только два разных прогноза с разницей выше допуска, сверка должна обнаружить расхождение.
3. Вызовите `compare` с новой анкетой и другой обратимой матрицей, затем с вырожденной. Для вырожденной можно взять копию учебной матрицы, в которой последний столбец равен сумме первых двух. Запишите ранг, расхождение прогнозов, R² и вывод о гарантии.
4. Проверьте решение о выдаче на копии `train_target.csv` с добавленным `age`, сохранив имя файла. В этой пробе выдачу нужно остановить.
5. Проверьте порядок округления на контрольных числах. Подставьте оценки в копию своего расчёта и запишите оба результата. Для сравнения R² возьмите `0.81234561` и `0.81234563`. С допуском `1e-9` ответ `False`, хотя оба числа округляются до `0.8123`. Для потери качества возьмите `0.371253` и `0.333649`. Округление разности даёт `0.0376`, округление оценок до вычитания даёт `0.0377`.

Карточки ниже дают обратную связь по отдельным приёмам. Готовность блокнота и файлов отметьте в панели [«Готовность проекта»](#project-review) после самопроверки.

### Отзыв коллеги

По желанию попросите коллегу повторить локальный запуск с другой матрицей и анкетой и сверить письмо.

## Идея и обоснование

В демонстрации модель получает таблицу X @ P и целевой столбец `spend_k`. P — квадратная матрица 4 × 4. Порядок признаков и seed опубликованы, чтобы коллега мог повторить опыт. Целевой столбец по-прежнему содержит годовые траты. Ниже проверим, как замена признаков влияет на прогноз и какие сведения остаются в таблице.

::: figure hide-flow
Схема проекта: что остаётся у «Зерна» и что входит в демонстрацию. R² посчитан на тестовой части с ключом `default_rng(42)` из шага 3 — на открытых и на спрятанных данных он одинаковый.
:::

Почему линейная регрессия не пострадает. Обучение на X находит веса w, при которых ошибка прогнозов X @ w минимальна. На спрятанных данных модель ищет веса w' для прогнозов (X @ P) @ w' = X @ (P @ w'). Любой прогноз, доступный одной модели, доступен и другой: если на X лучший вектор весов — w, на X @ P можно взять w' = P⁻¹ @ w и получить ровно X @ w. И наоборот. Поэтому на обучающей выборке совпадают и минимальная ошибка, и оптимальные прогнозы.

Обратимая P сохраняет набор достижимых прогнозов для любой исходной таблицы и любой цели. Для конкретной таблицы достаточно, чтобы новые столбцы позволяли построить те же линейные комбинации, что и прежние (со свободным членом учитываем и столбец единиц). Например, у таблицы из метров и сантиметров можно удалить сантиметры без потери обучающих прогнозов для любого ответа. Если же два признака независимы и цель равна второму, его удаление может увеличить ошибку.

Для новой строки явный перенос весов сохраняет прогноз. Если обе модели обучают независимо, полный столбцовый ранг расширенной обучающей матрицы гарантирует единственность весов и одинаковые прогнозы на любых новых строках.

::: quiz
Почему для проекта выбирают обратимую квадратную P, если нужна гарантия сохранения обучающих прогнозов для **любой исходной таблицы и любой цели**?

- [x] Такая P сохраняет все направления исходных признаков
  > Для конкретной таблицы удаление копии столбца сохраняет набор прогнозов при любой цели. Для произвольной таблицы сохранность всех направлений гарантирует обратимая P.
- [ ] Такая P сохраняет расстояния между строками таблицы
  > Даже умножение каждого признака на два меняет расстояния. Преобразование при этом обратимо.
- [ ] Такая P сохраняет порядок значений в каждом столбце
  > Смешивание признаков может поменять порядок. Прежние направления всё ещё можно восстановить.
- [ ] Такая P сохраняет единицы измерения каждого признака
  > Перевод дохода из тысяч рублей в рубли обратим, а его единицы меняются.
:::

## Разберём вместе: формула на игрушке

Две колонки, четыре строки, ответ подобран точно: y = x₁ + 2x₂.

| x₁ | x₂ | y |
|---|---|---|
| 1 | 2 | 5 |
| 2 | 1 | 4 |
| 3 | 4 | 11 |
| 4 | 3 | 10 |

Веса на открытых данных: **w = [1, 2]**.

Ключ P = [[1, 1], [0, 1]]. Новые признаки: f₁ = x₁ (первый столбец P: 1, 0), f₂ = x₁ + x₂ (второй столбец: 1, 1). Строки превращаются в [1, 3], [2, 3], [3, 7], [4, 7].

Обратная: P⁻¹ = [[1, −1], [0, 1]] (проверьте: P @ P⁻¹ = I). По формуле w' = P⁻¹ @ w = [1 · 1 − 1 · 2, 0 · 1 + 1 · 2] = **[−1, 2]**.

Проверим подстановкой: −1 · f₁ + 2 · f₂ = −x₁ + 2x₁ + 2x₂ = x₁ + 2x₂. Ровно тот же прогноз. Первая строка: −1 · 1 + 2 · 3 = 5 ✓.

```python
import numpy as np
X = np.array([[1, 2], [2, 1], [3, 4], [4, 3.]])
y = np.array([5, 4, 11, 10.])
P = np.array([[1, 1], [0, 1.]])
def ols(A, y):                                       # нормальное уравнение без свободного члена
    return np.linalg.solve(A.T @ A, A.T @ y)

print(ols(X, y).round(6) + 0.0)                      # [1. 2.]
print(ols(X @ P, y).round(6) + 0.0)                  # [-1. 2.]
print(np.linalg.inv(P) @ [1, 2])                     # [-1. 2.]
```

Что получилось: веса изменились до неузнаваемости — у первого признака даже знак другой, — а прогнозы те же. Веса теперь относятся к смесям признаков. Совпадение прогнозов показывает, что преобразование сохранило информацию для модели.

::: figure key-toy
Игрушка из разбора: таблица после умножения на P другая, веса другие (у первого даже знак сменился), а все четыре прогноза совпадают с прогнозами на открытых данных.
:::

::: note
При переносе весов сохраняем прежний свободный член: умножение на P смешивает признаки без сдвига. Если вы добавляете столбец единиц вручную, оставьте его отдельным от преобразования признаков.
:::

::: deep То же через нормальное уравнение
Для тех, кто хочет формулу. Подставим X @ P в нормальное уравнение из урока «Как обучается линейная регрессия»:

w' = ((XP)ᵀ XP)⁻¹ (XP)ᵀ y = (Pᵀ XᵀX P)⁻¹ Pᵀ Xᵀ y = P⁻¹ (XᵀX)⁻¹ (Pᵀ)⁻¹ Pᵀ Xᵀ y = P⁻¹ (XᵀX)⁻¹ Xᵀ y = P⁻¹ w.

Здесь два новых правила, оба легко проверить в numpy на случайных матрицах через `np.allclose`:

- (XP)ᵀ = PᵀXᵀ — транспонирование произведения меняет порядок множителей.
- (Pᵀ XᵀX P)⁻¹ = P⁻¹ (XᵀX)⁻¹ (Pᵀ)⁻¹ — обратная произведения: обращаем каждый множитель и тоже меняем порядок. Для этого все три должны быть обратимы.

Дальше (Pᵀ)⁻¹ Pᵀ = I сокращается, остаётся P⁻¹ · (XᵀX)⁻¹ Xᵀ y, а это P⁻¹ · w.
:::

## После проекта

### Проверка от коллеги

Владелец программы принёс новую анкету. Сначала проверьте расчёт на бумаге, затем сверяйте работу моделей. Для трёх коротких проверок хватит одной записки.

1. В учебной формуле базовый прогноз равен 4 тыс. ₽ в год. Веса в порядке `gender, age, income_k, family_size` равны `[1.5, 0.2, 0.1, 2]`. Новая анкета пришла в порядке `gender, income_k, age, family_size` со значениями `[1, 90, 30, 2]`. Какие числа вы передадите в расчёт? Покажите вручную прогноз до и после перестановки, затем результат со старыми весами на новом порядке.
2. Коллега поменял порядок столбцов в вашем проекте матрицей `P = np.eye(4)[:, [0, 2, 1, 3]]`. Сначала запишите допустимую погрешность, затем вызовите свой код с этой матрицей и новой анкетой. Сверьте обе модели на тестовых участниках по ключам. Запишите наибольшую разницу и два прогноза для новой анкеты. Зафиксируйте вывод до следующей проверки.
3. В другом опыте три обучающие строки равны `(1, 2), (2, 4), (3, 6)`, ответы — `2, 4, 6`. Для второго обучения первый столбец умножили на два. Обучите две модели `sklearn.linear_model.LinearRegression()` с настройками по умолчанию. Сравните результаты на парах `(4, 8)` и `(4, 10)`, подав каждой модели данные в её единицах. Объясните, что можно утверждать о переносе уже известных весов и о двух независимых обучениях.

<details>
<summary>Открыть изменения после первой записки</summary>

Коллега вернулся с двумя изменениями. Сначала проверьте каждое отдельно.

- Вместо перестановки он предлагает `P = np.diag([1., 1., 0., 1.])` для признаков в исходном порядке. Повторите сравнение на тех же ID и на двух новых анкетах. У обеих пол закодирован единицей, возраст 30 лет, в семье 2 человека. Доходы составляют 90 и 110 тыс. ₽ в месяц. Сохранилась ли гарантия для любых весов? Приведите пример, когда даже при такой матрице прогноз может совпасть.
- После проверки первой версии демонстрации коллега прислал новую опись. Имена трёх файлов, число строк и две таблицы обучения не изменились. В `test_features.csv` заголовок теперь `z1,z2,z3,z4,member_id`. Заказчик согласовал только четыре смеси вымышленных признаков. В письме руководителю укажите, разрешите ли вы передачу, что следует изменить и как проверить результат перед повторным решением.

</details>

<details>
<summary>Сверить записку после второй попытки</summary>

В новой анкете доход идёт перед возрастом. После перестановки веса идут в порядке `[1.5, 0.1, 0.2, 2]`. Сумма 4 + 1,5 + 9 + 6 + 4 даёт 24,5 тыс. ₽. Со старыми весами на новом порядке получилось бы 30,5 тыс. ₽. Это проверка придуманной формулы. У моделей, обученных по CSV, будут свои числа.

В опыте с зависимыми столбцами обе модели предсказывают 8 для пары (4, 8). Для пары (4, 10) при стандартных настройках sklearn получаются 9,6 и 9. Удвоение первого столбца обратимо. При переносе уже известных весов достаточно разделить первый вес на два. При двух независимых обучениях алгоритм выбирает одно из многих решений в каждой системе координат. За пределами прежней зависимости их ответы могут различаться.

Когда обнулили доход, две анкеты с разными доходами стали одинаковыми для второй модели. Прогноз, который зависел от дохода, восстановить в общем случае нельзя. Совпадение возможно, например если исходный вес дохода равен нулю, а остальные признаки вместе со свободным членом независимы.

Список файлов совпал, но в содержимом есть несогласованный идентификатор. Остановите передачу, пересоберите таблицу из разрешённых столбцов, проверьте сами значения, заголовки и порядок строк во всём комплекте.

</details>

<details>
<summary>Открыть разбор после собственного расчёта и письма</summary>

**Пример письма руководителю отдела данных**

> На 1 250 тестовых анкетах обе линейные модели дали R² = 0,3713. По каждому ID прогнозы совпали в пределах `1e-8` тыс. ₽. Для женщины 34 лет с доходом 95 тыс. ₽ в месяц и семьёй из трёх человек обе модели предсказали 21,27 тыс. ₽ годовых трат.
>
> Когда последний столбец матрицы заменили суммой первых двух, ранг стал равен 3. После повторного обучения второй модели R² снизился до 0,3336. При потере направления гарантия сохранения прогноза для произвольных весов исчезает. Для сравнения, у дерева глубины 5 на том же разбиении R² составил 0,3200 на исходных признаках и 0,1491 на смесях.
>
> Для учебного показа допустимы три согласованных CSV с синтетическими строками. Если в таблицу расходов добавился возраст, отложим выдачу до исправления и повторной проверки. При опубликованных алгоритме и seed ключ воспроизводим. Даже без них ключ можно определить по четырём линейно независимым исходным строкам и их преобразованным парам. Повтор одной пары дополнительных независимых уравнений не даёт. Для работы с реальными анкетами владелец отдельно согласует поля, место обучения и доступ.

</details>

## task: look | Шаг 1. Осмотр | base

Сохраните число анкет `n`, среднюю трату `mean_spend` (1 знак) и `same_profile` — сколько анкет полностью повторяют признаки (пол, возраст, доход, семья) какой-то предыдущей анкеты (`duplicated` по четырём столбцам). В `max_income` — наибольший доход.

### starter
```python
import pandas as pd
f = pd.read_csv("family_members.csv")
cols = ["gender", "age", "income_k", "family_size"]

```

### check
```python
import pandas as _pd
f0 = _pd.read_csv('family_members.csv'); c0 = ['gender', 'age', 'income_k', 'family_size']
assert need('n') == len(f0), f'n = {need("n")}.'
assert close(need('mean_spend'), round(f0['spend_k'].mean(), 1)), f'mean_spend = {need("mean_spend")}.'
assert need('same_profile') == int(f0.duplicated(subset=c0).sum()), f'same_profile = {need("same_profile")}, а нужно {int(f0.duplicated(subset=c0).sum())}: f.duplicated(subset=cols).sum().'
assert need('max_income') == f0['income_k'].max(), f'max_income = {need("max_income")}.'
```

### hint
`n = len(f)`, `mean_spend = round(f["spend_k"].mean(), 1)`, `max_income = f["income_k"].max()`.

### hint
`f.duplicated(subset=cols).sum()` — повторы только по указанным столбцам. Первое появление профиля не считается, только повторные.

### solution
```python
import pandas as pd
f = pd.read_csv("family_members.csv")
cols = ["gender", "age", "income_k", "family_size"]
n = len(f)
mean_spend = round(f["spend_k"].mean(), 1)
same_profile = int(f.duplicated(subset=cols).sum())
max_income = f["income_k"].max()
```

### explain
Почти 450 анкет совпадают по всем четырём признакам с другими — это разные люди с одинаковыми ответами (например, двое 35-летних с доходом 90 тыс. и семьёй из трёх). Дубликатами в смысле ошибок данных они не являются, удалять их не нужно.

## task: baseline | Шаг 2. Эталонное качество | base

Обучите `LinearRegression` на исходных признаках и сохраните R² на тесте `r2_base` (4 знака) и модель `model`.

### starter
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score

f = pd.read_csv("family_members.csv")
X = f[["gender", "age", "income_k", "family_size"]].values
y = f["spend_k"].values
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)

```

### check
```python
import pandas as _pd
from sklearn.model_selection import train_test_split as _tts
from sklearn.linear_model import LinearRegression as _LR
from sklearn.metrics import r2_score as _r2
f0 = _pd.read_csv('family_members.csv')
a, b, c, d = _tts(f0[['gender', 'age', 'income_k', 'family_size']].values, f0['spend_k'].values, test_size=0.25, random_state=42)
import numpy as _np
_ref = _LR().fit(a, c)
_model = need("model")
assert callable(getattr(_model, "predict", None)), "Сохраните в model обученную линейную регрессию."
_rows = _np.vstack([b, [[0, 51, 142, 2], [1, 25, 64, 4]]])
try:
    _pred = _np.asarray(_model.predict(_rows))
except Exception:
    raise AssertionError("Вызовите fit на обучающих строках и проверьте model.predict на четырёх признаках.")
assert _pred.shape == (len(_rows),) and _np.allclose(_pred, _ref.predict(_rows), rtol=1e-8, atol=1e-8), "Проверьте разбиение, порядок полей и прогнозы сохранённой модели."
w = round(_r2(d, _pred[:len(b)]), 4)
assert close(need('r2_base'), w), f'r2_base = {need("r2_base")}, а нужно {w}.'
```

### hint
Обучайте только на `X_train, y_train`, качество меряйте на `X_test`.

### hint
`model = LinearRegression().fit(X_train, y_train)`, затем `r2_score(y_test, model.predict(X_test))`.

### solution
```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score

f = pd.read_csv("family_members.csv")
X = f[["gender", "age", "income_k", "family_size"]].values
y = f["spend_k"].values
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)

model = LinearRegression().fit(X_train, y_train)
r2_base = round(r2_score(y_test, model.predict(X_test)), 4)
```

### explain
R² около 0.37: траты зависят не только от анкеты. Для проекта важно не само число, а то, что после «пряток» оно должно остаться ровно таким же.

## task: key | Шаг 3. Ключ | base

Создайте ключ `P = np.random.default_rng(42).normal(size=(4, 4))`. Сохраните его ранг `rank`, `invertible` (`True`, если ранг 4) и число обусловленности `cond = np.linalg.cond(P)` (1 знак). Спрячьте все признаки `hidden = X @ P` и проверьте восстановление: `restore_ok` — `True`, если `hidden @ np.linalg.inv(P)` совпадает с `X` (`np.allclose`).

### starter
```python
import numpy as np
import pandas as pd
f = pd.read_csv("family_members.csv")
X = f[["gender", "age", "income_k", "family_size"]].values

```

### check
```python
import numpy as _np, pandas as _pd
P0 = _np.random.default_rng(42).normal(size=(4, 4))
assert _np.allclose(need('P'), P0), 'P = np.random.default_rng(42).normal(size=(4, 4)) — создайте генератор и сразу вызовите normal.'
assert need('rank') == 4 and need('invertible') == True, f'rank = {need("rank")}, invertible = {need("invertible")}.'
assert close(need('cond'), round(_np.linalg.cond(P0), 1), 0.11), f'cond = {need("cond")}.'
X0 = _pd.read_csv('family_members.csv')[['gender', 'age', 'income_k', 'family_size']].values
assert _np.allclose(need('hidden'), X0 @ P0), 'hidden = X @ P.'
assert need('restore_ok') == True, 'restore_ok должно быть True.'
```

### hint
Ранг — `np.linalg.matrix_rank(P)`, обратная — `np.linalg.inv(P)`.

### hint
`invertible = rank == 4`, `cond = round(np.linalg.cond(P), 1)`, `restore_ok = bool(np.allclose(hidden @ np.linalg.inv(P), X))`.

### solution
```python
import numpy as np
import pandas as pd
f = pd.read_csv("family_members.csv")
X = f[["gender", "age", "income_k", "family_size"]].values

P = np.random.default_rng(42).normal(size=(4, 4))
rank = int(np.linalg.matrix_rank(P))
invertible = rank == 4
cond = round(np.linalg.cond(P), 1)
hidden = X @ P
restore_ok = bool(np.allclose(hidden @ np.linalg.inv(P), X))
```

### explain
**Число обусловленности** показывает, во сколько раз матрица может усилить ошибки округления при обращении. У нашего ключа около 27; фактическое восстановление проходит проверку `allclose`. На учебных данных с известными seed и схемой признаков преобразование не обеспечивает конфиденциальность. Для передачи анкет нужна согласованная с владельцем данных процедура; этот эксперимент не даёт разрешения передавать персональные строки. Даже формально обратимая матрица с очень большим числом обусловленности может давать заметную численную ошибку. Если такой ключ попался, просто сгенерируйте другой.

## task: hidden-quality | Шаг 4. Качество на спрятанных данных | base

Напишите функцию `quality_equal(base, hidden, tol=1e-9)`: она возвращает True, если абсолютная разность двух исходных оценок не превышает tol. Не округляйте оценки внутри функции; она должна работать в обоих порядках аргументов и с другим tol. Затем сохраните `hidden_model` — действительно обученную модель на преобразованных признаках. Она понадобится для прогноза по тестовым строкам и новой анкете.

Обучите `LinearRegression` на `X_train @ P` и проверьте на `X_test @ P`. Сначала сравните две **исходные** оценки R² до округления. Используйте `r2_base` из заготовки и исходный R² спрятанной модели. Сохраните результат вызова `quality_equal` в `same`. Затем округлите оценку для преобразованных данных до четырёх знаков и запишите её в `r2_hidden` для отчёта.

### starter
```python
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score

f = pd.read_csv("family_members.csv")
X = f[["gender", "age", "income_k", "family_size"]].values
y = f["spend_k"].values
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
r2_base = r2_score(y_test, LinearRegression().fit(X_train, y_train).predict(X_test))
P = np.random.default_rng(42).normal(size=(4, 4))


def quality_equal(base, hidden, tol=1e-9):
    ...

```

### check
```python
import numpy as _np, pandas as _pd
from sklearn.model_selection import train_test_split as _tts
from sklearn.linear_model import LinearRegression as _LR
from sklearn.metrics import r2_score as _r2
f0 = _pd.read_csv('family_members.csv')
a, b, c, d = _tts(f0[['gender', 'age', 'income_k', 'family_size']].values, f0['spend_k'].values, test_size=0.25, random_state=42)
P0 = _np.random.default_rng(42).normal(size=(4, 4))
w = _r2(d, _LR().fit(a @ P0, c).predict(b @ P0))
assert close(need('r2_hidden'), round(w, 4)), f'r2_hidden = {need("r2_hidden")}, а нужно {round(w, 4)}. Тестовые признаки тоже надо умножить на P.'
assert need('same') == True, 'same должно быть True: R² совпадают до 1e-9.'
_model = need('hidden_model')
_prediction = _np.asarray(_model.predict(b @ P0))
assert _prediction.shape == d.shape and _np.allclose(_prediction, _LR().fit(a @ P0,c).predict(b @ P0)), 'Нужны реальные прогнозы обученной hidden_model на преобразованном тесте.'
assert close(need('r2_hidden'), round(_r2(d,_prediction),4)), 'r2_hidden пересчитывается из переданной модели.'
_new = _np.array([[0,22,50,1],[1,65,120,4]])
assert _np.allclose(_model.predict(_new @ P0), _LR().fit(a @ P0,c).predict(_new @ P0)), 'На новых строках hidden_model не соответствует обучению с данным ключом.'


_equal=need('quality_equal')
_pairs=[(0.,0.,True),(0.,1e-9,True),(0.,_np.nextafter(1e-9,_np.inf),False),(.81234561,.8123456103,True),(.81234561,.81234563,False),(.81234499,.81234501,False)]
for _a,_b,_expected in _pairs:
    assert bool(_equal(_a,_b)) is _expected and bool(_equal(_b,_a)) is _expected, 'quality_equal сравнивает исходную абсолютную разность с включённой границей tol; не округляйте R².'
for _a,_b,_tol,_expected in [(0.,5e-10,1e-12,False),(.2,.2000001,1e-5,True),(1.,1.,0.,True)]:
    assert bool(_equal(_a,_b,_tol)) is _expected and bool(_equal(_b,_a,tol=_tol)) is _expected, 'quality_equal должна использовать переданный tol, в том числе по имени.'

_changed = rerun_with(r2_base=float(w) + 1e-7)
assert _changed.get('same') == False, 'С другой исходной r2_base разность превысила допуск. Передайте в quality_equal оценку из заготовки и оценку второй модели до округления.'
```

### hint
Важно умножить на P и обучающие, и тестовые признаки — подрядчик получает всё в спрятанном виде.

### hint
В quality_equal верните `bool(abs(hidden - base) <= tol)`. Для `same` передайте `r2_base` и неокруглённый R² спрятанной модели, а не `r2_hidden`: `abs(r2 - r2_base) <= 1e-9`, где `r2` — результат `r2_score` до `round`.

### solution
```python
def quality_equal(base, hidden, tol=1e-9):
    return bool(abs(hidden - base) <= tol)

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score

f = pd.read_csv("family_members.csv")
X = f[["gender", "age", "income_k", "family_size"]].values
y = f["spend_k"].values
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
r2_base = r2_score(y_test, LinearRegression().fit(X_train, y_train).predict(X_test))
P = np.random.default_rng(42).normal(size=(4, 4))

hidden_model = LinearRegression().fit(X_train @ P, y_train)
r2_full = r2_score(y_test, hidden_model.predict(X_test @ P))
same = quality_equal(r2_base, r2_full)
r2_hidden = round(r2_full, 4)
```

### explain
Обе оценки R² равны 0,3713 после округления. Две исходные оценки укладываются в допуск `1e-9`. Карточка проверяет функцию на разных парах и повторяет сравнение с чуть изменённой исходной оценкой. Совпадение прогнозов проверяется отдельно по каждой анкете.

## task: weights | Шаг 5. Веса и прогнозы | plus

Сохраните две обученные модели `m1` и `m2` для исходных и преобразованных признаков. Вычислите максимальное абсолютное отклонение их прогнозов `max_diff` по тем же строкам; оно конечное и неотрицательное.

Проверьте обоснование на числах. Сохраните `w` (веса модели на исходных данных), `w_hidden` (веса модели на спрятанных), `match` — `True`, если `w_hidden` совпадает с `np.linalg.inv(P) @ w`, и `max_diff` — наибольшую разницу прогнозов двух моделей на тестовых гостях.

### starter
```python
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression

f = pd.read_csv("family_members.csv")
X = f[["gender", "age", "income_k", "family_size"]].values
y = f["spend_k"].values
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
P = np.random.default_rng(42).normal(size=(4, 4))

```

### check
```python
import numpy as _np, pandas as _pd
from sklearn.model_selection import train_test_split as _tts
from sklearn.linear_model import LinearRegression as _LR
f0 = _pd.read_csv('family_members.csv')
a, b, c, d = _tts(f0[['gender', 'age', 'income_k', 'family_size']].values, f0['spend_k'].values, test_size=0.25, random_state=42)
P0 = _np.random.default_rng(42).normal(size=(4, 4))
m1 = _LR().fit(a, c); m2 = _LR().fit(a @ P0, c)
assert _np.allclose(need('w'), m1.coef_) and _np.allclose(need('w_hidden'), m2.coef_, atol=1e-6), 'w и w_hidden — coef_ двух моделей.'
assert need('match') == True, 'match должно быть True.'
assert need('max_diff') < 1e-6, f'max_diff = {need("max_diff")}.'
_open = need('m1'); _hidden = need('m2')
for _new in (b, _np.array([[0,22,50,1],[1,65,120,4]])):
    assert _np.allclose(_open.predict(_new), m1.predict(_new)), 'm1: неверные прогнозы исходной модели.'
    assert _np.allclose(_hidden.predict(_new @ P0), m2.predict(_new @ P0)), 'm2: неверные прогнозы спрятанной модели.'
_diff = float(_np.max(_np.abs(_open.predict(b)-_hidden.predict(b @ P0))))
assert 0 <= need('max_diff') and close(need('max_diff'), _diff,1e-9), f'max_diff — максимальное абсолютное отклонение {_diff}, оно не бывает отрицательным.'

```

### hint
Две модели: `m1` на `X_train`, `m2` на `X_train @ P`. Веса — `coef_`.

### hint
`match = np.allclose(w_hidden, np.linalg.inv(P) @ w, atol=1e-6)`. Прогнозы `m2` — на `X_test @ P`.

### solution
```python
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression

f = pd.read_csv("family_members.csv")
X = f[["gender", "age", "income_k", "family_size"]].values
y = f["spend_k"].values
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
P = np.random.default_rng(42).normal(size=(4, 4))

m1 = LinearRegression().fit(X_train, y_train)
m2 = LinearRegression().fit(X_train @ P, y_train)
w, w_hidden = m1.coef_, m2.coef_
match = bool(np.allclose(w_hidden, np.linalg.inv(P) @ w, atol=1e-6))
max_diff = np.abs(m1.predict(X_test) - m2.predict(X_test @ P)).max()
```

### explain
Совпадают не только R², но и прогноз для каждого гостя — до миллиардных долей. Подрядчик может обучить и отдать нам модель на спрятанных признаках, а мы будем применять её к новым анкетам, сначала умножив их на тот же ключ P.

## task: new-member | Шаг 5 б. Новая анкета | base

Подрядчик вернул модель, обученную на спрятанных данных (`m_hidden` в заготовке). Пришла новая анкета: женщина, 34 года, доход 95 тыс., семья из 3 человек. Сохраните `pred_open` — прогноз открытой модели `m_open` для этой анкеты, `pred_hidden` — прогноз `m_hidden`, если анкету умножить на тот же ключ `P`, и `pred_wrong` — прогноз `m_hidden`, если по ошибке взять новый ключ `np.random.default_rng(43).normal(size=(4, 4))` (все — 2 знака).

### starter
```python
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression

f = pd.read_csv("family_members.csv")
X = f[["gender", "age", "income_k", "family_size"]].values
y = f["spend_k"].values
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
P = np.random.default_rng(42).normal(size=(4, 4))
m_open = LinearRegression().fit(X_train, y_train)
m_hidden = LinearRegression().fit(X_train @ P, y_train)

```

### check
```python
import numpy as _np, pandas as _pd
from sklearn.model_selection import train_test_split as _tts
from sklearn.linear_model import LinearRegression as _LR
f0 = _pd.read_csv('family_members.csv')
a, b, c, d = _tts(f0[['gender', 'age', 'income_k', 'family_size']].values, f0['spend_k'].values, test_size=0.25, random_state=42)
P0 = _np.random.default_rng(42).normal(size=(4, 4)); W = _np.random.default_rng(43).normal(size=(4, 4))
new = _np.array([[1, 34, 95, 3]])
m1 = _LR().fit(a, c); m2 = _LR().fit(a @ P0, c)
po = round(float(m1.predict(new)[0]), 2); ph = round(float(m2.predict(new @ P0)[0]), 2); pw = round(float(m2.predict(new @ W)[0]), 2)
assert close(need('pred_open'), po), f'pred_open = {need("pred_open")}, а нужно {po}.'
assert close(need('pred_hidden'), ph), f'pred_hidden = {need("pred_hidden")}, а нужно {ph}. Анкету надо умножить на P.'
assert close(need('pred_wrong'), pw), f'pred_wrong = {need("pred_wrong")}, а нужно {pw}. Округлите прогноз до двух знаков.'
```

### hint
Анкета — двумерный массив из одной строки в порядке признаков: `new = np.array([[1, 34, 95, 3]])`. `predict` возвращает массив — берите `[0]`.

### hint
`m_hidden.predict(new @ P)[0]` — правильный путь; с чужим ключом — `new @ np.random.default_rng(43).normal(size=(4, 4))`.

### solution
```python
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression

f = pd.read_csv("family_members.csv")
X = f[["gender", "age", "income_k", "family_size"]].values
y = f["spend_k"].values
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
P = np.random.default_rng(42).normal(size=(4, 4))
m_open = LinearRegression().fit(X_train, y_train)
m_hidden = LinearRegression().fit(X_train @ P, y_train)

new = np.array([[1, 34, 95, 3]])
pred_open = round(float(m_open.predict(new)[0]), 2)
pred_hidden = round(float(m_hidden.predict(new @ P)[0]), 2)
wrong = np.random.default_rng(43).normal(size=(4, 4))
pred_wrong = round(float(m_hidden.predict(new @ wrong)[0]), 2)
```

### explain
С правильным ключом прогноз 21.27 тыс. ₽ — ровно как у открытой модели. С чужим ключом — −2144 тыс. ₽: отрицательные траты, явная бессмыслица. Здесь ошибку видно сразу, но с другим seed она могла бы дать правдоподобное и неверное число. Поэтому ключ хранят вместе с моделью как часть релиза, а не генерируют заново.

## task: bad-key | Шаг 6. Плохой ключ | plus

В копии `P` замените последний столбец на сумму первых двух (`bad[:, 3] = bad[:, 0] + bad[:, 1]`). Сохраните ранг `bad_rank`. Обучите регрессию на `X_train @ bad` и посчитайте R² на `X_test @ bad`. Возьмите исходный `r2_base` из заготовки. Вычтите из него исходный R² этой модели и округлите разность до четырёх знаков в `loss`. Оценку новой модели округлите отдельно до четырёх знаков в `r2_bad`.

### starter
```python
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score

f = pd.read_csv("family_members.csv")
X = f[["gender", "age", "income_k", "family_size"]].values
y = f["spend_k"].values
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
r2_base = r2_score(y_test, LinearRegression().fit(X_train, y_train).predict(X_test))
P = np.random.default_rng(42).normal(size=(4, 4))

```

### check
```python
import numpy as _np, pandas as _pd
from sklearn.model_selection import train_test_split as _tts
from sklearn.linear_model import LinearRegression as _LR
from sklearn.metrics import r2_score as _r2
f0 = _pd.read_csv('family_members.csv')
a, b, c, d = _tts(f0[['gender', 'age', 'income_k', 'family_size']].values, f0['spend_k'].values, test_size=0.25, random_state=42)
P0 = _np.random.default_rng(42).normal(size=(4, 4)); B = P0.copy(); B[:, 3] = B[:, 0] + B[:, 1]
base = _r2(d, _LR().fit(a, c).predict(b)); rb = _r2(d, _LR().fit(a @ B, c).predict(b @ B))
assert need('bad_rank') == 3, f'bad_rank = {need("bad_rank")}, должен быть 3.'
assert close(need('r2_bad'), round(rb, 4)), f'r2_bad = {need("r2_bad")}, а нужно {round(rb, 4)}.'
assert close(need('loss'), round(base - rb, 4)), f'loss = {need("loss")}.'
_base_changed = 0.37137
_changed = rerun_with(r2_base=_base_changed)
assert close(_changed.get('loss'), round(_base_changed - rb, 4)), 'Проверьте расчёт с другой r2_base. Возьмите r2_base из заготовки, вычтите исходный R² второй модели и округлите разность.'
```

### hint
`bad = P.copy()` — без `copy` вы испортите и исходный ключ.

### hint
`bad[:, 3]` — весь последний столбец. Ранг — `np.linalg.matrix_rank(bad)`; модель обучайте на `X_train @ bad`, проверяйте на `X_test @ bad`.

### solution
```python
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score

f = pd.read_csv("family_members.csv")
X = f[["gender", "age", "income_k", "family_size"]].values
y = f["spend_k"].values
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
r2_base = r2_score(y_test, LinearRegression().fit(X_train, y_train).predict(X_test))
P = np.random.default_rng(42).normal(size=(4, 4))

bad = P.copy()
bad[:, 3] = bad[:, 0] + bad[:, 1]
bad_rank = int(np.linalg.matrix_rank(bad))
r2_bad_full = r2_score(y_test, LinearRegression().fit(X_train @ bad, y_train).predict(X_test @ bad))
loss = round(r2_base - r2_bad_full, 4)
r2_bad = round(r2_bad_full, 4)
```

### explain
Четвёртый столбец повторяет сумму первых двух, поэтому в смесях осталось три независимых направления. R² упал с 0,3713 до 0,3336. Если бы выпал доход целиком, R² на тех же данных составил бы около 0,19. При удалении копии столбца достижимые прогнозы и лучшая ошибка могут сохраниться. Карточка повторяет расчёт с изменённой эталонной оценкой, чтобы проверить порядок округления.

## task: tree-hidden | Шаг 6 б. А если подрядчик выберет дерево | plus

Ниже, в итоге для руководителя, будет сказано, что для деревьев гарантии нет. Проверьте это заранее: обучите `DecisionTreeRegressor(max_depth=d, random_state=0)` для глубин 3, 5 и 8 на открытых и на спрятанных (`@ P`) признаках и посчитайте R² на тесте. Сохраните DataFrame `trees` (индекс — глубина, столбцы `open` и `hidden`, 4 знака), `best_open` — лучший R² дерева на открытых данных и `best_hidden` — на спрятанных.

### starter
```python
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeRegressor
from sklearn.metrics import r2_score

f = pd.read_csv("family_members.csv")
X = f[["gender", "age", "income_k", "family_size"]].values
y = f["spend_k"].values
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
P = np.random.default_rng(42).normal(size=(4, 4))

```

### check
```python
import numpy as _np, pandas as _pd
from sklearn.model_selection import train_test_split as _tts
from sklearn.tree import DecisionTreeRegressor as _T
from sklearn.metrics import r2_score as _r2
f0 = _pd.read_csv('family_members.csv')
a, b, c, d = _tts(f0[['gender', 'age', 'income_k', 'family_size']].values, f0['spend_k'].values, test_size=0.25, random_state=42)
P0 = _np.random.default_rng(42).normal(size=(4, 4))
t = need('trees', _pd.DataFrame)
assert sorted(int(i) for i in t.index) == [3, 5, 8], f'Индекс trees: {list(t.index)}, нужны глубины 3, 5, 8.'
bo, bh = [], []
for dep in [3, 5, 8]:
    o = round(_r2(d, _T(max_depth=dep, random_state=0).fit(a, c).predict(b)), 4)
    h = round(_r2(d, _T(max_depth=dep, random_state=0).fit(a @ P0, c).predict(b @ P0)), 4)
    bo.append(o); bh.append(h)
    assert close(t.loc[dep, 'open'], o, 0.0002) and close(t.loc[dep, 'hidden'], h, 0.0002), f'глубина {dep}: {t.loc[dep, "open"]}, {t.loc[dep, "hidden"]}, а нужно {o}, {h}.'
assert close(need('best_open'), max(bo), 0.0002) and close(need('best_hidden'), max(bh), 0.0002), f'best_open, best_hidden = {need("best_open")}, {need("best_hidden")}.'
```

### hint
Цикл по `[3, 5, 8]`, в нём два дерева: одно на `X_train`, другое на `X_train @ P`; прогнозы — на `X_test` и `X_test @ P` соответственно.

### hint
`trees = pd.DataFrame(rows).T`, где `rows[dep] = {"open": ..., "hidden": ...}`; `best_open = trees["open"].max()`.

### solution
```python
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeRegressor
from sklearn.metrics import r2_score

f = pd.read_csv("family_members.csv")
X = f[["gender", "age", "income_k", "family_size"]].values
y = f["spend_k"].values
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
P = np.random.default_rng(42).normal(size=(4, 4))

rows = {}
for dep in [3, 5, 8]:
    t_open = DecisionTreeRegressor(max_depth=dep, random_state=0).fit(X_train, y_train)
    t_hid = DecisionTreeRegressor(max_depth=dep, random_state=0).fit(X_train @ P, y_train)
    rows[dep] = {"open": round(r2_score(y_test, t_open.predict(X_test)), 4),
                 "hidden": round(r2_score(y_test, t_hid.predict(X_test @ P)), 4)}
trees = pd.DataFrame(rows).T
best_open = trees["open"].max()
best_hidden = trees["hidden"].max()
```

### explain
На этой тестовой части наибольший R² среди трёх глубин составил 0.3200 на исходных анкетах (глубина 5) и 0.1609 на смесях (глубина 3). У дерева меняются доступные разбиения по отдельным признакам. Таблица показывает чувствительность к преобразованию для заданных глубин и ключа. Если нужно выбрать глубину для эксплуатации, сравните кандидатов на валидации внутри train и один раз оцените выбранную модель на отдельном тесте.

## task: attack | Шаг 7. Проверка комплекта перед передачей | star

Вы собираете демонстрацию на синтетических анкетах. В комплекте для подрядчика согласованы три файла: `train_features.csv`, `train_target.csv` и `test_features.csv`. Исходные анкеты, идентификаторы, матрица преобразования и ответы теста остаются у владельца данных. Сравните фактический список файлов с согласованным.

Напишите функцию `check_package(actual, allowed)`. На входе два списка относительных имён файлов. Верните пару списков: сначала недостающие имена, затем лишние. Отсортируйте каждый список по алфавиту. Повтор имени считайте один раз. Имена сравнивайте целиком, включая подпапку. Разрешённый перечень может измениться. Два пустых результата означают, что состав совпал с договорённостью. Содержимое файлов в этом задании не проверяется.

### starter
```python
allowed = ["train_features.csv", "train_target.csv", "test_features.csv"]
actual = ["train_features.csv", "train_target.csv", "internal/member_id.csv"]

def check_package(actual, allowed):
    ...

print(check_package(actual, allowed))
```

### check
```python
_validate = need("check_package")
assert callable(_validate), "Сохраните функцию check_package(actual, allowed)."
for _actual, _allowed, _missing, _extra in [
    (["train_features.csv", "train_target.csv", "internal/member_id.csv"],
     ["train_features.csv", "train_target.csv", "test_features.csv"], ["test_features.csv"], ["internal/member_id.csv"]),
    (["test.csv", "train.csv", "train.csv"], ["train.csv", "test.csv"], [], []),
    (["internal/train.csv", "raw.csv", "z.csv"], ["x.csv", "train.csv"], ["train.csv", "x.csv"], ["internal/train.csv", "raw.csv", "z.csv"]),
    (["train.csv", "test.csv"], ["train.csv"], [], ["test.csv"]),
    ([], ["g.txt", "a.txt", "e.txt", "b.txt", "f.txt", "c.txt", "d.txt"],
     ["a.txt", "b.txt", "c.txt", "d.txt", "e.txt", "f.txt", "g.txt"], []),
    (["y/2", "x/4", "y/1", "x/2", "y/3", "x/3", "x/1"], [],
     [], ["x/1", "x/2", "x/3", "x/4", "y/1", "y/2", "y/3"]),
    ([], [], [], []),
]:
    _result = _validate(_actual, _allowed)
    assert isinstance(_result, (tuple, list)) and len(_result) == 2, "Верните сначала список недостающих имён, затем список лишних."
    assert _result[0] == _missing and _result[1] == _extra, "Сверьте полные имена с переданным allowed, уберите повторы и отсортируйте каждый список."
```

### hint
Для двух множеств имён разность `allowed_set - actual_set` покажет, каких файлов не хватает. Чтобы найти лишние, поменяйте множества местами.

### solution
```python
def check_package(actual, allowed):
    received = set(actual)
    agreed = set(allowed)
    return sorted(agreed - received), sorted(received - agreed)
```

### explain
В стартовом примере не хватает тестовых признаков, зато в пакет попал внутренний файл идентификаторов. До передачи исправьте обе ошибки. Затем проверьте схему и содержимое таблиц. Совпадение имён файлов и сохранение качества модели сами по себе не дают разрешения на передачу реальных анкет.
