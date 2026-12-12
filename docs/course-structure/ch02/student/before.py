import csv
import sqlite3
import sys
from pathlib import Path


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def show_totals(db):
    for label, tables in (
        ("Продажи", "orders AS o"),
        ("Продажи и кофейни", "orders AS o LEFT JOIN shops AS s ON o.shop_id = s.shop_id"),
        (
            "Продажи, кофейни и меню",
            "orders AS o LEFT JOIN shops AS s ON o.shop_id = s.shop_id "
            "LEFT JOIN menu AS m ON o.drink = m.drink",
        ),
    ):
        rows, revenue = db.execute(f"SELECT COUNT(*), SUM(o.amount) FROM {tables}").fetchone()
        print(f"{label}: {rows} строк, {revenue} ₽")


source = Path(sys.argv[1])
orders = read_rows(source / "orders_3m.csv")
shops = read_rows(source / "shops.csv")
menu = read_rows(source / "menu.csv")

with sqlite3.connect(":memory:") as db:
    db.execute("CREATE TABLE orders (shop_id TEXT, drink TEXT, amount INTEGER)")
    db.execute("CREATE TABLE shops (shop_id TEXT)")
    db.execute("CREATE TABLE menu (drink TEXT)")
    db.executemany(
        "INSERT INTO orders VALUES (?, ?, ?)",
        ((row["shop_id"], row["drink"], int(row["amount"])) for row in orders),
    )
    db.executemany("INSERT INTO shops VALUES (?)", ((row["shop_id"],) for row in shops))
    db.executemany("INSERT INTO menu VALUES (?)", ((row["drink"],) for row in menu))

    for table, key in (("shops", "shop_id"), ("menu", "drink")):
        duplicates = db.execute(
            f"SELECT {key}, COUNT(*) FROM {table} GROUP BY {key} HAVING COUNT(*) > 1"
        ).fetchall()
        print(f"Повторяющиеся ключи в {table}: {duplicates}")
        unmatched = db.execute(
            f"SELECT COUNT(*) FROM orders AS o "
            f"LEFT JOIN {table} AS d ON o.{key} = d.{key} WHERE d.{key} IS NULL"
        ).fetchone()[0]
        print(f"Строк продаж без совпадения в {table}: {unmatched}")
    show_totals(db)

    shop_id = shops[0]["shop_id"]
    rows, revenue = db.execute(
        "SELECT COUNT(*), SUM(amount) FROM orders WHERE shop_id = ?", (shop_id,)
    ).fetchone()
    print(f"Продажи {shop_id}: {rows} строк, {revenue} ₽")
    print("После добавления в конец копии справочника первой записи")
    shops_with_repeat = [*shops, shops[0].copy()]
    db.execute("DELETE FROM shops")
    db.executemany(
        "INSERT INTO shops VALUES (?)",
        ((row["shop_id"],) for row in shops_with_repeat),
    )
    show_totals(db)
