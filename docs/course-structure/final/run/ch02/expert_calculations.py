"""Независимые запросы к исходным CSV и копии SQLite в памяти. Запуск из корня."""
import json
from pathlib import Path
import sqlite3

import duckdb

data = Path('site/data').resolve()
db = duckdb.connect()
for table, filename in [('orders', 'orders_3m'), ('shops', 'shops'), ('menu', 'menu')]:
    db.read_csv(str(data / f'{filename}.csv')).create_view(table)

def report(label, query):
    print(label, json.dumps(db.sql(query).fetchall(), default=str, ensure_ascii=False))

report('Ключи / границы / пропуски', """
    SELECT count(*), count(distinct order_id), min(datetime), max(datetime),
           count(*)-count(client_id), count(distinct client_id),
           count(*) filter (where shop_id is null or drink is null or amount is null)
      FROM orders""")

for label, amount in [('исходные', 'amount'),
                      ('ноябрь // 2', 'case when month(datetime)=11 then amount // 2 else amount end')]:
    print(label)
    db.execute(f"""CREATE OR REPLACE TEMP VIEW f AS
       SELECT o.* EXCLUDE(amount), {amount} AS amount, s.city, s.seats, m.category,
              m.cost_s * CASE size WHEN 'S' THEN 1 WHEN 'M' THEN 1.25 WHEN 'L' THEN 1.5 END * qty AS cost
       FROM orders o LEFT JOIN shops s USING(shop_id) LEFT JOIN menu m USING(drink)""")
    report('H1 и H3', """SELECT month(datetime), count(*), sum(amount), avg(amount),
             sum(case when drink='Сезонный' then amount else 0 end) / sum(amount)*100 FROM f GROUP BY 1 ORDER BY 1""")
    report('H2 точки', """SELECT shop_id, seats, sum(amount), sum(amount)/seats
             FROM f GROUP BY 1,2 ORDER BY 3 DESC""")
    report('Города с продажами', """WITH sites AS (SELECT city,shop_id,seats,sum(amount) AS r
             FROM f GROUP BY 1,2,3) SELECT city,sum(r),sum(seats),sum(r)/sum(seats)
             FROM sites GROUP BY 1 ORDER BY 2 DESC""")
    report('H4', 'SELECT client_id IS NOT NULL, count(*), avg(amount) FROM f GROUP BY 1 ORDER BY 1')
    report('H5', 'SELECT isodow(datetime), hour(datetime), count(*) FROM f GROUP BY 1,2 ORDER BY 3 DESC LIMIT 3')
    report('H6', 'SELECT category, sum(amount), sum(cost), 100*(1-sum(cost)/sum(amount)) FROM f GROUP BY 1 ORDER BY 1')

source = sqlite3.connect(f'file:{data / "zerno.db"}?mode=ro', uri=True)
con = sqlite3.connect(':memory:')
source.backup(con)
source.close()
sql = """SELECT count(*), count(distinct o.order_id), count(distinct o.guest_id), sum(i.qty*i.price)
         FROM orders o JOIN order_items i USING(order_id)"""
print('SQLite', sqlite3.sqlite_version, con.execute(sql).fetchone())
print('SQLite города', con.execute("""SELECT s.city, count(distinct o.order_id), sum(i.qty*i.price)
               FROM shops s JOIN orders o USING(shop_id) JOIN order_items i USING(order_id)
               GROUP BY 1 ORDER BY 3 DESC""").fetchall())
con.execute("""INSERT INTO order_items SELECT order_id,item_id,1,300 FROM order_items LIMIT 1""")
print('SQLite + 1 позиция', con.execute(sql).fetchone())
con.close()
