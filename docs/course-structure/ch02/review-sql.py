"""Run from the same environment as review-autumn.py. Only edits a private DB copy."""
from collections import Counter, defaultdict
from datetime import date
import json
from pathlib import Path
import shutil
import sqlite3
from statistics import median
from tempfile import TemporaryDirectory
import nbformat
from nbclient import NotebookClient

here = Path(__file__).resolve().parent
db = here.parents[2] / "site/data/zerno.db"

def independent(con):
    def keyed(table):
        rows = list(con.execute(f"SELECT * FROM {table}"))
        result = {row[0]:row for row in rows}
        assert len(rows) == len(result)
        return result

    shops, menu, guests, promos, orders = map(keyed, ("shops", "menu", "guests", "promos", "orders"))
    amount, units, sales, gross, discounts, profit, counts = [Counter() for _ in range(7)]
    records = list(con.execute("SELECT * FROM order_items"))
    unsold = set(menu)
    lemonade = []
    for order, item, qty, price in records:
        unsold.discard(item)
        _, name, cat, regular, cost = menu[item]
        _, guest, shop, timestamp, channel, promo = orders[order]
        amount[order] += price * qty
        sales[cat] += price * qty
        gross[cat] += (price-cost)*qty
        if name == "Лимонад":
            lemonade.append(timestamp[:10])
        if name in {"Раф", "Лимонад"}:
            units[name, timestamp[:7]] += qty
        if promo and promos[promo][-1] in (None, item):
            title = promos[promo][1]
            discounts[title] += (regular-price)*qty
            profit[title] += (price-cost)*qty
    assert orders.keys() == amount.keys()
    cities, totals, cards, month_count, tagged = [Counter() for _ in range(5)]
    visits = defaultdict(list)
    for order, guest, shop, timestamp, channel, promo in orders.values():
        day = date.fromisoformat(timestamp[:10])
        month = timestamp[:7]
        city = shops[shop][1]
        group = "с картой" if guest else "без карты"
        month_count[month] += 1
        if guest:
            visits[guest].append(day)
            tagged[month] += 1
        cards[group] += amount[order]
        cities[city, month] += amount[order]
        counts[channel,group] += 1
        totals[channel,group] += amount[order]

    registration = {}
    for src in {row[2] for row in guests.values()}:
        ids = {gid for gid,_,s,*_ in guests.values() if s == src}
        active = [sorted(visits[k]) for k in ids.intersection(visits)]
        eligible = [v for v in active if v[0].month <= 7]
        days = [(v[1]-v[0]).days for v in eligible if len(v)>1]
        cohorts = [{d.month-v[0].month for d in v} for v in active if v[0].month <= 6]
        registration[src] = [len(ids),len(ids)-len(active),len(eligible),
                             round(100*sum(d<=30 for d in days)/len(eligible),1),median(days),
                             len(cohorts),*[round(100*sum(k in v for v in cohorts)/len(cohorts),1) for k in [1,2]]]
    check = {
        "rows": [len(orders), len(records), len(visits), sum(amount.values())],
        "cities": {f"{c}/{m}":v for (c,m),v in cities.items()},
        "card_month": {m:[v,tagged[m],round(tagged[m]*100/v,1)] for m,v in month_count.items()},
        "menu": [sorted(menu[i][1] for i in unsold), min(lemonade)],
        "checks": {f"{c}/{g}":[n,round(totals[c,g]/n,1)] for (c,g),n in counts.items()},
        "sources":registration,
        "promos": {title:[discounts[title],profit[title]] for title in discounts},
        "margin": {cat:[sales[cat],gross[cat],round(100*gross[cat]/sales[cat],1)] for cat in sales},
        "cups": {f"{n}/{m}":[v, "да" if any(p[5] and menu[p[5]][1] == n and p[2][:7]<=m<=p[3][:7] for p in promos.values()) else "нет"] for (n,m),v in units.items()},
    }
    print("Z000010",amount["Z000010"],"₽, orders/items/buyers/₽",check["rows"])
    print("to-go/card",check["checks"]["с собой/с картой"], "sources",registration)
    print("menu",check["menu"],"promo discounts",sum(discounts.values()),"margin",check["margin"])
    return check

capture = """
import json
print(json.dumps({
    "rows":[sizes["orders"], sizes["order_items"], visit_rate["guests"], network.sum()],
    "cities":{r.city+"/"+r.month:r.revenue for r in city_month.itertuples()},
    "card_month":card_month.T.to_dict("list"),
    "menu":[unsold,lemonade_first],
    "checks":{r.channel+"/"+r.card:[r.orders,r.avg_check] for r in checks.itertuples()},
    "sources":{s:[ghosts.at[s,"guests"],ghosts.at[s,"no_orders"],*second.loc[s],*ret_src.loc[s]] for s in ghosts.index},
    "promos":promo_margin[["discount_rub","margin_rub"]].T.to_dict("list"),
    "margin":margin.set_index("category").T.to_dict("list"),
    "cups":{r.name+"/"+r.month:[r.cups,r.promo_month] for r in promo_items.itertuples()},
}, default=float))
"""
def audit(folder, extra):
    (folder / "data").mkdir(parents=True)
    target = folder / "data/zerno.db"
    shutil.copyfile(db, target)
    shutil.copyfile(here / "student/sql/loyalty.ipynb", folder / "loyalty.ipynb")
    con = sqlite3.connect(target)
    if extra:
        con.execute("INSERT INTO order_items VALUES ('Z000010','M02',2,150)")
        con.commit()
    try:
        con.execute("SELECT p.name FROM promos p").fetchall()
    except sqlite3.OperationalError as err:
        print("Original field name:", err)
    expected = independent(con)
    con.close()
    nb = nbformat.read(folder / "loyalty.ipynb", as_version=4)
    for c in nb.cells:
        if c.cell_type == "code":
            c.outputs = []
            c.execution_count = None
    nb.cells.append(nbformat.v4.new_code_cell(capture))
    NotebookClient(nb,timeout=90,kernel_name="python3").execute(cwd=str(folder))
    observed = json.loads(nb.cells.pop().outputs[0].text)
    for k in expected:
        assert observed[k] == expected[k], (k,observed[k],expected[k])
    stream = "".join(o.get("text","") for c in nb.cells for o in c.get("outputs",[]))
    assert str((folder / "data").resolve()) in stream
    for cell in nb.cells:
        for output in cell.get("outputs",[]):
            if md := output.get("data",{}).get("text/markdown"):
                print(md)
    print("Verified", list(expected))
    return observed

with TemporaryDirectory(prefix="review-sql-") as tmp:
    original = audit(Path(tmp)/"original",False)
    amended = audit(Path(tmp)/"extra",True)
    assert [a-b for a,b in zip(amended["rows"],original["rows"])] == [0,1,0,300]
    for key in ["sources","menu","card_month","cups","promos"]:
        assert amended[key] == original[key]
