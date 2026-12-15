"""Встраивается в проверки шагов 7 и 8. Сверяем содержание уже составленного отчёта."""
import csv as _csv
import datetime as _dt
import re as _re
from collections import Counter as _Counter, namedtuple as _namedtuple
from decimal import Decimal as _Decimal

_DAYS = ('понедельник', 'вторник', 'среда', 'четверг', 'пятница', 'суббота', 'воскресенье')
_MONTHS = ('январь', 'февраль', 'март', 'апрель', 'май', 'июнь',
           'июль', 'август', 'сентябрь', 'октябрь', 'ноябрь', 'декабрь')


def _read_orders(path):
    clean, seen, bad, duplicates = [], set(), 0, 0
    with open(path, encoding='utf-8', newline='') as source:
        for row in _csv.DictReader(source):
            try:
                row['amount'] = int(row['amount'])
            except (ValueError, TypeError):
                bad += 1
                continue
            if row['order_id'] in seen:
                duplicates += 1
                continue
            seen.add(row['order_id'])
            row['date'] = _dt.date.fromisoformat(row['date'])
            clean.append(row)
    return clean, bad, duplicates


def _quality_details(path):
    """Контекст файла, который нельзя восстановить по одному clean."""
    first, bad_ids, conflicts = {}, [], []
    period, exact = None, 0
    with open(path, encoding='utf-8', newline='') as source:
        for row in _csv.DictReader(source):
            period = _dt.date.fromisoformat(row['date'])
            try:
                row['amount'] = int(row['amount'])
            except (ValueError, TypeError):
                bad_ids.append(row['order_id'])
                continue
            row['date'] = _dt.date.fromisoformat(row['date'])
            order_id = row['order_id']
            if order_id not in first:
                first[order_id] = row
            elif row == first[order_id]:
                exact += 1
            else:
                conflicts.append((first[order_id], row))
    return dict(period=period, bad_ids=bad_ids, exact=exact, conflicts=conflicts)


def _normal(text):
    return ' '.join(text.casefold().replace('ё', 'е').replace('−', '-').replace('*', '').split())


def _tokens(value):
    # Скобки и тире служат для оформления. Знак минуса, валюта и дробная часть меняют смысл.
    value = _re.sub(r'(?<=\d)\s+(?=\d{3}(?!\d))', '', _normal(value))
    value = _re.sub(r'(?<=\d)[.,]0+(?!\d)', '', value)
    return _re.findall(r'-?\d+(?:[.,]\d+)?|[^\W\d_]+|[₽$€%]', value)


_FIELD_SEPARATOR = r'\s*(?::|[—–|]|[-−]\s)\s*'


def _field(lines, labels):
    # Порядок строк свободный. Повтор поля делает две версии одной цифры двусмысленными.
    normalized_labels = {_normal(label) for label in labels}
    fields = (_re.split(_FIELD_SEPARATOR, line, maxsplit=1) for line in lines)
    values = [field[1].removesuffix('|').strip() for field in fields
              if len(field) == 2 and _normal(field[0]) in normalized_labels]
    assert len(values) == 1, f'Найдите в отчёте одну строку «{labels[0]}: …».'
    return values[0]


def _value(lines, labels, choices, units=()):
    raw = _field(lines, labels)
    got = [token for token in _tokens(raw) if token not in units]
    assert any(got == _tokens(str(choice)) for choice in choices), (
        f'Проверьте поле «{labels[0]}»: в отчёте «{raw}». Сверьте значение с принятыми заказами и журналом.')


