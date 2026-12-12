"""Числа, схема и охват главы 2 без pandas и авторских решений."""
import csv
import json
from collections import Counter
from pathlib import Path
import re
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / 'site' / 'data'
CONTENT = ROOT / 'content'


def records(file):
    with file.open(newline='', encoding='utf-8') as stream:
        return list(csv.reader(stream))


def load_csv(db, table, filename, numeric=()):
    names, *rows = records(DATA / filename)
    types = ['REAL' if name in numeric else 'TEXT' for name in names]
    schema = ', '.join(f'"{name}" {kind}' for name, kind in zip(names, types))
    db.execute(f'CREATE TABLE {table} ({schema})')
    placeholders = ', '.join('?' for _ in names)
    db.executemany(f'INSERT INTO {table} VALUES ({placeholders})', (tuple(x or None for x in row) for row in rows))


def show(db, label, query):
    print(label, json.dumps(db.execute(query).fetchall(), ensure_ascii=False))


with sqlite3.connect(':memory:') as autumn:
    load_csv(autumn, 'orders', 'orders_3m.csv', ['qty', 'amount'])
    load_csv(autumn, 'menu', 'menu.csv', ['cost_s', 'price_s'])
    load_csv(autumn, 'shops', 'shops.csv', ['seats'])
    autumn.execute('''CREATE VIEW sale AS
        SELECT o.*, s.city, s.seats, m.category, m.cost_s,
          o.qty * m.cost_s * CASE o.size WHEN 'M' THEN 1.25 WHEN 'L' THEN 1.5 ELSE 1 END AS cost
        FROM orders o LEFT JOIN shops s USING (shop_id) LEFT JOIN menu m USING (drink)''')
    show(autumn, 'period, orders, unique orders, missing cards, cups, rubles', '''SELECT MIN(datetime), MAX(datetime),
        COUNT(*), COUNT(DISTINCT order_id), COUNT(*) - COUNT(client_id), SUM(qty), SUM(amount) FROM orders''')
    show(autumn, 'shop keys/rows and menu keys/rows', '''SELECT (SELECT COUNT(DISTINCT shop_id) FROM shops),
        (SELECT COUNT(*) FROM shops), (SELECT COUNT(DISTINCT drink) FROM menu), (SELECT COUNT(*) FROM menu)''')
    show(autumn, 'join before/after, missing shop/menu and missing amounts', '''SELECT (SELECT COUNT(*) FROM orders),
        COUNT(*), (SELECT SUM(amount) FROM orders), SUM(amount), COUNT(*) - COUNT(city),
        COUNT(*) - COUNT(category), COUNT(*) - COUNT(amount) FROM sale''')
    show(autumn, 'H1 monthly totals, orders, check, active cards', '''SELECT substr(datetime, 1, 7), SUM(amount),
        COUNT(*), ROUND(AVG(amount), 1), COUNT(DISTINCT client_id) FROM sale GROUP BY 1 ORDER BY 1''')
    show(autumn, 'H2 revenue (rubles), seats, rubles/seat', '''SELECT s.shop_id, COALESCE(SUM(o.amount), 0), s.seats,
        ROUND(COALESCE(SUM(o.amount), 0) / s.seats, 0) FROM shops s LEFT JOIN orders o USING (shop_id)
        GROUP BY s.shop_id ORDER BY 2 DESC''')
    show(autumn, 'H3 November seasonal item revenue share', '''SELECT ROUND(100 *
        SUM(CASE WHEN drink = 'Сезонный' THEN amount ELSE 0 END) / SUM(amount), 1)
        FROM sale WHERE substr(datetime, 1, 7) = '2026-11' ''')
    show(autumn, 'H4 check with and without card', 'SELECT client_id IS NOT NULL, COUNT(*), AVG(amount) FROM sale GROUP BY 1')
    show(autumn, 'H5 three highest network day/hour cells (Sun=0)', '''SELECT strftime('%w', datetime),
        strftime('%H', datetime), COUNT(*) FROM sale GROUP BY 1, 2 ORDER BY 3 DESC LIMIT 3''')
    show(autumn, 'H6 category revenue, cost, ratio of sums, average of ratios', '''SELECT category, SUM(amount),
        SUM(cost), 100 * (1-SUM(cost)/SUM(amount)), AVG(100 * (1-cost/amount)) FROM sale GROUP BY category''')
    show(autumn, 'delivery amounts and fractions', '''SELECT shop_id, SUM(amount),
        SUM(amount) FILTER (WHERE channel = 'доставка'), SUM(amount) FILTER (WHERE channel = 'доставка') / SUM(amount)
        FROM sale GROUP BY shop_id ORDER BY 4''')
    show(autumn, 'October active cards, repeat cards, repeat percent', '''WITH n AS (
        SELECT client_id, COUNT(*) AS n FROM sale WHERE client_id IS NOT NULL
          AND datetime >= '2026-10-01' AND datetime < '2026-11-01' GROUP BY client_id)
        SELECT COUNT(*), SUM(n >= 2), ROUND(100.0 * AVG(n >= 2), 1) FROM n''')
    show(autumn, 'card and order weighted means', '''WITH guests AS (SELECT AVG(amount) AS m FROM sale
       WHERE client_id IS NOT NULL GROUP BY client_id) SELECT AVG(m), (SELECT AVG(amount) FROM sale WHERE client_id IS NOT NULL) FROM guests''')
    show(autumn, 'lifetime 60 complete days and 60 calendar dates', '''WITH visits AS (
       SELECT MIN(datetime) AS first, MAX(datetime) AS last FROM sale WHERE client_id IS NOT NULL GROUP BY client_id
       ) SELECT SUM(julianday(last) - julianday(first) >= 60), SUM(julianday(date(last)) - julianday(date(first)) >= 60) FROM visits''')
    events_file = DATA / 'app_events.csv'
    load_csv(autumn, 'events', events_file.name, ['ts'])
    show(autumn, 'app events rows, unique events, UTC bounds', '''SELECT COUNT(*), COUNT(DISTINCT event_id),
        datetime(MIN(ts) / 1000, 'unixepoch'), datetime(MAX(ts) / 1000, 'unixepoch') FROM events''')
    show(autumn, 'app orders before 10 local percent', '''SELECT ROUND(100 * AVG(CAST(strftime('%H', ts / 1000,
        'unixepoch', CASE WHEN substr(shop_id, 1, 3) = 'KZN' THEN '+3 hours' ELSE '+5 hours' END) AS INTEGER) < 10), 1)
        FROM events WHERE event = 'заказ' ''')
    load_csv(autumn, 'daily', 'daily_sales.csv', ['revenue_k'])
    show(autumn, 'daily rows, keys, shops, dates, missing revenue', '''SELECT COUNT(*),
        COUNT(DISTINCT shop_id || '|' || date), COUNT(DISTINCT shop_id), MIN(date), MAX(date),
        COUNT(*) - COUNT(revenue_k) FROM daily''')

