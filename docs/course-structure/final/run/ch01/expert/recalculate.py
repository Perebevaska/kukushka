"""Независимый пересчёт учебных примеров и входных файлов главы 1."""
import ast
from collections import Counter
import csv
from datetime import date
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

ROOT = Path.cwd()
DATA = ROOT / "site/data"
HERE = Path(__file__).resolve().parent


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        header, *rows = csv.reader(stream)
    assert header == ["order_id", "date", "city", "drink", "amount"]
    return rows


def calculate(rows):
    periods = set()
    bad = []
    first_by_id = {}
    exact = []
    conflicts = []
    totals = Counter()
    cities = Counter()
    dates = Counter()
    drinks = Counter()
    for line, row in enumerate(rows, start=2):
        order_id, date_text, city, drink, *amount_fields = row
        order_date = date.fromisoformat(date_text)
        periods.add(date_text[:7])
        try:
            amount = int(amount_fields[0]) if amount_fields else int("")
        except ValueError:
            bad.append((line, order_id, amount_fields[0] if amount_fields else None))
            continue
        totals["до повторов"] += amount
        record = (order_date, city, drink, amount)
        first = first_by_id.setdefault(order_id, (line, record))
        if first[0] != line:
            if first[1] == record:
                exact.append((line, order_id, first[0], amount))
            else:
                conflicts.append((line, order_id, first, record, amount - first[1][-1]))
            continue
        totals["после повторов"] += amount
        cities[city] += amount
        dates[order_date.weekday()] += amount
        drinks[drink] += 1
    count = len(first_by_id)
    assert len(rows) == count + len(bad) + len(exact) + len(conflicts)
    assert sum(cities.values()) == sum(dates.values()) == totals["после повторов"]
    assert sum(drinks.values()) == count
    return {
        "периоды": sorted(periods),
        "строк": len(rows),
        "принятых": count,
        "битые": bad,
        "точные повторы": exact,
        "конфликты": conflicts,
        "выручка": dict(totals),
        "средний": (str(Fraction(totals["после повторов"], count)), round(Fraction(totals["после повторов"], count))) if count else None,
        "города": dict(cities.most_common()),
        "дни недели": dict(sorted(dates.items())),
        "напитки": sorted(drinks.items(), key=lambda pair: (-pair[1], pair[0])),
    }


def regenerate():
    path = ROOT / "tools/gen_data.py"
    source = ast.parse(path.read_text(encoding="utf-8"))
    main = next(node for node in source.body if isinstance(node, ast.FunctionDef) and node.name == "main")
    remaining_calls = next(i for i, node in enumerate(main.body)
                           if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                           and isinstance(node.value.func, ast.Name) and node.value.func.id == "gen_chapter2")
    main.body = main.body[:remaining_calls]
    constants = [node for node in source.body if isinstance(node, ast.Assign)
                 and any(isinstance(target, ast.Name) and target.id in {"MENU", "CITIES"} for target in node.targets)]
    imports = ast.parse("import csv, datetime as dt, random").body
    program = ast.Module(body=imports + constants + [main], type_ignores=[])
    with TemporaryDirectory(prefix="ds-ch01-generator-") as directory:
        namespace = {"OUT": Path(directory)}
        exec(compile(program, str(path), "exec"), namespace)
        namespace["main"]()
        for filename in ("orders.csv", "menu.txt"):
            published = (DATA / filename).read_bytes()
            assert (Path(directory) / filename).read_bytes() == published
            print(filename, sha256(published).hexdigest(), "совпадает с генератором")
    print("orders_conflicts.csv", sha256((DATA / "orders_conflicts.csv").read_bytes()).hexdigest())


