import csv
import datetime as dt


DAYS = [
    "понедельник", "вторник", "среда", "четверг",
    "пятница", "суббота", "воскресенье",
]


def rub(amount):
    return f"{amount:,}".replace(",", " ") + " ₽"


def city_rank_for(orders):
    by_city = {}
    for order in orders:
        city = order["city"]
        by_city[city] = by_city.get(city, 0) + order["amount"]
    return sorted(by_city.items(), key=lambda pair: pair[1], reverse=True)


def drink_rank_for(orders):
    counts = {}
    for order in orders:
        drink = order["drink"]
        counts[drink] = counts.get(drink, 0) + 1
    return sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))[:3]


def best_day_for(orders):
    by_day = {}
    for order in orders:
        day = order["date"].weekday()
        by_day[day] = by_day.get(day, 0) + order["amount"]
    best = max(by_day, key=by_day.get)
    return DAYS[best], by_day[best]


def build_report(orders):
    if not orders:
        return "# Отчёт\nНет принятых заказов"

    period = orders[0]["date"].isoformat()[:7]
    n_orders = len(orders)
    revenue = sum(order["amount"] for order in orders)
    avg_check = round(revenue / n_orders)
    city, city_revenue = city_rank_for(orders)[0]
    top3 = drink_rank_for(orders)
    top_names = ", ".join(f"{drink} ({count})" for drink, count in top3)
    remaining = n_orders - sum(count for drink, count in top3)
    best_day, best_day_revenue = best_day_for(orders)
    lines = [
        f"# Отчёт за {period}",
        f"Принято заказов: {n_orders}",
        f"Учтённая выручка: {rub(revenue)}",
        f"Средний чек: {rub(avg_check)}",
        f"Лучший город: {city} ({rub(city_revenue)})",
        f"Топ-3 напитка по числу принятых заказов: {top_names}",
        f"Заказов остальных напитков: {remaining}",
        f"День с наибольшей выручкой: {best_day} ({rub(best_day_revenue)})",
    ]
    return "\n".join(lines)


def conflict_line(first, alternative, revenue):
    order_id = first["order_id"]
    first_amount = first["amount"]
    other_amount = alternative["amount"]
    delta = other_amount - first_amount
    parts = [
        f"- Конфликт {order_id}: учтена первая сумма {rub(first_amount)}.",
        f"Другая сумма {rub(other_amount)}.",
    ]
    fields = ["сумму"] if delta else []
    if delta:
        change = "вырастет" if delta > 0 else "снизится"
        parts.append(
            f"Если поменять строки местами, итог {change} на {rub(abs(delta))} "
            f"и составит {rub(revenue + delta)}."
        )
    else:
        parts.append(f"При перестановке выручка останется {rub(revenue)}.")
    if first["city"] != alternative["city"]:
        fields.append("город")
        parts.append(
            f"Из выручки города {first['city']} уйдут {rub(first_amount)}, "
            f"а в выручку города {alternative['city']} войдут {rub(other_amount)}."
        )
    if first["date"] != alternative["date"]:
        fields.append("дату")
        first_day = DAYS[first["date"].weekday()]
        other_day = DAYS[alternative["date"].weekday()]
        parts.append(
            f"Дата меняется с {first['date']} ({first_day}) "
            f"на {alternative['date']} ({other_day})."
        )
        if first_day != other_day:
            parts.append(
                f"Из суммы дня «{first_day}» уйдут {rub(first_amount)}, "
                f"а в сумму дня «{other_day}» войдут {rub(other_amount)}."
            )
    if first["drink"] != alternative["drink"]:
        fields.append("напиток")
        parts.append(
            f"В рейтинге напитков один заказ перейдёт с «{first['drink']}» "
            f"на «{alternative['drink']}»."
        )
    parts.append(f"Запросить первичный чек, чтобы уточнить {', '.join(fields)}.")
    return " ".join(parts)


def write_report(input_path, output_path):
    period = ""
    n_rows = 0
    exact = 0
    bad_ids = []
    conflicts = []
    accepted = {}

    with open(input_path, encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            n_rows += 1
            date = dt.date.fromisoformat(row["date"])
            period = date.isoformat()[:7]
            order_id = row["order_id"]
            try:
                amount = int(row["amount"])
            except (ValueError, TypeError):
                bad_ids.append(order_id)
                continue
            row["date"] = date
            row["amount"] = amount
            if order_id not in accepted:
                accepted[order_id] = row
            elif row == accepted[order_id]:
                exact += 1
            else:
                conflicts.append((accepted[order_id], row))

    clean = list(accepted.values())
    n_bad = len(bad_ids)
    n_dupes = exact + len(conflicts)
    print(len(clean), n_bad, n_dupes)
    text = build_report(clean)
    if not clean and period:
        text = f"# Отчёт за {period}\nНет принятых заказов"
    print(text)
    quality = [
        "## Качество данных",
        f"- Строк в выгрузке: {n_rows}",
        f"- Битых строк: {n_bad}",
        f"- Дублей: {n_dupes}",
        f"- Точных повторов: {exact}",
        f"- Конфликтующих строк: {len(conflicts)}",
    ]
    if bad_ids:
        ids = ", ".join(bad_ids)
        quality.append(
            f"- Нечитаемые суммы: {ids}. Запросить читаемые суммы "
            "из первичных чеков."
        )
        quality.append(
            "- Полная выручка неизвестна: исключены строки с нечитаемой суммой."
        )
    revenue = sum(order["amount"] for order in clean)
    for first, alternative in conflicts:
        quality.append(conflict_line(first, alternative, revenue))

    with open(output_path, "w", encoding="utf-8") as file:
        file.write(text + "\n\n" + "\n".join(quality) + "\n")