with sqlite3.connect(f'{(DATA / "zerno.db").as_uri()}?mode=ro', uri=True) as db:
    for table in ('shops', 'menu', 'guests', 'promos', 'orders', 'order_items'):
        name = 'items' if table == 'order_items' else table
        keys, *csv_rows = records(DATA / f'zdb_{name}.csv')
        sql_rows = db.execute(f'SELECT {", ".join(keys)} FROM {table}').fetchall()
        assert Counter(map(tuple, csv_rows)) == Counter(tuple('' if x is None else str(x) for x in row) for row in sql_rows), table
        print(f'{table} identical in CSV and SQLite', len(sql_rows))
    show(db, 'SQL integrity, foreign keys', 'PRAGMA integrity_check')
    show(db, 'SQL foreign key errors', 'PRAGMA foreign_key_check')
    show(db, 'SQL orders, period, missing cards and promo', '''SELECT COUNT(*), COUNT(DISTINCT order_id),
        MIN(ordered_at), MAX(ordered_at), COUNT(*)-COUNT(guest_id), COUNT(*)-COUNT(promo_id) FROM orders''')
    show(db, 'SQL items, (order_id,item_id) pairs, covered orders, quantity, revenue', '''SELECT COUNT(*),
        COUNT(DISTINCT order_id || '|' || item_id), COUNT(DISTINCT order_id), SUM(qty), SUM(qty * price) FROM order_items''')
    show(db, 'SQL neither item nor guest deduped by physical row, selected monthly revenue', '''SELECT substr(o.ordered_at,1,7),
        COUNT(DISTINCT o.order_id), SUM(i.qty * i.price) FROM orders o JOIN order_items i USING (order_id) GROUP BY 1''')
    show(db, 'SQL cards registered but no orders by source', '''SELECT g.source, COUNT(*), SUM(NOT EXISTS (
        SELECT 1 FROM orders o WHERE o.guest_id = g.guest_id)) FROM guests g GROUP BY 1''')
    show(db, 'SQL unsold drinks', '''SELECT name FROM menu m WHERE NOT EXISTS (
        SELECT 1 FROM order_items i WHERE i.item_id = m.item_id)''')
    show(db, 'SQL early cohorts, all guests, returned in 0-30 days', '''WITH ranked AS (
        SELECT guest_id, date(ordered_at) AS day,
              ROW_NUMBER() OVER w AS rn, LEAD(date(ordered_at)) OVER w AS next_day
        FROM orders WHERE guest_id IS NOT NULL WINDOW w AS (PARTITION BY guest_id ORDER BY ordered_at, order_id))
        SELECT g.source, COUNT(*), SUM(julianday(r.next_day) - julianday(r.day) <= 30)
        FROM ranked r JOIN guests g USING (guest_id) WHERE rn = 1 AND day < '2026-08-01' GROUP BY 1''')
    show(db, 'SQL cohort source month 1 and 2', '''WITH f AS (
        SELECT o.guest_id, g.source, substr(MIN(o.ordered_at), 1, 7) AS cohort FROM orders o
        JOIN guests g USING (guest_id) GROUP BY guest_id), month AS (
        SELECT DISTINCT guest_id, source, CAST(substr(o.ordered_at, 6, 2) AS INT) - CAST(substr(cohort, 6, 2) AS INT) AS k
        FROM orders o JOIN f USING (guest_id) WHERE cohort <= '2026-06')
        SELECT source, COUNT(*) FILTER(WHERE k=0), ROUND(100.0 * COUNT(*) FILTER(WHERE k=1) / COUNT(*) FILTER(WHERE k=0), 1),
        ROUND(100.0 * COUNT(*) FILTER(WHERE k=2) / COUNT(*) FILTER(WHERE k=0), 1) FROM month GROUP BY source''')

