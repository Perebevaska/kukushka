"""Две фиксированные учебные очереди. Без --write только сверка файлов и расчёт."""
import csv
from io import StringIO
from pathlib import Path
from random import Random
import sys


def sample(seed, prefix):
    rng = Random(seed)
    rows = []
    for i in range(1, 101):
        days = rng.randint(0, 48)
        risk = round(.02 + .007 * days + .56 * rng.random() ** 3, 2)
        event = int(rng.random() < risk)
        row = dict(guest_id=f'{prefix}{i:03d}', days_since_last=days, risk=risk)
        if prefix == 'H':
            row['churned'] = event
        rows.append(row)
    rng.shuffle(rows)
    return rows


def queue(rows, key):
    return sorted(rows, key=lambda x: (-x[key], x['guest_id']))


folder = Path(__file__).resolve().parents[3] / 'site/data'
for tag, seed, prefix in [('history', 106, 'H'), ('current', 350, 'N')]:
    rows = sample(seed, prefix)
    output = StringIO()
    writer = csv.DictWriter(output, fieldnames=rows[0], lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    path = folder / f'churn_queue_{tag}.csv'
    if '--write' in sys.argv:
        path.write_text(output.getvalue(), encoding='utf-8')
    assert path.read_text(encoding='utf-8') == output.getvalue()
    assert len({r['guest_id'] for r in rows}) == 100
    print(tag, 'дольше 45 дней', sum(r['days_since_last'] > 45 for r in rows))
    for key in ('risk', 'days_since_last'):
        order = queue(rows, key)
        assert order[9][key] == order[10][key]
        chosen = order[:10]
        print(key, ', '.join(x['guest_id'] for x in chosen), 'за границей', order[10]['guest_id'])
        if prefix == 'H':
            print('Ушли', sum(x['churned'] for x in chosen))