def check_examples():
    daily = [41200, 38900, 45100, 39800, 52300, 61700, 58400]
    cafe = [("Пермь", 412, 205), ("Казань", 538, 198), ("Тюмень", 297, 214), ("Уфа", 365, 189)]
    duplicated = ["A", "B", "A", "C", "B", "D", "B"]
    cleaned_diagnostic = [("Пермь", 120), ("Уфа", 90), (" Пермь ", 80)]
    facts = {
        "intro": (len(cleaned_diagnostic), sum(amount for city, amount in cleaned_diagnostic if city.strip() == "Пермь"),
                  sum(amount for _, amount in cleaned_diagnostic)),
        "receipt": 210 + 260,
        "avg-check": round(Fraction(84530, 260), 2),
        "growth": round(Fraction(1314000 - 1200000, 1200000) * 100, 1),
        "price-parse": 1250 + Fraction(50, 100),
        "sku": "-".join(("капучино"[:3].upper(), "M", str(2026)[-2:])),
        "spread": max(daily) - min(daily),
        "median": median(daily + [47600]),
        "manual-sum": sum(daily),
        "dod": [round((Fraction(today, previous) - 1) * 100, 1) for previous, today in zip(daily[:4], daily[1:5])],
        "segment": ["низкий" if value < 300 else "средний" if value < 600 else "высокий"
                    for value in (299, 300, Fraction(1199, 2), 600)],
        "parse": sum(quantity * price for _, quantity, price in cafe[:3]),
        "weighted": (sum(quantity for _, quantity, _ in cafe),
                     sum(quantity * price for _, quantity, price in cafe),
                     round(Fraction(sum(quantity * price for _, quantity, price in cafe),
                                    sum(quantity for _, quantity, _ in cafe)), 2)),
        "avg-by": [round(Fraction(sum(group), len(group))) for group in ([450, 610, 390], [320, 280], [500, 215])],
        "fix-return": 412 * 205 + 538 * 198,
        "09b-style/long-line": 84460 + 106524 + 63558 + 71230 + 98410,
        "dupes": (len(set(duplicated)), len(duplicated) - len(set(duplicated)),
                  sum(count > 1 for count in Counter(duplicated).values())),
        "retained-share": round(Fraction(len(set("ABCDEA") & set("BDEF") & set("DEFA")), len(set("ABCDEA"))) * 100, 1),
        "moving": [round(Fraction(sum(daily[i:i + 3]), 3)) for i in range(len(daily) - 2)],
        "error-report": dict(Counter("ZeroDivisionError" if text == "0" else "ValueError"
                                    for text in ("—", "0", "", "0", "abc"))),
        "test": (len([2, 1, 2]), sum([2, 1, 2]), Fraction(18, 10)),
    }
    for key, value in facts.items():
        print(key, value)
    assert facts["parse"] == 254542 and facts["weighted"] == (1612, 323527, Fraction(20070, 100))
    assert facts["fix-return"] == 190984
    assert facts["moving"] == [41733, 41267, 45733, 51267, 57467]


regenerate()
check_examples()
september = calculate(read_rows(DATA / "orders.csv"))
for key, value in september.items():
    print("сентябрь", key, value)
assert september["периоды"] == ["2026-09"]
assert september["выручка"] == {"до повторов": 16820, "после повторов": 16370}
assert september["средний"][1] == 442
assert september["дни недели"] == {0: 380, 1: 1730, 2: 5070, 3: 1980, 4: 1610, 5: 4630, 6: 970}
assert len(september["битые"]) == 3 and len(september["точные повторы"]) == 1
print("сентябрь до удаления повтора: средний", round(Fraction(16820, 38)))
practice = read_rows(DATA / "orders_conflicts.csv")
for label, rows in zip(("исходный", "перестановка A", "перестановка B"),
                       (practice, [practice[1], practice[0], *practice[2:]],
                        [*practice[:2], practice[3], practice[2]])):
    result = calculate(rows)
    print("тренировка", label, result["выручка"], result["города"], result["дни недели"])
march = read_rows(HERE / "transfer.csv")
for label, rows in zip(("исходный", "перестановка первой записи и первого конфликта", "сумма отсутствует"),
                       (march, [march[2], march[1], march[0], *march[3:]],
                        [march[0], march[1][:4], *march[2:]])):
    result = calculate(rows)
    assert result["выручка"]["после повторов"] == 302 and result["средний"] == ("302/3", 101), label
    for key, value in result.items():
        print("март", label, key, value)
