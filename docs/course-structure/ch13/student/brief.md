# Куда направить управляющую

Начал бы со «Сквера» на неделе с 9 ноября. Там прирост с 2 до 6 сигналов сохраняется при подсчёте по разным текстам. По числу публикаций больший прирост у «Моста», где семь публикаций B-013–B-019 имеют один и тот же текст о бонусах. По ним стоит проверить журнал начислений и сопоставить ID с заказами, чтобы выяснить, сколько было разных случаев.

| Точка | Неделя | Все публикации | Разные тексты |
|---|---|---:|---:|
| Мост | 2026-11-02 | 2 из 12 (16,7%) | 2 из 12 (16,7%) |
| Мост | 2026-11-09 | 8 из 12 (66,7%) | 2 из 6 (33,3%) |
| Сквер | 2026-11-02 | 2 из 12 (16,7%) | 2 из 12 (16,7%) |
| Сквер | 2026-11-09 | 6 из 12 (50,0%) | 6 из 12 (50,0%) |

В «Сквере» B-042 от 14 ноября сообщает: «Были сегодня. Курьер вежливый, но ждали заказ 20 минут.» После сопоставления отзыва с заказом выясните по отметкам приготовления, выдачи и доставки, к какому отрезку относятся эти 20 минут. Для оценки изменения доли реальных жалоб нужна независимая разметка обеих недель, включая тексты без сигнала. Для доли заказов с задержкой также нужен знаменатель заказов.

На историческом тесте получились 34 расхождения со звёздами из 600 и 82 строки с точным совпадением текста с обучением. R-42026 имеет рейтинг 4, оценку модели 0,922 за рейтинг до трёх и сигнал 1. В тексте есть похвала скорости доставки и жалоба на кислое молоко, поэтому я бы предложил ручной разбор качества напитка. При группировке по точному тексту до разбиения пересечение стало нулевым, на 592 строках было 28 ошибок. Состав теста изменился, и сравнение двух долей ошибок само по себе не даёт оценку размера влияния повторов.

## Воспроизведение

Запустите код из корня репозитория. Передайте входной файл из условия первым аргументом. Результат сохранится как student/brief.csv.

```python
from pathlib import Path
import sys
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.pipeline import make_pipeline

out = Path("docs/course-structure/ch13/student")
history = pd.read_csv("site/data/reviews_text.csv")
y = history["rating"].le(3)
train, test = train_test_split(history, test_size=0.25, random_state=42, stratify=y)
model = make_pipeline(TfidfVectorizer(), LogisticRegression(max_iter=1000))
model.fit(train["text"], y.loc[train.index])
p = model.predict_proba(test["text"])[:, 1]
test = test.assign(prob=p, neg=p >= 0.5)
wrong = test["neg"].ne(y.loc[test.index])
print("Случайный тест", len(test), wrong.sum(), test["text"].isin(train["text"]).sum())
print(test.loc[wrong & test["review_id"].eq("R-42026")].to_string(index=False))
groups = history["text"]
gtrain, gtest = next(GroupShuffleSplit(test_size=0.25, random_state=42).split(history, y, groups))
group_model = make_pipeline(TfidfVectorizer(), LogisticRegression(max_iter=1000))
group_model.fit(history["text"].iloc[gtrain], y.iloc[gtrain])
gp = group_model.predict_proba(history["text"].iloc[gtest])[:, 1]
print("Групповой тест", len(gtest), ((gp >= 0.5) != y.iloc[gtest]).sum(),
      groups.iloc[gtest].isin(groups.iloc[gtrain]).sum())

brief = pd.read_csv(sys.argv[1], parse_dates=["date"])
brief["week"] = brief["date"] - pd.to_timedelta(brief["date"].dt.dayofweek, unit="D")
brief["neg"] = (model.predict_proba(brief["text"])[:, 1] >= 0.5).astype(int)
assert brief["review_id"].is_unique and len(brief) == 48
brief[["review_id", "neg"]].to_csv(out / "brief.csv", index=False)
keys = ["shop_id", "week"]
for rows in [brief, brief.drop_duplicates(keys + ["text"])]:
    print(rows.groupby(keys)["neg"].agg(["sum", "size", "mean"]))
```
