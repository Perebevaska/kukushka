"""Воспроизведение учебных данных и независимый контроль при двух бюджетах."""
from collections import Counter
import csv
from fractions import Fraction
from io import StringIO
from pathlib import Path
import random
import sys

folder = Path(__file__).resolve().parent
data = folder.parents[2] / 'site/data'
rng = random.Random(812)
history = []
for group, offered, paid, controls, organic in [
        ('классика', 45, 30, 30, 19), ('проза', 60, 28, 25, 5), ('лекции', 30, 11, 20, 4)]:
    rows = [('offer', int(i < paid)) for i in range(offered)]
    rows += [('control', int(i < organic)) for i in range(controls)]
    rng.shuffle(rows)
    for arm, outcome in rows:
        history.append((f'P{len(history)+1:03}', group, arm, outcome))
rng.shuffle(history)
queue = []
for n, i in enumerate([8, 1, 16, 5, 6, 9, 3, 10, 4, 17, 15, 2, 13, 14, 11, 7, 18, 12]):
    segment = ('классика' if n < 5 else 'проза' if n < 10 else 'лекции')
    score = 96 - 3 * (n - int(n in (5, 12)))
    queue.append((f'L{i:02}', segment, score))
rng.shuffle(queue)
for name, header, rows in [
        ('audio_pilot', ['listener_id', 'segment', 'arm', 'paid'], history),
        ('audio_queue', ['listener_id', 'segment', 'score'], queue)]:
    target = data / (name + '.csv')
    out = StringIO()
    csv.writer(out, lineterminator='\n').writerows([header, *rows])
    if '--write' in sys.argv:
        target.write_text(out.getvalue())
    assert target.read_text() == out.getvalue()
    assert len({r[0] for r in rows}) == len(rows)

observations = Counter((s, arm) for _, s, arm, _ in history)
buyers = Counter((s, arm) for _, s, arm, y in history if y)
order = sorted(queue, key=lambda x: (-x[2], x[0]))
for limit in (12, 5):
    eligible = order[:limit]
    assert eligible[-1][2] == order[limit][2]
    selected = [i for i, _, _ in eligible]
    with_offer, without = (sum(Fraction(buyers[s, a], observations[s, a]) for _, s, _ in eligible)
                           for a in ('offer', 'control'))
    delta = (with_offer - without) * 900 - 100 * limit
    print(limit, selected, 'следующий', order[limit][0], 'покупки', with_offer, without,
          'расход', limit * 100, 'маржа', delta, 'запуск', delta > 0)
    if '--student' in sys.argv:
        name = 'transfer' if limit == 12 else 'transfer-next'
        lines = (folder / 'student' / (name + '.md')).read_text().splitlines()
        import re
        assert any(re.findall(r'L\d{2}', line) == selected for line in lines)
