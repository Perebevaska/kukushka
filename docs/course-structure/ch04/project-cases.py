import json
import sys
from pathlib import Path
import pandas as pd

base = Path(sys.argv[1])
tasks = {item['id']: item for item in json.loads(base.read_text()) if item['lesson'] == 'ch04/09-project'}
raw = pd.read_csv('site/data/deliveries.csv')
cases = []

def add(task, name, expected=True, suffix='', fixture=None, code=None):
    cases.append(dict(task='09-project/' + task, name=name, expected=expected,
                      code=(tasks[task]['solution'] if code is None else code) + '\n' + suffix,
                      fixture=fixture or {}))

for key in tasks:
    add(key, 'reference')
old = {item['id']: item for item in json.loads(Path('docs/course-structure/ch04/before-export.json').read_text()) if item['lesson'] == 'ch04/09-project'}
for key in ('weekly', 'factors', 'own'):
    add(key, 'old-reference', code=old[key]['solution'])
add('factors', 'reversed-order-and-axis', suffix='''ax.clear()
bars = ax.bar(t.index[::-1], t.values[::-1])
for patch, value in zip(bars, t.values[::-1]):
    ax.text(patch.get_x() + patch.get_width() / 2, value, f'{value:.1f} %', ha='center')
ax.invert_xaxis()''')
add('factors', 'swap-category-labels', False, 'ax.set_xticks(ax.get_xticks(), [x.get_text() for x in ax.get_xticklabels()][::-1])')
add('factors', 'wrong-annotation', False, 'ax.texts[0].set_text("100.0")')
add('factors', 'swap-annotations', False, 'a, b = [label.get_text() for label in ax.texts[:2]]\nax.texts[0].set_text(b)\nax.texts[1].set_text(a)')
add('weekly', 'explicit-correct-translated-legend', suffix='''ax.clear()
ax.plot(weeks.index, weeks['late_pct'])
ax.plot(weeks.index, weeks['snow_pct'])
ax.legend(['доля опозданий', 'доля доставок в снег'])''')
add('weekly', 'reversed-series-with-own-labels', suffix='''ax.clear()
weeks.iloc[:, ::-1].plot(ax=ax, marker='o')''')
add('weekly', 'shift-dates-by-seven-days', False, 'ax.clear()\nweeks.set_axis(weeks.index + pd.Timedelta(days=7)).plot(ax=ax)')
add('weekly', 'swap-visible-legend', False, 'ax.legend(["Снег", "Опоздания"])')
date = raw['created'].str.slice(0, 10)
for name, start, end, missing, n in [('full-outer-weeks', '2026-09-07', '2026-09-20', None, 2), ('missing-midweek-date', '2026-09-07', '2026-09-20', '2026-09-10', 1), ('no-complete-week', '2026-10-07', '2026-10-07', None, 0)]:
    period = raw[date.between(start, end) & (date != missing)]
    add('weekly', name, suffix=f'assert len(weeks) == {n}', fixture={'deliveries.csv': period.to_csv(index=False)})
add('own', 'concise-observation', suffix='findings[0]["вывод"] = "56/301 и 385/1540. Срез по курьеру сохраняет знак."')
add('own', 'empty-observation', False, 'findings[0]["вывод"] = " "')
print(json.dumps(cases, ensure_ascii=False))
