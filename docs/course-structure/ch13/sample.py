"""Подготовить учебные партии в новом каталоге. Ученик получает файлы по очереди."""
from pathlib import Path
import sys
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline

out = Path(sys.argv[1])
out.mkdir(exist_ok=False)
data = Path('site/data')
archive = pd.read_csv(data / 'reviews_text.csv')
new = pd.read_csv(data / 'reviews_new.csv')
gold = pd.read_csv(data / 'reviews_new_gold.csv')
low = (archive.rating <= 3).astype(int)
x, _, y, _ = train_test_split(archive.text, low, random_state=42, test_size=.25, stratify=low)
pipe = make_pipeline(TfidfVectorizer(), LogisticRegression(max_iter=1000)).fit(x, y)
# Подбираем учебный пример, где при смене единицы счёта меняется решение.
candidates = new.drop_duplicates('text').copy()
candidates['p'] = pipe.predict_proba(candidates.text)[:, 1]
positives = iter(candidates.loc[candidates.p > .8, 'text'])
others = iter(candidates.loc[candidates.p < .2, 'text'])
brief = []
for name, week, count, repeat in [('Мост', 0, 2, 1), ('Мост', 1, 8, 7),
                                   ('Сквер', 0, 2, 1), ('Сквер', 1, 6, 1)]:
    texts = [next(positives)] * repeat + [next(positives) for _ in range(count - repeat)]
    texts.extend(next(others) for _ in range(12 - count))
    for k, text in enumerate(texts):
        date = pd.Timestamp('2026-11-02') + pd.Timedelta(days=week * 7 + k % 7)
        brief.append((f'B-{len(brief)+1:03d}', date, name, text))
pd.DataFrame(brief, columns=new.columns).sample(frac=1, random_state=47).to_csv(out / 'brief.csv', index=False)
# Новые ключи и даты. Тексты и исходные метки берём парами из учебного потока.
joined = new.merge(gold, on='review_id', validate='one_to_one')
pool = joined.sample(frac=1, random_state=122).drop_duplicates('text')
pools = {k: iter(sub.index) for k, sub in pool.groupby('complaint')}
period = []
for shop, plan in [('Север', [(60, 16), (60, 20), (60, 18)]),
                   ('Парк', [(60, 12), (60, 13), (60, 49)]),
                   ('Река', [(60, 8), (2, 2), (60, 7)])]:
    for k, (size, total) in enumerate(plan):
        for i in range(size):
            row = joined.loc[next(pools[int(i < total)])].to_dict()
            row.update(shop_id=shop, review_id=f'M-{len(period)+1:04d}',
                       date=pd.Timestamp('2026-11-09') + pd.Timedelta(days=7*k + i % 7))
            period.append(row)
extra = pd.DataFrame(period)
extra[new.columns].sample(frac=1, random_state=14).to_csv(out / 'period.csv', index=False)
extra[gold.columns].sample(frac=.4, random_state=332).to_csv(out / 'sample.csv', index=False)
gold.sample(frac=1, random_state=19).to_csv(out / 'reviews_new_gold.csv', index=False)
