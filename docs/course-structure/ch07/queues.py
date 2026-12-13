"""Две зафиксированные стратегии на одной исторической партии. Без --write только сверка."""
import csv
from io import StringIO
from pathlib import Path
from random import Random
import re
import sys

here = Path(__file__).parent
path = here.parents[2] / 'site/data/catering_shift.csv'
rng = Random(707)
ids = [f'S{i:02}' for i in range(1, 41)]
# Два разных порядка. Индексы по обе стороны каждой границы получают равный балл.
ranks = {}
for key in ('model', 'points'):
    order = rng.sample(ids, len(ids))
    for k in (8, 12):
        order[k-1:k+1] = sorted(order[k-1:k+1])
    ranks[key] = {lead: (i-1 if i in (8, 12) else i) for i, lead in enumerate(order)}
deals = set('S01 S02 S04 S12 S15 S16 S22 S27 S33 S40'.split())
rows = [{'lead_id': i, 'model': f'{.92-.02*ranks["model"][i]:.2f}',
         'points': 95-2*ranks['points'][i], 'converted': int(i in deals)} for i in ids]
rng.shuffle(rows)
out = StringIO()
writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator='\n')
writer.writeheader()
writer.writerows(rows)
if '--write' in sys.argv:
    path.write_text(out.getvalue())
if '--show' not in sys.argv:
    assert path.read_text() == out.getvalue()
assert len(set(x['lead_id'] for x in rows)) == len(rows) == 40
for k, name in [(12, 'transfer'), (8, 'transfer-next')]:
    for key in ('model', 'points'):
        order = sorted(rows, key=lambda x: (-float(x[key]), x['lead_id']))
        assert order[k-1][key] == order[k][key]
        chosen = [r['lead_id'] for r in order[:k]]
        n = len(deals.intersection(chosen))
        print(k, key, chosen, 'следующий', order[k]['lead_id'], 'договоры', n, 'из', len(deals))
        if '--student' in sys.argv:
            text = (here / 'student' / (name + '.md')).read_text()
            assert any(re.findall(r'S\d{2}', line) == chosen for line in text.splitlines())
