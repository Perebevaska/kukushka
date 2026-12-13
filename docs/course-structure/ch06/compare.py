"""Независимый пересчёт способов отбора. Тест только для названной заранее модели."""
from pathlib import Path
import argparse

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import KFold, train_test_split
from sklearn.tree import DecisionTreeClassifier


repo = Path(__file__).resolve().parents[3]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--data', type=Path, default=repo / 'site/data')
parser.add_argument('--chosen', help='tree1..tree10, forest или logit из плана ученика')
parser.add_argument('--csv', type=Path, help='Сверить файл выбранной модели или давности')
parser.add_argument('--rule', action='store_true', help='Если по плану в пилот идёт давность')
args = parser.parse_args()
g = pd.read_csv(args.data / 'guests_churn.csv', index_col='guest_id')
y = g.churned
dev, holdout = train_test_split(g.index, stratify=y, test_size=.25, random_state=42)
assert len(dev) == 1800 and len(holdout) == 600 and not set(dev).intersection(holdout)
features = g.drop(columns=['churned', 'card_blocked']).fillna({'avg_check': 0})
models = {f'tree{i}': DecisionTreeClassifier(max_depth=i, random_state=0) for i in range(1,11)}
models.update(forest=RandomForestClassifier(n_estimators=100, min_samples_leaf=3, random_state=0),
              logit=LogisticRegression(max_iter=2000))


def encode(ids, raw):
    train = pd.get_dummies(features.loc[ids], dtype=int)
    other = pd.get_dummies(raw, dtype=int).reindex(columns=train.columns, fill_value=0)
    return train, other


def pick(ids, scores):
    pairs = sorted(zip(scores, ids), key=lambda x: (-x[0], x[1]))
    return [guest for _, guest in pairs[:len(ids)//10]]


scores = {name: [] for name in [*models, 'days']}
for train, valid in KFold(5, shuffle=True, random_state=42).split(dev):
    a, b = dev[train], dev[valid]
    x, z = encode(a, features.loc[b])
    for name, model in models.items():
        p = model.fit(x, y.loc[a]).predict_proba(z)[:, 1]
        scores[name].append(int(y.loc[pick(b, p)].sum()))
    scores['days'].append(int(y.loc[pick(b, z.days_since_last)].sum()))

for name, hits in scores.items():
    print(name, hits, sum(hits))
if args.chosen:
    # Правило из student/plan.md зафиксировано до обучения.
    preference = [f'tree{i}' for i in range(1, 11)] + ['logit', 'forest']
    assert args.chosen == max(preference, key=lambda n: sum(scores[n]))
    x, test = encode(dev, features.loc[holdout])
    winner = models[args.chosen].fit(x, y.loc[dev])
    risky = pick(holdout, winner.predict_proba(test)[:, 1])
    recent = pick(holdout, test.days_since_last)
    print('Тест', args.chosen, y.loc[risky].sum(), 'давность', y.loc[recent].sum())
    assert args.rule == (y.loc[risky].sum() - y.loc[recent].sum() < 3)
    if args.csv:
        fresh = pd.read_csv(args.data / 'guests_current.csv', index_col='guest_id')
        assert set(fresh.snapshot_date) == {'2026-12-01'} and not set(fresh.index).intersection(g.index)
        _, new = encode(dev, fresh.drop(columns='snapshot_date').fillna({'avg_check': 0}))
        priority = new.days_since_last if args.rule else winner.predict_proba(new)[:, 1]
        expected = pick(new.index, priority)
        submitted = pd.read_csv(args.csv)
        assert submitted.columns.tolist() == ['guest_id']
        assert expected == submitted.guest_id.tolist()
        print('Совпал порядок всех ID', len(expected))