def _check_report(text, orders, quality=None, details=None):
    assert isinstance(text, str), 'build_report должна вернуть текст отчёта через return.'
    raw_lines = [line.lstrip('#>-•| ').strip() for line in text.splitlines() if line.strip()]
    lines = [_normal(line).lstrip('#>-•| ') for line in raw_lines]
    rubles = ('₽', 'руб', 'рубль', 'рубля', 'рублей', 'р')
    count_labels = ('Принято заказов', 'Принятые заказы', 'Заказов', 'Количество принятых заказов', 'Число принятых заказов')
    revenue_labels = ('Учтённая выручка', 'Выручка по принятым заказам')
    avg_labels = ('Средний чек', 'Средний чек по принятым заказам')
    city_labels = ('Лучший город', 'Город-лидер', 'Город с наибольшей выручкой')
    # Распознаём размер тройки, напитки и единицу подсчёта.
    labels = [_re.split(r'\s*(?::|[—–|]|-\s)\s*', line, maxsplit=1)[0] for line in lines]
    rest_pattern = r'осталь|проч|друг|вне|за предел'
    money_pattern = r'сумм|выруч|стоим|руб|денеж|деньг|средн\w* чек'
    cups_pattern = r'\bчаш'
    drink_labels = tuple(label for label in labels if 'напит' in label
                         and _re.search(r'топ\s*[-–]?\s*3|три самых|3 самых|тройк', label)
                         and not _re.search(rest_pattern, label))
    drink_labels += ('Топ-3 напитка по числу принятых заказов',)
    other_labels = tuple(label for label in labels if 'напит' in label
                         and _re.search(rest_pattern, label))
    other_labels += ('Заказов остальных напитков', 'Заказов вне топ-3', 'Остальные напитки',
                     'Другие напитки', 'Заказов других напитков', 'Заказов за пределами топ-3')
    day_labels = ('День с наибольшей выручкой', 'Лучший день по выручке', 'Лучший день')
    first = orders[0]['date'] if orders else (details or {}).get('period')
    if first:
        periods = (first.isoformat()[:7], f'{_MONTHS[first.month - 1]} {first.year}', f'{first.month:02}.{first.year}')
        headers = [line for line in lines if line.startswith(('отчет за ', 'период:'))]
        assert len(headers) == 1 and any(headers[0] in ('отчет за ' + p, 'период: ' + p) for p in periods), (
            f'Проверьте период в заголовке: даты исходной выгрузки относятся к {periods[0]}.')
    if orders:
        total = sum(row['amount'] for row in orders)
        _value(lines, count_labels, [len(orders)])
        _value(lines, revenue_labels, [total], rubles)
        _value(lines, avg_labels, [round(total / len(orders))], rubles)

        cities, weekdays, drinks = _Counter(), _Counter(), _Counter()
        for row in orders:
            cities[row['city']] += row['amount']
            weekdays[row['date'].weekday()] += row['amount']
            drinks[row['drink']] += 1
        _value(lines, city_labels,
               [f'{city} ({amount})' for city, amount in cities.items() if amount == max(cities.values())], rubles)
        top = sorted(drinks.items(), key=lambda item: (-item[1], item[0]))[:3]
        chosen_label = next((label for label in drink_labels if any(_re.match(_re.escape(label) + r'\s*(?::|[—–|]|-\s)', line) for line in lines)), '')
        assert ('заказ' in chosen_label and not _re.search(f'{money_pattern}|{cups_pattern}', chosen_label)), (
            'Подпишите тройку напитков по числу принятых заказов, например «Топ-3 напитка по числу принятых заказов».')
        raw_top = _field(raw_lines, drink_labels)
        # Названия берём из CSV посимвольно. Скобки, тире и подпись числа остаются оформлением.
        separators = r'[^\w₽$€%]*'
        pairs = []
        for drink, count in top:
            count_pattern = r'\s*'.join(f'{count:,}'.split(','))
            pairs.append(rf'(?:__)?{_re.escape(drink)}(?:__)?{separators}(?<![-−]){count_pattern}'
                         rf'(?:[.,]0+)?(?:{separators}(?i:заказ(?:ов|а)?))?')
        pattern = separators + separators.join(pairs) + separators
        assert _re.fullmatch(pattern, raw_top), (
            'Сверьте названия и число заказов каждого напитка с исходными строками. '
            'Сохраните написание названий и порядок топ-3.')
        other_label = next((label for label in other_labels
                            if any(_re.match(_re.escape(label) + r'\s*(?::|[—–|]|-\s)', line) for line in lines)), '')
        assert not _re.search(cups_pattern, other_label), 'Для остальных напитков укажите число принятых заказов.'
        assert not _re.search(money_pattern, other_label), 'Для остальных напитков укажите число заказов, а не сумму.'
        assert not (_re.search(r'числ|колич', other_label) and 'заказ' not in other_label), (
            'В строке остатка считайте заказы остальных напитков, а не количество названий.')
        _value(lines, other_labels, [len(orders) - sum(count for drink, count in top)],
               ('заказ', 'заказа', 'заказов'))
        _value(lines, day_labels,
               [f'{_DAYS[day]} ({amount})' for day, amount in weekdays.items() if amount == max(weekdays.values())], rubles)
    else:
        assert 'нет принятых заказов' in lines, 'Для пустой выборки напишите «Нет принятых заказов».'
        if first is None:
            assert 'отчет' in lines and not any(line.startswith(('отчет за ', 'период:')) for line in lines), (
                'В CSV нет записей с датами. Добавьте заголовок «Отчёт» без периода.')
        metric_labels = count_labels + revenue_labels + avg_labels + city_labels + drink_labels + other_labels + day_labels
        for label in metric_labels:
            assert not any(_re.match(_re.escape(_normal(label)) + r'\s*[:—–|-]', line) for line in lines), (
                'Для пустой выборки оставьте только заголовок, сообщение и журнал. '
                f'Уберите показатель «{label}».')
    if quality is not None:
        bad, duplicates = quality
        assert any(line.rstrip(':') == 'качество данных' for line in lines), 'Добавьте в файл раздел «Качество данных».'
        _value(lines, ('Строк в выгрузке', 'Строк в CSV'), [len(orders) + bad + duplicates])
        _value(lines, ('Битых строк', 'Строк с битой суммой'), [bad])
        _value(lines, ('Дублей', 'Лишних дублей'), [duplicates])

        if details is not None:
            _value(lines, ('Точных повторов', 'Точных дублей'), [details['exact']])
            _value(lines, ('Конфликтующих строк', 'Конфликтов', 'Конфликтующих записей'), [len(details['conflicts'])])
            for order_id in details['bad_ids']:
                assert _contains_id(text, order_id), f'Назовите ID {order_id} с нечитаемой суммой в журнале.'
            expected_notes = {}
            for first_row, other_row in details['conflicts']:
                order_id = first_row['order_id']
                amounts = first_row['amount'], other_row['amount']
                expected_notes.setdefault(order_id, _Counter())[amounts] += 1
            reported_notes = {}
            for line in raw_lines:
                # Подпись отделяет ID от пояснения, где могут встретиться другие номера.
                heading = _re.match(r'(?:\*{1,2})?(?:конфликт|спорный заказ)\s+(?:\*{1,2})?'
                                    r'([^:\s*]+)(?:\*{1,2})?\s*:', line, flags=_re.I)
                order_id = heading[1] if heading else next(
                    (key for key in expected_notes if _contains_id(line, key)), None)
                amounts = _conflict_amounts(line, order_id)
                if amounts == (None, None) and not heading:
                    continue
                assert order_id in expected_notes, (
                    'В журнале есть посторонняя строка о конфликте. '
                    f'Сверьте ID посимвольно с выгрузкой: «{line}».')
                reported_notes.setdefault(order_id, _Counter())[amounts] += 1
            for order_id, expected_counts in expected_notes.items():
                reported_counts = reported_notes.get(order_id, _Counter())
                for (first_amount, other_amount), expected_count in expected_counts.items():
                    reported_count = reported_counts[first_amount, other_amount]
                    assert reported_count == expected_count, (
                        f'Добавьте отдельную строку для каждого конфликта {order_id}. '
                        f'Для пары сумм {first_amount} ₽ и {other_amount} ₽ нужно строк: {expected_count}. '
                        f'Найдено: {reported_count}. '
                        f'Сверьте ID посимвольно. '
                        f'Например, «Конфликт {order_id}: учтена первая сумма {first_amount} ₽. '
                        f'Другая сумма {other_amount} ₽».')
                assert reported_counts == expected_counts, (
                    f'В журнале есть лишняя строка о конфликте {order_id}. Сверьте обе суммы с выгрузкой.')


