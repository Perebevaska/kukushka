import csv
import datetime as dt
import sys
from collections import Counter, defaultdict

DAYS = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]
FIELDS = ("order_id", "date", "city", "drink", "amount")


def load(path):
    orders = []
    bad_ids = []
    first_period = None
    n_rows = 0
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            n_rows += 1
            date = dt.date.fromisoformat(row["date"])
            if first_period is None:
                first_period = date.strftime("%Y-%m")
            try:
                amount = int(row["amount"])
            except (ValueError, TypeError):
                bad_ids.append(row["order_id"])
                continue
            orders.append({"order_id": row["order_id"], "date": date, "city": row["city"], "drink": row["drink"], "amount": amount})
    clean, n_dupes, n_exact, conflicts = [], 0, 0, []
    seen = {}
    for order in orders:
        oid = order["order_id"]
        if oid in seen:
            n_dupes += 1
            if order == seen[oid]:
                n_exact += 1
            else:
                conflicts.append((seen[oid], order))
        else:
            seen[oid] = order
            clean.append(order)
    return clean, {"n_rows": n_rows, "n_bad": len(bad_ids), "bad_ids": bad_ids,
                   "n_dupes": n_dupes, "n_exact": n_exact, "conflicts": conflicts,
                   "period": first_period}


def build_report(orders, period=None):
    if not orders:
        return f"# Отчёт за {period}\nНет принятых заказов" if period else "# Отчёт\nНет принятых заказов"
    period = period or orders[0]["date"].strftime("%Y-%m")
    n = len(orders)
    revenue = sum(o["amount"] for o in orders)
    avg = round(revenue / n)
    cities = defaultdict(int)
    drinks = Counter()
    weekdays = defaultdict(int)
    for o in orders:
        cities[o["city"]] += o["amount"]
        drinks[o["drink"]] += 1
        weekdays[o["date"].weekday()] += o["amount"]
    best_city = sorted(cities.items(), key=lambda x: (-x[1], x[0]))[0]
    top3 = sorted(drinks.items(), key=lambda x: (-x[1], x[0]))[:3]
    best_day_index = max(weekdays, key=weekdays.get)
    fmt = lambda x: f"{x:,}".replace(",", " ")
    top = ", ".join(f"{name} ({count})" for name, count in top3)
    lines = [f"# Отчёт за {period}", f"Принято заказов: {n}",
             f"Учтённая выручка: {fmt(revenue)} ₽", f"Средний чек: {fmt(avg)} ₽",
             f"Лучший город: {best_city[0]} ({fmt(best_city[1])} ₽)",
             f"Топ-3 напитка по числу принятых заказов: {top}",
             f"Заказов остальных напитков: {n - sum(c for _, c in top3)}",
             f"День с наибольшей выручкой: {DAYS[best_day_index]} ({fmt(weekdays[best_day_index])} ₽)"]
    return "\n".join(lines)


def quality_log(meta, clean):
    lines = ["## Качество данных", f"- Строк в выгрузке: {meta['n_rows']}",
             f"- Битых строк: {meta['n_bad']}", f"- Дублей: {meta['n_dupes']}",
             f"- Точных повторов: {meta['n_exact']}",
             f"- Конфликтующих строк: {len(meta['conflicts'])}"]
    if meta['bad_ids']:
        lines.append("- Нечитаемые суммы: " + ", ".join(meta['bad_ids']) + ". Запросить читаемые суммы из первичных чеков.")
    for first, other in meta['conflicts']:
        differences = [field for field in FIELDS if first[field] != other[field]]
        amount_delta = other["amount"] - first["amount"]
        detail = f"- Конфликт {first['order_id']}: учтена первая сумма {first['amount']} ₽. Другая сумма {other['amount']} ₽."
        if amount_delta:
            detail += f" Если поменять строки местами, итог {'вырастет' if amount_delta > 0 else 'снизится'} на {abs(amount_delta)} ₽."
        else:
            detail += f" При перестановке выручка останется {first['amount']} ₽. Различается поле {', '.join(differences)}; рейтинг напитков/разрезы может измениться."
        lines.append(detail + " Запросить первичный чек.")
    if meta['n_bad']:
        lines.append("- Полная выручка неизвестна: исключены строки с нечитаемой суммой.")
    return "\n".join(lines)


if __name__ == "__main__":
    source = sys.argv[1] if len(sys.argv) > 1 else "/tmp/luna15/C/orders.csv"
    out = sys.argv[2] if len(sys.argv) > 2 else "/tmp/luna15/C/report.md"
    clean, meta = load(source)
    print(len(clean), meta["n_bad"], meta["n_dupes"])
    text = build_report(clean, meta["period"])
    print(text)
    full = text + "\n\n" + quality_log(meta, clean) + "\n"
    with open(out, "w", encoding="utf-8") as f:
        f.write(full)
    print(f"Saved: {out}")
