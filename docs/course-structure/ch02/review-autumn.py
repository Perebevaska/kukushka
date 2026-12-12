"""Run with the transferred project's uv environment. See review.md."""
import csv
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import re
import shutil
from statistics import mean
from tempfile import TemporaryDirectory
import nbformat
from nbclient import NotebookClient

folder = Path(__file__).resolve().parent
project = folder / "student/autumn"
data = folder.parents[2] / "site/data"

def read(folder, name):
    with (folder / "data" / (name + ".csv")).open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def audit(folder):
    shutil.copytree(project, folder, ignore=shutil.ignore_patterns("data", ".venv", ".git"))
    (folder / "data").mkdir()
    for file in ("orders_3m.csv", "shops.csv", "menu.csv"):
        shutil.copyfile(data / file, folder / "data" / file)
    rows = read(folder, "orders_3m")
    if folder.name == "changed":
        for row in rows:
            if row["datetime"].startswith("2026-11"):
                row["amount"] = str(int(row["amount"]) // 2)
        with (folder / "data/orders_3m.csv").open("w", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
    def unique(name, key):
        data = read(folder, name)
        lookup = {row[key]:row for row in data}
        assert len(data) == len(lookup) and "" not in lookup
        return lookup
    shops = unique("shops", "shop_id")
    menu = unique("menu", "drink")
    assert len({r["order_id"] for r in rows}) == len(rows)
    revenue, orders, count, sales, costs, volume, hours = [Counter() for _ in range(7)]
    checks = {True: [], False: []}
    seasonal = 0
    for row in rows:
        shop = row["shop_id"]
        date = datetime.fromisoformat(row["datetime"])
        assert shop in shops and date.year == 2026
        drink = menu[row["drink"]]
        amount = int(row["amount"])
        orders[shop] += 1
        revenue[shop] += amount
        count[date.month] += 1
        sales[date.month] += amount
        checks[bool(row["client_id"])].append(amount)
        hours[date.weekday(),date.hour] += 1
        volume[drink["category"]] += amount
        costs[drink["category"]] += int(drink["cost_s"]) * int(row["qty"]) * {"S":4,"M":5,"L":6}[row["size"]] / 4
        if date.month == 11 and row["drink"] == "Сезонный":
            seasonal += amount
    by_code = {k: {"orders":orders[k],"revenue":revenue[k]} for k in sorted(orders)}
    seats = {k:int(shops[k]["seats"]) for k in orders}
    per_seat = {k:revenue[k] / seats[k] for k in orders}
    def leaders(column):
        return sorted(k for k in column if column[k] == max(column.values()))
    peak, size = hours.most_common(1)[0]
    assert len(leaders(hours)) == 1
    change = lambda x, y: (x/y - 1) * 100
    gap = change(mean(checks[True]), mean(checks[False]))
    margins = {k:(1-costs[k]/v)*100 for k,v in volume.items()}
    difference = margins["не кофе"] - margins["кофе"]
    rules = [sales[11] > sales[10] > sales[9], bool(set(leaders(seats)) & set(leaders(revenue))),
             None, gap >= 5, peak[0] >= 5 and peak[1] < 12, difference >= 3]
    verdicts = {f"H{i}":{True:"подтвердилась",False:"не подтвердилась",None:"нужен эксперимент"}[b]
                for i,b in enumerate(rules,1)}
    metrics = [change(sales[10], sales[9]), change(sales[11], sales[10]),
               change(count[11], count[10]), change(sales[11]/count[11], sales[10]/count[10]),
               seasonal, seasonal*100 / sales[11], mean(checks[True]), mean(checks[False]), gap,
               *peak, size, margins["кофе"], margins["не кофе"], difference]
    expected = [round(float(x),1) for x in metrics]
    print(folder.name, "orders", len(rows), "sales", sum(sales.values()), dict(sales))
    print("by code", by_code)
    print("seats, revenue, per seat", leaders(seats),max(seats.values()),leaders(revenue),max(revenue.values()),leaders(per_seat),round(max(per_seat.values())))
    print("growth Oct/Nov, Nov orders/check, seasonal ₽/%, card/no card/gap, day/hour/n, margins and gap",expected)
    print("Independent", verdicts)

    nb = nbformat.read(folder / "autumn.ipynb", as_version=4)
    for cell in nb.cells:
        if cell.cell_type == "code":
            cell.outputs = []
            cell.execution_count = None
    nb.cells.append(nbformat.v4.new_code_cell("""
import json
print(json.dumps([results["Вердикт"].to_dict(), [tab.to_dict("index") for tab in (sql_totals,after_shops,after_menu)],
    len(unmatched_shops), len(unmatched_drinks),
    [round(float(x),1) for x in [oct_growth, nov_vs_oct, nov_orders_growth, check_change, seasonal_revenue,
      seasonal_share, avg_card, avg_no_card, diff_pct, peak_day, peak_hour, peak_orders,
      margin["кофе"], margin["не кофе"], margin_gap]], sorted(max_seats), sorted(max_revenue),leader,
      int(by_shop.loc[leader, 'per_seat'])], default=float))
"""))
    NotebookClient(nb, timeout=90, kernel_name="python3").execute(cwd=str(folder))
    result = json.loads(nb.cells.pop().outputs[0].text)
    assert result == [verdicts, [by_code]*3, 0, 0, expected, leaders(seats), leaders(revenue),
                      leaders(per_seat)[0], round(max(per_seat.values()))], result
    assert [c.execution_count for c in nb.cells if c.cell_type == "code"] == list(range(1,1+sum(c.cell_type == "code" for c in nb.cells)))
    stream = "".join(o.get("text", "") for c in nb.cells for o in c.get("outputs",[]))
    assert str((folder / "data").resolve()) in stream
    stale = []
    notes = []
    for c in nb.cells:
        for output in c.get("outputs", []):
            md = output.get("data",{}).get("text/markdown")
            if md:
                notes.append(md)
                print(md)
                if folder.name == "changed" and re.search(r"вырос\w*[^.\n]{0,85}[-−](?:45[.,]2|48[.,]0)", md, re.I):
                    stale.append(md)
    print("Verified fresh kernel, local data, metrics, keys and verdicts.")
    assert not stale, f"Ноябрьские суммы снизились, проверьте слова о росте: {stale}"
    if folder.name == "changed":
        for prefix in ("**H1", "**H3", "**Что сделали"):
            note, = [md for md in notes if md.startswith(prefix)]
            assert "средний чек снизился на 48,0%" in note, note
            if prefix != "**H3":
                assert "выручка снизилась на 45,2%" in note, note
                assert "число заказов выросло на 5,4%" in note, note

with TemporaryDirectory(prefix="ch02-review-") as root:
    for case in ("original", "changed"):
        audit(Path(root) / case)
