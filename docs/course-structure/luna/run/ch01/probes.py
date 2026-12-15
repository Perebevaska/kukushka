import json, pathlib, sys, tempfile, shutil
sys.path.insert(0, str(pathlib.Path('site/assets').resolve()))
import harness

TASKS = json.loads(pathlib.Path('build/tasks.json').read_text())

def task(id):
    lesson = {'markup': 'ch01/11-comprehensions', 'report': 'ch01/14-project'}.get(id)
    return next(t for t in TASKS if t.get('lesson','').startswith('ch01/') and t.get('id') == id and t.get('kind') == 'task' and (lesson is None or t.get('lesson') == lesson))

def run(label, code, id):
    t = task(id)
    old = pathlib.Path.cwd()
    with tempfile.TemporaryDirectory(prefix='ch01-probe-') as tmp:
        work = pathlib.Path(tmp)
        for name in t.get('files', []):
            shutil.copy2(old / 'site/data' / name, work / name)
        import os
        os.chdir(work)
        try:
            result = harness.run(code, check=t['check'], setup=t.get('setup'))
        finally:
            os.chdir(old)
    passed = bool(result['check'] and result['check']['passed'])
    expected = label.startswith(('alternate', 'альтернатива', 'полное решение проекта', 'дополнительная'))
    assert passed == expected, (label, id, result)
    print(f'{label} [{id}]: ok={result["ok"]} passed={result["check"] and result["check"]["passed"]} msg={result["check"] and result["check"]["msg"]}')

# Expected before execution: valid alternates pass, plausible mistakes fail.
run('alternate median via statistics.median', 'import statistics\nrevenue = [41200, 38900, 45100, 39800, 52300, 61700, 58400, 47600]\nmedian = statistics.median(revenue)', 'median')
run('mistake median integer floor', 'revenue = [41200, 38900, 45100, 39800, 52300, 61700, 58400, 47600]\ns = sorted(revenue)\nmedian = (s[3] + s[4]) // 2', 'median')
run('alternate loader handles missing amount', 'import csv, datetime as dt\ndef load_orders(path):\n    rows=[]\n    with open(path, encoding="utf-8", newline="") as f:\n        for r in csv.DictReader(f):\n            try: r["amount"]=int(r["amount"])\n            except (ValueError,TypeError): continue\n            r["date"]=dt.date.fromisoformat(r["date"]); rows.append(r)\n    return rows\norders=load_orders("orders.csv")\navg_check=round(sum(r["amount"] for r in orders)/len(orders))', 'loader')
run('mistake loader substitutes missing as zero', 'import csv, datetime as dt\ndef load_orders(path):\n    rows=[]\n    with open(path, encoding="utf-8", newline="") as f:\n        for r in csv.DictReader(f):\n            try: r["amount"]=int(r["amount"])\n            except (ValueError,TypeError): r["amount"]=0\n            r["date"]=dt.date.fromisoformat(r["date"]); rows.append(r)\n    return rows\norders=load_orders("orders.csv")\navg_check=round(sum(r["amount"] for r in orders)/len(orders))', 'loader')


def solution(id): return task(id)['solution']
def pair(id, alt, bad):
    assert bad != alt and bad != solution(id), id
    run('альтернатива', alt, id)
    run('ошибка', bad, id)

pair('two-conditions',
'''cities = ["Пермь", "Казань", "Пермь", "Тюмень", "Пермь", "Казань", "Пермь"]
amounts = [850, 920, 430, 610, 1200, 300, 505]
perm_big = sum(a for c, a in zip(cities, amounts) if c == "Пермь" and a > 500)''',
'''cities = ["Пермь", "Казань", "Пермь", "Тюмень", "Пермь", "Казань", "Пермь"]
amounts = [850, 920, 430, 610, 1200, 300, 505]
perm_big = sum(a for c, a in zip(cities, amounts) if c == "Пермь" and a >= 500)''')
pair('count-by',
'''from collections import Counter
def count_by(items): return dict(Counter(items))
orders = ["Латте", "Раф", "Латте", "Капучино", "Латте"]
order_cities = ["Пермь", "Казань", "Пермь"]
drinks = count_by(orders)
cities = count_by(order_cities)''',
'''def count_by(items):
    counts = {}
    for x in sorted(set(items)): counts[x] = items.count(x) + 1
    return counts
orders = ["Латте", "Раф", "Латте", "Капучино", "Латте"]
order_cities = ["Пермь", "Казань", "Пермь"]
drinks = count_by(orders)
cities = count_by(order_cities)''')
pair('parse', solution('parse'),
'''def parse_line(line):
    city, cups, price = line.split(";")
    return [city, cups, int(price)]
text = "Пермь;412;205\\nКазань;538;198\\n\\nТюмень;297;214\\n"
total = 0
for line in text.split("\\n"):
    if line.strip():
        city, cups, price = parse_line(line)
        total += int(cups) * price''')
pair('tidy', solution('tidy'),
'''def avg_check(revenue, orders):
    if orders == 0: return 0
    return round(revenue / orders, ndigits=2)
result = avg_check(84530, 260)
print(result)''')
pair('markup', solution('markup'),
'''prices = [210, 190, 260, 150]
new_prices = [int(p * 1.1) for p in prices]''')
# Перестановка строк и ошибочная сортировка по возрастанию частоты.
rep = solution('report')
alt = rep.replace('return "\\n".join(lines)', 'return "\\n".join(reversed(lines))')
bad = rep.replace('(-pair[1], pair[0])', '(pair[1], pair[0])')
pair('report', alt, bad)
# file: run solution and a real altered variant changing conflict accounting. Harness check also verifies saved report and journal.
file_solution = solution('file')
run('полное решение проекта', file_solution, 'file')
file_bad = file_solution.replace('n_dupes += 1', 'n_dupes += 0')
assert file_bad != file_solution
run('не считает повторы', file_bad, 'file')

# Дополнение координатора. Четыре исходных пары использовали эталон.
for key,old,new in [
    ('parse','[city, int(cups), int(price)]','[city, *map(int, (cups, price))]'),
    ('tidy','return round(revenue / orders, ndigits=2)','return round(\n        revenue\n        / orders, ndigits=2,\n    )'),
    ('markup','round(p * 1.1)','round(p * 110 / 100)'),
    ('file','csv.DictReader(source)','csv.DictReader(source, restval="")'),
]:
    code=solution(key)
    assert old in code
    run('дополнительная альтернатива',code.replace(old,new),key)