if len(sys.argv) > 1:
    listing = (CONTENT / 'course.yaml').read_text(encoding='utf-8').split('  - id: ch02\n')[1].split('  - id: ch03\n')[0]
    lessons = re.findall(r'\{id: ([\w-]+), [^\n]*?minutes: (\d+),([^\n]*)}', listing)
    export = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    chapter = [entry for entry in export if entry['lesson'].startswith('ch02/')]
    test = (CONTENT / 'ch02/test.md').read_text(encoding='utf-8')
    quiz_lessons = re.findall(r'^::: quiz ([\w-]+)$', test, re.M)
    print('| Урок | Путь | Мин | Задачи | Примеры | Predict | Квизы |')
    print('|---|---|---:|---:|---:|---:|---:|')
    paths = Counter()
    for lesson, time, metadata in lessons:
        items = [entry for entry in chapter if entry['lesson'] == f'ch02/{lesson}']
        counts = Counter(entry['kind'] for entry in items)
        text = (CONTENT / f'ch02/{lesson}.md').read_text(encoding='utf-8')
        assert set(re.findall(r'^## task: ([\w-]+) \|', text, re.M)) == {it['id'] for it in items if it['kind'] == 'task'}
        core = 'core: true' in metadata
        paths['core' if core else 'deep'] += int(time)
        paths['core_test' if core else 'deep_test'] += quiz_lessons.count(lesson)
        print(f'| `{lesson}` | {"основной" if core else "углубление"} | {time} | {counts["task"]} | {counts["cell"]} | {counts["predict"]} | {len(re.findall(r"^::: quiz\b", text, re.M))} |')
    print('Totals', dict(Counter(entry['kind'] for entry in chapter)), dict(paths), len(quiz_lessons))
