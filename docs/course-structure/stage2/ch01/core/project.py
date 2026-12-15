import csv
import datetime as dt

DAYS = [
    'понедельник', 'вторник', 'среда', 'четверг',
    'пятница', 'суббота', 'воскресенье',
]


def grouped(orders, field):
    result = {}
    for order in orders:
        key = order[field]
        result[key] = result.get(key, 0) + order['amount']
    return result


def rub(amount):
    return f'{amount:,.0f}'.replace(',', ' ') + ' ₽'


def build_report(orders):
    if not orders:
        return '# Отчёт\nНет принятых заказов'
    period = orders[0]['date'].isoformat()[:7]
    revenue = sum(o['amount'] for o in orders)
    city_totals = grouped(orders, 'city')
    best_city = max(city_totals, key=city_totals.get)
    counts = {}
    weekdays = {}
    for order in orders:
        drink = order['drink']
        counts[drink] = counts.get(drink, 0) + 1
        day = order['date'].weekday()
        weekdays[day] = weekdays.get(day, 0) + order['amount']
    top3 = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))[:3]
    drinks_text = ', '.join(f'{drink} ({count})' for drink, count in top3)
    best_day = max(weekdays, key=weekdays.get)
    lines = [
        f'# Отчёт за {period}',
        f'Принято заказов: {len(orders)}',
        f'Учтённая выручка: {rub(revenue)}',
        f'Средний чек: {rub(round(revenue / len(orders)))}',
        f'Лучший город: {best_city} ({rub(city_totals[best_city])})',
        f'Топ-3 напитка по числу принятых заказов: {drinks_text}',
        'Заказов остальных напитков: '
        f'{len(orders) - sum(count for drink, count in top3)}',
        f'День с наибольшей выручкой: {DAYS[best_day]} '
        f'({rub(weekdays[best_day])})',
    ]
    return '\n'.join(lines)


def read_orders(path):
    clean = []
    seen = {}
    bad_ids = []
    conflicts = []
    exact = 0
    total_rows = 0
    period = None
    with open(path, encoding='utf-8', newline='') as source:
        for row in csv.DictReader(source):
            total_rows += 1
            row['date'] = dt.date.fromisoformat(row['date'])
            if period is None:
                period = row['date'].isoformat()[:7]
            try:
                row['amount'] = int(row['amount'])
            except (ValueError, TypeError):
                bad_ids.append(row['order_id'])
                continue
            order_id = row['order_id']
            if order_id in seen:
                first = seen[order_id]
                if row == first:
                    exact += 1
                else:
                    conflicts.append((first, row))
                continue
            seen[order_id] = row
            clean.append(row)
    return clean, total_rows, bad_ids, exact, conflicts, period


def conflict_line(first, alternative):
    order_id = first['order_id']
    delta = alternative['amount'] - first['amount']
    text = (
        f'- Конфликт {order_id}: учтена первая сумма '
        f"{rub(first['amount'])}. Другая сумма "
        f"{rub(alternative['amount'])}. "
    )
    if delta > 0:
        text += f'При перестановке итог вырастет на {rub(delta)}. '
    elif delta < 0:
        text += f'При перестановке итог уменьшится на {rub(-delta)}. '
    else:
        text += 'При перестановке выручка не изменится. '
    for field in ('city', 'drink', 'date'):
        if first[field] != alternative[field]:
            before, after = first[field], alternative[field]
            if field == 'city':
                text += (
                    f'Город: {before} → {after}; заказ и его выручка '
                    'перейдут между городами, может измениться лидер. '
                )
            elif field == 'drink':
                text += (
                    f'Напиток: {before} → {after}; один заказ перейдёт '
                    'между напитками в рейтинге, может измениться топ-3. '
                )
            else:
                text += (
                    f'Дата: {before} → {after}; выручка перейдёт '
                    'между датами и днями недели, если они различаются. '
                )
    if delta:
        text += 'Изменятся также средний чек и суммы по городу и дню. '
    return text + 'Запросить первичный чек для проверки спорных полей.'


def run(path='orders.csv', output='report.md'):
    clean, total, bad_ids, exact, conflicts, period = read_orders(path)
    text = build_report(clean)
    if not clean and period:
        text = f'# Отчёт за {period}\nНет принятых заказов'
    lines = [
        text, '', '## Качество данных',
        f'- Строк в выгрузке: {total}',
        f'- Битых строк: {len(bad_ids)}',
        f'- Дублей: {exact + len(conflicts)}',
        f'- Точных повторов: {exact}',
        f'- Конфликтующих строк: {len(conflicts)}',
    ]
    if bad_ids:
        lines += [
            '- Нечитаемые суммы: ' + ', '.join(bad_ids)
            + '. Запросить читаемые суммы из первичных чеков.',
            '- Полная выручка неизвестна: исключены строки '
            'с нечитаемой суммой.',
        ]
    if conflicts:
        lines.append(
            '- Первая читаемая запись выбрана по учебному правилу; '
            'порядок строк не доказывает её верность. '
            'Итоги требуют сверки конфликтов с первичными чеками.'
        )
    lines.extend(conflict_line(first, other) for first, other in conflicts)
    with open(output, 'w', encoding='utf-8') as target:
        target.write('\n'.join(lines) + '\n')
    return '\n'.join(lines)


if __name__ == '__main__':
    print(run())