def _contains_id(text, order_id):
    # X-1 не должен совпасть с X-10 или частью другого номера.
    return bool(_re.search(r'(?<![\w-])' + _re.escape(order_id) + r'(?![\w-])', text))


_AmountMatch = _namedtuple('_AmountMatch', 'clause offset commas gap value')


def _conflict_amounts(note, order_id):
    # Убираем идентификатор из подписи, чтобы его цифры не попали в суммы.
    if order_id is not None:
        note = _re.sub(r'(?<![\w-])' + _re.escape(order_id) + r'(?![\w-])', '', note, count=1)
    note = _normal(note)
    roles = (r'учтен|учли|учитыва|приня|зачтен|первой|первая|первый|первую|взят|взяли|выбра|включ|сохран|в отчете\b',
             r'друг|втор|повторн|поздн|отклон|исключ|альтернативн')
    # Для каждой подписи ищем число в том же предложении. Одна и та же
    # напечатанная сумма не может подтвердить обе записи, даже когда суммы равны.
    candidates = [[], []]
    for clause_index, clause in enumerate(_re.split(r';|\||(?<=[.!?])\s+', note)):
        numbers = list(_re.finditer(r'-?\d+(?:[ \u00a0\u202f]\d{3})*(?:[.,]\d+)?', clause))
        for role_index, role in enumerate(roles):
            labels = list(_re.finditer(role, clause))
            if not labels:
                continue
            for number in numbers:
                distances = []
                for label in labels:
                    left, right = sorted((label, number), key=lambda match: match.start())
                    between = clause[left.end():right.start()]
                    distances.append((between.count(','), len(between)))
                commas, gap = min(distances)
                amount = _Decimal(''.join(number[0].split()).replace(',', '.'))
                candidates[role_index].append(_AmountMatch(clause_index, number.start(), commas, gap, amount))

    def distance(pair):
        first, other = pair
        # Подписи обычно предшествуют объяснению разницы. Внутри предложения
        # предпочитаем число по ту же сторону запятой, затем ближайшее число.
        return first.clause + other.clause, first.commas + other.commas, first.gap + other.gap

    pairs = ((first, other) for first in candidates[0] for other in candidates[1]
             if (first.clause, first.offset) != (other.clause, other.offset))
    best = min(pairs, key=distance, default=None)
    return (best[0].value, best[1].value) if best else (None, None)
