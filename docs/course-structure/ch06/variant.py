"""Вторая история из проверки 25 ноября. Вывод только в новую папку."""
import csv
from pathlib import Path
from random import Random
import sys


def make_variant(data):
    src = Path(__file__).resolve().parents[3] / 'site/data'
    data.mkdir(parents=True, exist_ok=False)
    rng = Random(6872)
    for name in ('guests_churn.csv', 'guests_current.csv', 'guests_churn_dates.csv'):
        with (src / name).open(encoding='utf-8', newline='') as f:
            records = list(csv.DictReader(f))
        if name == 'guests_churn.csv':
            for row in records:
                probability = (.05 + .43 * (int(row['complaints']) > 0)
                               + .21 * (int(row['days_since_last']) > 36)
                               + .13 * (int(row['visits_90d']) < 3))
                left = rng.random() < probability
                row['churned'] = int(left)
                row['card_blocked'] = int(rng.random() < (.84 if left else .012))
        if name != 'guests_churn_dates.csv':
            rng.shuffle(records)
        with (data / name).open('w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=records[0])
            writer.writeheader()
            writer.writerows(records)


if __name__ == '__main__':
    make_variant(Path(sys.argv[1]))
