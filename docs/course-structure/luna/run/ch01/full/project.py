import csv
import datetime as dt
import sys
from pathlib import Path

DAYS = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]


def load_and_report(path):
    source_count = 0
    bad_ids = []
    accepted = []
    period = None
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            source_count += 1
            if period is None:
                period = row["date"][:7]
            try:
                row["amount"] = int(row["amount"])
            except (ValueError, TypeError):
                bad_ids.append(row["order_id"])
                continue
            row["date"] = dt.date.fromisoformat(row["date"])
            accepted.append(row)

    first_by_id = {}
    clean = []
    exact_dupes = []
    conflicts = []
    for row in accepted:
        oid = row["order_id"]
        if oid not in first_by_id:
            first_by_id[oid] = row.copy()
            clean.append(row)
        elif row == first_by_id[oid]:
            exact_dupes.append((first_by_id[oid], row))
        else:
            conflicts.append((first_by_id[oid], row))

    lines = []
    if not clean:
        lines = [f"# Отчёт за {period}" if period else "# Отчёт", "Нет принятых заказов"]
    else:
        total = sum(row["amount"] for row in clean)
        lines = [f"# Отчёт за {period}", f"Принято заказов: {len(clean)}", f"Учтённая выручка: {total:,} ₽".replace(",", " "), f"Средний чек: {round(total / len(clean))} ₽"]
        by_city = {}
        by_drink = {}
        by_weekday = {}
        for row in clean:
            by_city[row["city"]] = by_city.get(row["city"], 0) + row["amount"]
            by_drink[row["drink"]] = by_drink.get(row["drink"], 0) + 1
            day = row["date"].weekday()
            by_weekday[day] = by_weekday.get(day, 0) + row["amount"]
        city, city_total = max(by_city.items(), key=lambda item: item[1])
        lines.append(f"Лучший город: {city} ({city_total:,} ₽)".replace(",", " "))
        top = sorted(by_drink.items(), key=lambda item: (-item[1], item[0]))[:3]
        lines.append("Топ-3 напитка по числу принятых заказов: " + ", ".join(f"{name} ({count})" for name, count in top))
        lines.append(f"Заказов остальных напитков: {len(clean) - sum(count for _, count in top)}")
        weekday, weekday_total = max(by_weekday.items(), key=lambda item: item[1])
        lines.append(f"День с наибольшей выручкой: {DAYS[weekday]} ({weekday_total:,} ₽)".replace(",", " "))

    lines.extend(["", "## Качество данных", f"- Строк в выгрузке: {source_count}", f"- Битых строк: {len(bad_ids)}", f"- Дублей: {len(exact_dupes) + len(conflicts)}", f"- Точных повторов: {len(exact_dupes)}", f"- Конфликтующих строк: {len(conflicts)}"])
    if bad_ids:
        lines.append("- Нечитаемые суммы: " + ", ".join(bad_ids) + ". Запросить читаемые суммы из первичных чеков.")
    if bad_ids:
        lines.append("- Полная выручка неизвестна: исключены строки с нечитаемыми суммами.")
    for first, other in conflicts:
        delta = other["amount"] - first["amount"]
        if delta:
            impact = f"При перестановке итог изменится на {delta:+d} ₽."
        else:
            impact = f"При перестановке выручка останется {first['amount']} ₽."
        lines.append(f"- Конфликт {first['order_id']}: учтена первая сумма {first['amount']} ₽. Другая сумма {other['amount']} ₽. {impact} Запросить первичный чек.")
    return "\n".join(lines), clean, bad_ids, exact_dupes, conflicts


if __name__ == "__main__":
    input_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("custom_orders.csv")
    text, clean, bad_ids, exact, conflicts = load_and_report(input_path)
    output_path = Path(sys.argv[2]) if len(sys.argv) > 2 else input_path.with_name("trial.md")
    output_path.write_text(text + "\n", encoding="utf-8")
    print(f"accepted={len(clean)} bad={len(bad_ids)} exact={len(exact)} conflicts={len(conflicts)}")
