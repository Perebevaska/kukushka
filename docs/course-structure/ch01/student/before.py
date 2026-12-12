import csv
import datetime as dt

period = ""
total = 0
bad = []
first = {}
clean = []
copies = 0
conflicts = []

with open("orders.csv", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        total += 1
        number = row["order_id"]
        period = row["date"][:7]
        row["date"] = dt.date.fromisoformat(row["date"])
        try:
            row["amount"] = int(row["amount"])
        except ValueError:
            bad.append(number)
            continue

        if number not in first:
            first[number] = row
            clean.append(row)
        elif row == first[number]:
            copies += 1
        else:
            conflicts.append((first[number], row))

n_bad = len(bad)
n_dupes = copies + len(conflicts)
print(len(clean), n_bad, n_dupes)

DAYS = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]


def build_report(orders):
    if not orders:
        return "# Отчёт\nНет принятых заказов"

    period = orders[0]["date"].isoformat()[:7]
    lines = [f"# Отчёт за {period}", f"Принято заказов: {len(orders)}"]
    revenue = 0
    cities = {}
    drinks = {}
    days = {}
    for order in orders:
        amount = order["amount"]
        revenue += amount
        city = order["city"]
        drink = order["drink"]
        day = DAYS[order["date"].weekday()]
        cities[city] = cities.get(city, 0) + amount
        drinks[drink] = drinks.get(drink, 0) + 1
        days[day] = days.get(day, 0) + amount

    lines.append(f"Учтённая выручка: {revenue} ₽")
    lines.append(f"Средний чек: {round(revenue / len(orders))} ₽")
    city = max(cities, key=cities.get)
    lines.append(f"Лучший город: {city} ({cities[city]} ₽)")
    top3 = sorted(drinks.items(), key=lambda pair: (-pair[1], pair[0]))[:3]
    names = []
    rest = len(orders)
    for name, count in top3:
        names.append(f"{name} ({count})")
        rest -= count
    lines.append("Топ-3 напитка по числу принятых заказов: " + ", ".join(names))
    lines.append(f"Заказов остальных напитков: {rest}")
    day = max(days, key=days.get)
    lines.append(f"День с наибольшей выручкой: {day} ({days[day]} ₽)")
    return "\n".join(lines)


text = build_report(clean)
if not clean and period:
    text = f"# Отчёт за {period}\nНет принятых заказов"
print(text)

log = [
    "## Качество данных",
    f"- Строк в выгрузке: {total}",
    f"- Битых строк: {n_bad}",
    f"- Дублей: {n_dupes}",
    f"- Точных повторов: {copies}",
    f"- Конфликтующих строк: {len(conflicts)}"
]

if bad:
    log.append("- Нечитаемые суммы: " + ", ".join(bad) + ". Запросить читаемые суммы из первичных чеков.")
    log.append("- Полная выручка неизвестна: исключены строки с нечитаемой суммой.")

for old, new in conflicts:
    number = old["order_id"]
    a = old["amount"]
    b = new["amount"]
    line = f"- Конфликт {number}: учтена первая сумма {a} ₽. Другая сумма {b} ₽. "
    if b > a:
        line += f"Если поменять строки местами, итог вырастет на {b - a} ₽. "
    elif b < a:
        line += f"Если поменять строки местами, итог уменьшится на {a - b} ₽. "
    else:
        revenue = sum(order["amount"] for order in clean)
        line += f"При перестановке выручка останется {revenue} ₽. "
    if old["drink"] != new["drink"]:
        line += f"Спорный напиток. В рейтинге напитков один заказ перейдёт с «{old['drink']}» на «{new['drink']}». "
    if old["city"] != new["city"]:
        line += f"Спорный город. В выручке по городам вместо {old['city']} ({a} ₽) будет {new['city']} ({b} ₽) по этому заказу. "
    if old["date"] != new["date"]:
        day1 = DAYS[old["date"].weekday()]
        day2 = DAYS[new["date"].weekday()]
        line += f"Спорная дата: {old['date']} или {new['date']}. "
        if day1 == day2:
            line += f"День недели тот же ({day1}). "
        else:
            line += f"Выручка по дням недели изменится: вместо {day1} ({a} ₽) заказ попадёт в {day2} ({b} ₽). "
    line += "Запросить первичный чек для сверки."
    log.append(line)

with open("report.md", "w", encoding="utf-8") as f:
    f.write(text + "\n\n" + "\n".join(log) + "\n")
