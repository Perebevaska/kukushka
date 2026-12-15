import csv
import datetime as dt

DAYS = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]


def build_report(orders):
    if not orders:
        return "# Отчёт\nНет принятых заказов"

    period = orders[0]["date"].isoformat()[:7]
    revenue = sum(order["amount"] for order in orders)
    avg_check = round(revenue / len(orders))
    city_revenue = {}
    drink_counts = {}
    weekday_revenue = {}
    for order in orders:
        city = order["city"]
        city_revenue[city] = city_revenue.get(city, 0) + order["amount"]
        drink = order["drink"]
        drink_counts[drink] = drink_counts.get(drink, 0) + 1
        weekday = order["date"].weekday()
        weekday_revenue[weekday] = weekday_revenue.get(weekday, 0) + order["amount"]

    best_city, best_city_revenue = max(city_revenue.items(), key=lambda item: item[1])
    top3 = sorted(drink_counts.items(), key=lambda item: (-item[1], item[0]))[:3]
    other_drinks = len(orders) - sum(count for _, count in top3)
    best_weekday = max(weekday_revenue, key=weekday_revenue.get)
    top_text = ", ".join(f"{drink} ({count})" for drink, count in top3)
    lines = [
        f"# Отчёт за {period}",
        f"Принято заказов: {len(orders)}",
        f"Учтённая выручка: {revenue} ₽",
        f"Средний чек: {avg_check} ₽",
        f"Лучший город: {best_city} ({best_city_revenue} ₽)",
        f"Топ-3 напитка по числу принятых заказов: {top_text}",
        f"Заказов остальных напитков: {other_drinks}",
        f"День с наибольшей выручкой: {DAYS[best_weekday]} ({weekday_revenue[best_weekday]} ₽)",
    ]
    return "\n".join(lines)


def make_report(source="orders.csv", destination="report.md"):
    rows = []
    with open(source, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)

    n_rows = len(rows)
    period = rows[0]["date"][:7] if rows else None
    clean = []
    bad_ids = []
    n_bad = 0
    first_by_id = {}
    n_exact = 0
    n_conflicts = 0
    conflict_lines = []

    for row in rows:
        order_id = row.get("order_id", "")
        try:
            amount = int(row["amount"])
        except (ValueError, TypeError):
            n_bad += 1
            bad_ids.append(order_id)
            continue

        order = dict(row)
        order["amount"] = amount
        order["date"] = dt.date.fromisoformat(row["date"])

        if order_id not in first_by_id:
            first_by_id[order_id] = order
            clean.append(order)
            continue

        previous = first_by_id[order_id]
        if order == previous:
            n_exact += 1
        else:
            n_conflicts += 1
            first_amount = previous["amount"]
            other_amount = order["amount"]
            message = (
                f"- Конфликт {order_id}: учтена первая сумма {first_amount} ₽. "
                f"Другая сумма {other_amount} ₽. "
            )
            if first_amount != other_amount:
                delta = other_amount - first_amount
                direction = "вырастет" if delta > 0 else "снизится"
                message += f"Если поменять строки местами, выручка {direction} на {abs(delta)} ₽. "
            else:
                changes = []
                for field, label in (("city", "город"), ("drink", "напиток"), ("date", "дата")):
                    if previous[field] != order[field]:
                        changes.append(label)
                if "напиток" in changes:
                    message += "При перестановке выручка останется прежней, но рейтинг напитков изменится. "
                elif "город" in changes:
                    message += "При перестановке выручка останется прежней, но рейтинг городов изменится. "
                elif "дата" in changes:
                    message += "При перестановке выручка останется прежней, но выручка по дням недели изменится. "
                else:
                    message += "При перестановке выручка останется прежней, но состав записи изменится. "
            message += "Запросить первичный чек."
            conflict_lines.append(message)

    report_text = build_report(clean)
    if period and not clean:
        report_text = f"# Отчёт за {period}\nНет принятых заказов"

    if not rows:
        n_bad = 0
    quality = [
        "## Качество данных",
        f"- Строк в выгрузке: {n_rows}",
        f"- Битых строк: {n_bad}",
        f"- Дублей: {n_exact + n_conflicts}",
        f"- Точных повторов: {n_exact}",
        f"- Конфликтующих строк: {n_conflicts}",
    ]
    if bad_ids:
        quality.append(
            f"- Нечитаемые суммы: {', '.join(bad_ids)}. Запросить читаемые суммы из первичных чеков."
        )
    if conflict_lines:
        quality.extend(conflict_lines)
    if n_bad:
        quality.append("- Полная выручка неизвестна: исключены строки с нечитаемой суммой.")
    elif n_exact or n_conflicts:
        quality.append("- Выручка подтверждена по первой читаемой записи каждого номера заказа.")
    else:
        quality.append("- Все суммы читаемы, повторов не обнаружено.")

    with open(destination, "w", encoding="utf-8", newline="") as f:
        f.write(report_text + "\n\n" + "\n".join(quality) + "\n")

    print(len(clean), n_bad, n_exact + n_conflicts)
    with open(destination, encoding="utf-8") as f:
        return f.read()


if __name__ == "__main__":
    print(make_report())
