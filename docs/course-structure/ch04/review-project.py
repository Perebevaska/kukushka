"""Независимый пересчёт подписей графиков на CSV. Запуск из корня проекта."""
import csv
import math
from collections import Counter
from statistics import median, quantiles

with open("site/data/deliveries.csv", encoding="utf-8") as file:
    rows = list(csv.DictReader(file))
assert len(rows) == len({row["delivery_id"] for row in rows}) == 1877
ok = []
for r in rows:
    a = float(r["actual_min"] or 0)
    if 1 <= a <= 299:
        ok.append(dict(r, actual=a, late=a > int(r["promised_min"]),
                       short=float(r["distance_km"]) <= 2, big=int(r["items"]) >= 5))


def ratio(group):
    return sum(r["late"] for r in group), len(group)


def parts(group, key):
    return tuple(ratio([r for r in group if r[key] == flag]) for flag in (True, False))


def verify(group, expected, pilot):
    print("Опоздания", ratio(group))
    assert ratio(group) == expected
    for name in ("все", "вело", "пеший"):
        part = [r for r in group if name == "все" or r["courier"] == name]
        print(name, "до 2 км / дальше", parts(part,"short"), "5+ / меньше", parts(part,"big"))
    print("Пересечение", sum(r["short"] and r["big"] for r in group))
    by = {c: ratio([r for r in group if r["courier"] == c]) for c in sorted({r["courier"] for r in group})}
    winner = max(by, key=lambda c: by[c][0]/by[c][1])
    times = [r["actual"] for r in group if r["courier"] == winner and int(r["promised_min"]) == 30]
    p80 = quantiles(times,n=5,method="inclusive")[3]
    promise = 5 * math.ceil(p80/5)
    outcome = winner,len(times),sum(t<=30 for t in times),p80,promise,sum(t<=promise for t in times)
    print("Курьер, N, вовремя, p80, новый срок, уложились бы", outcome)
    assert outcome == pilot


verify(ok, (441,1841), ("пеший",317,96,40,40,258))
assert parts(ok,"short") == ((297,681),(144,1160))
assert parts(ok,"big") == ((86,225),(355,1616))
assert sum(r["short"] and r["big"] for r in ok) == 80
for c in sorted(Counter(r["courier"] for r in ok)):
    group = [r for r in ok if r["courier"] == c]
    m,other = (median(r["actual"] for r in group if (r["shop_id"]=="KZN-2")==flag)
               for flag in (True,False))
    print(c, "разность медиан, мин",m-other)
for key in ("items","distance_km"):
    def bucket(row):
        return math.ceil(float(row[key]))
    print(key,{v:ratio([r for r in ok if bucket(r)==v]) for v in range(1,7)})
verify([r for r in ok if r["created"].startswith("2026-11")],
       (155,601), ("пеший",94,23,41,45,84))
other = {"авто":"пеший","пеший":"авто","вело":"вело"}
verify([dict(r,courier=other[r["courier"]]) for r in ok],
       (441,1841), ("авто",317,96,40,40,258))
