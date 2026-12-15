"""Отчёт по принятым заказам и журнал проблем исходного CSV."""
import csv
import datetime as dt
import sys
from pathlib import Path


DAYS = [
    "понедельник", "вторник", "среда", "четверг",
    "пятница", "суббота", "воскресенье",
]


def rub(amount):
    return f"{amount:,.0f}".replace(",", " ") + " ₽"


def build_report(orders):
    if not orders:
        return "# Отчёт\nНет принятых заказов"
    period = orders[0]["date"].isoformat()[:7]
    revenue = sum(o["amount"] for o in orders)
    by_city, counts, by_day = {}, {}, {}
    for order in orders:
        city, drink = order["city"], order["drink"]
        day = order["date"].weekday()
        by_city[city] = by_city.get(city, 0) + order["amount"]
        counts[drink] = counts.get(drink, 0) + 1
        by_day[day] = by_day.get(day, 0) + order["amount"]
    city = max(by_city, key=by_city.get)
    day = max(by_day, key=by_day.get)
    top3 = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    top_text = ", ".join(f"{drink} ({count})" for drink, count in top3)
    others = len(orders) - sum(count for drink, count in top3)
    lines = [
        f"# Отчёт за {period}",
        f"Принято заказов: {len(orders)}",
        f"Учтённая выручка: {rub(revenue)}",
        f"Средний чек: {rub(round(revenue / len(orders)))}",
        f"Лучший город: {city} ({rub(by_city[city])})",
        f"Топ-3 напитка по числу принятых заказов: {top_text}",
        f"Заказов остальных напитков: {others}",
        f"День с наибольшей выручкой: {DAYS[day]} ({rub(by_day[day])})",
    ]
    return "\n".join(lines)


def make_report(source, target):
    clean, bad_ids, conflicts = [], [], []
    first = {}
    total_rows = exact = 0
    period = None
    with open(source, encoding="utf-8", newline="") as file:
        for raw in csv.DictReader(file):
            total_rows += 1
            date = dt.date.fromisoformat(raw["date"])
            if period is None:
                period = date.isoformat()[:7]
            try:
                amount = int(raw["amount"])
            except (ValueError, TypeError):
                bad_ids.append(raw["order_id"])
                continue
            order = dict(raw)
            order["amount"], order["date"] = amount, date
            order_id = order["order_id"]
            if order_id in first:
                if order == first[order_id]:
                    exact += 1
                else:
                    conflicts.append((first[order_id], order))
                continue
            first[order_id] = order
            clean.append(order)
    text = build_report(clean)
    if not clean and period:
        text = f"# Отчёт за {period}\nНет принятых заказов"
    n_dupes = exact + len(conflicts)
    lines = [
        text, "", "## Качество данных",
        f"- Строк в выгрузке: {total_rows}",
        f"- Битых строк: {len(bad_ids)}",
        f"- Дублей: {n_dupes}",
        f"- Точных повторов: {exact}",
        f"- Конфликтующих строк: {len(conflicts)}",
    ]
    if bad_ids:
        ids = ", ".join(bad_ids)
        lines.append(
            f"- Нечитаемые суммы: {ids}. "
            "Запросить читаемые суммы из первичных чеков."
        )
        lines.append(
            "- Полная выручка неизвестна: исключены строки "
            "с нечитаемой суммой."
        )
    for accepted, other in conflicts:
        delta = other["amount"] - accepted["amount"]
        fields = [
            field for field in ("amount", "city", "drink", "date")
            if accepted[field] != other[field]
        ]
        prefix = (
            f"- Конфликт {accepted['order_id']}: "
            f"учтена первая сумма {rub(accepted['amount'])}. "
            f"Другая сумма {rub(other['amount'])}. "
        )
        if delta:
            effect = (
                f"При перестановке итог изменится на {delta:+d} ₽. "
            )
        else:
            effect = "При перестановке выручка останется прежней. "
        changes = "; ".join(
            f"{field}: {accepted[field]} → {other[field]}"
            for field in fields
        )
        impact = []
        if "city" in fields:
            impact.append("перенесётся выручка в рейтинге городов")
        if "drink" in fields:
            impact.append("один заказ перейдёт в рейтинге напитков")
        if "date" in fields:
            impact.append("может измениться выручка по дням недели")
        if impact:
            effect += ", ".join(impact) + ". "
        lines.append(prefix + effect + changes + ". Запросить первичный чек.")
    if conflicts:
        lines.append(
            "- Первая читаемая запись выбрана по учебному правилу, "
            "её правильность не подтверждена. Итоги и рейтинги условны "
            "до сверки конфликтов с первичными чеками."
        )
    lines.append(
        f"- Сверка: {total_rows} = {len(clean)} + {len(bad_ids)} "
        f"+ {n_dupes}; {n_dupes} = {exact} + {len(conflicts)}."
    )
    Path(target).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return clean


if __name__ == "__main__":
    base = Path(__file__).resolve().parent
    source = sys.argv[1] if len(sys.argv) > 1 else "site/data/orders.csv"
    target = sys.argv[2] if len(sys.argv) > 2 else base / "report.md"
    make_report(source, target)
