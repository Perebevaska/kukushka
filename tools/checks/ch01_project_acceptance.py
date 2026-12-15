"""Регрессии проекта главы 1: python tools/checks/ch01_project_acceptance.py.

Читает исходные карточки; пишет только во временный каталог, не собирает сайт.
Контрольные CSV должны совпадать с данными, встроенными в ученические проверки.
"""
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory

from acceptance_runner import Chapter, ROOT
import harness


def main():
    sample = {}
    exec((ROOT / 'tools/checks/ch01_order_sample.py').read_text(), sample)
    names = ('october', 'november_bad', 'december_bad', 'header_only', 'rounding')
    for name, (_, text) in zip(names, sample['_project_file_cases'], strict=True):
        assert (ROOT / f'tools/checks/fixtures/ch01_orders_{name}.csv').read_text() == text
    total = 0
    with Chapter('ch01') as chapter:
        tasks = {task: item for (lesson, task), item in chapter.tasks.items() if lesson == '14-project'}
        original = (ROOT / 'site/data/orders.csv').read_bytes()

        def probe(name, task, code=None, expected=True, data=original, *, lesson='14-project', message=None):
            nonlocal total
            item = chapter.tasks[lesson, task]
            if code is not None:
                assert code != item['solution'], f'{name}: проба повторяет эталон без изменений'
            with TemporaryDirectory() as directory, chdir(directory):
                Path('orders.csv').write_bytes(data)
                result = harness.run(code or item['solution'], item['check'], item.get('setup'), False)
                assert result.get('ok'), (name, result)
                check = result.get('check', {})
                assert bool(check.get('passed')) == expected, (name, expected, result)
                if message is not None:
                    assert message in check.get('msg', ''), (name, message, result)
                print(f'{name}: {"ACCEPT" if check["passed"] else "REJECT"}; {check.get("msg", "")}')
                total += 1
                return Path('report.md').read_text() if Path('report.md').exists() else ''

        for task in tasks:
            probe(f'author-{task}', task)

        probe('dedupe-setdefault-alternative', 'dedupe', '''first = {}
for row in orders:
    first.setdefault(row['order_id'], row)
clean = list(first.values())
n_dupes = len(orders) - len(clean)
''')
        probe('dedupe-last-copy', 'dedupe', '''clean = list({row['order_id']: row for row in orders}.values())
n_dupes = len(orders) - len(clean)
''', False)
        drinks = tasks['drinks']['solution']
        probe('drinks-russian-alphabet', 'drinks', drinks.replace('kv[0])', 'kv[0].replace("Ё", "Е"))'), False)
        report = tasks['report']['solution']
        # Presentation and wording are free within the stated meaning.
        own_report = report.replace('Принято заказов:', 'Количество принятых заказов:')
        own_report = own_report.replace('Учтённая выручка:', 'Выручка по принятым заказам:')
        own_report = own_report.replace('Лучший город:', 'Город-лидер:')
        own_report = own_report.replace('Топ-3 напитка по числу принятых заказов:', 'Топ 3 напитков по количеству заказов:')
        own_report = own_report.replace('Заказов остальных напитков:', 'Остальные напитки:')
        own_report = own_report.replace('День с наибольшей выручкой:', 'Лучший день по выручке:')
        own_report = own_report.replace('return "\\n".join(lines)', 'return "\\n".join([lines[0]] + list(reversed(lines[1:])))')
        probe('report-own-labels-and-order', 'report', own_report)
        for before, after in [('Средний чек', 'Средний чек по принятым заказам'),
                              ('Лучший город', 'Город с наибольшей выручкой')]:
            probe('report-label-' + after, 'report', report.replace(before + ':', after + ':'))

        probe('report-own-dashes', 'report', report.replace('return "\\n".join(lines)', 'return "\\n".join(line.replace(":", " —", 1) for line in lines)'))
        for label, expected in [
            ('Три самых частых напитка по числу заказов', True),
            ('Топ-3 напитка по сумме заказов', False),
            ('Топ-3 напитка по выручке', False),
        ]:
            probe('report-label-' + label, 'report', report.replace('Топ-3 напитка по числу принятых заказов', label), expected)
        for separator in (' - ', ' — ', ' – ', ' | '):
            variant = report.replace('return "\\n".join(lines)',
                                     'return "\\n".join(line.replace(": ", ' + repr(separator) + ', 1) for line in lines)')
            probe('report-separator-' + separator.strip(), 'report', variant)
        for label, expected in [
            ('Заказы напитков вне тройки', True),
            ('Число заказов остальных напитков', True),
            ('Сумма заказов остальных напитков', False),
            ('Число остальных напитков', False),
        ]:
            probe('report-rest-label-' + label, 'report', report.replace('Заказов остальных напитков', label), expected)
        probe('report-missing-rest', 'report', report + '''
_original_build = build_report
def build_report(orders):
    return "\\n".join(line for line in _original_build(orders).splitlines() if not line.startswith('Заказов остальных'))
''', False)
        probe('report-wrong-rest', 'report', report.replace('len(orders) - sum(count for drink, count in top3)', '0'), False)
        probe('report-unclear-top-label', 'report', report.replace('Топ-3 напитка по числу принятых заказов', 'Напитки по числу заказов'), False)
        probe('report-alphabet-mistake', 'report', report.replace('pair[0])', 'pair[0].replace("Ё", "Е"))'), False)
        file = tasks['file']['solution']
        march = '''order_id,date,city,drink,amount
M-10,2029-03-03,Омск,Чай,120
M-20,2029-03-04,Томск,Какао,FORMAT
M-10,2029-03-04,Омск,Чай,120
M-30,2029-03-04,Омск,Кофе,111
M-10,2029-03-04,Омск,Чай,120
M-30,2029-03-04,Омск,Кофе,111
M-40,2029-03-10,Томск,Чай,71
'''
        march_with_dash = march.replace('FORMAT', '—').encode()
        for task, code in [('report', report), ('file', file)]:
            top = 'Топ-3 напитка по числу принятых заказов'
            for label, expected in [
                ('Топ-3 напитков по количеству заказов', True),
                ('Топ-3 напитков по количеству чашек', False),
                ('Топ-3 напитков по числу чашек в заказах', False),
            ]:
                probe(f'{task}-unit-{label}', task, code.replace(top, label), expected, data=march_with_dash,
                      message=None if expected else 'по числу принятых заказов')
            probe(f'{task}-rest-cups', task, code.replace('Заказов остальных напитков', 'Чашек остальных напитков'),
                  False, data=march_with_dash, message='число принятых заказов')

        march_reports = []
        collapsed = file.replace('journal.extend(conflict_notes)', 'journal.extend(dict.fromkeys(conflict_notes))')
        for form, suffix in [('dash', ',—'), ('blank', ','), ('short', '')]:
            data = march.replace(',FORMAT', suffix).encode()
            march_report = probe(f'file-{form}-amount', 'file', data=data)
            assert 'Учтённая выручка: 302 ₽' in march_report and 'Принято заказов: 3' in march_report
            assert '- Битых строк: 1' in march_report and 'Нечитаемые суммы: M-20' in march_report
            assert march_report.count('Конфликт M-10: учтена первая сумма 120 ₽. Другая сумма 120 ₽.') == 2
            assert 'Дата заказа изменится с 2029-03-03 на 2029-03-04' in march_report
            march_reports.append(march_report)
            if form != 'dash':
                zero = file.replace('int(row["amount"])', 'int(row["amount"] or 0)')
                probe(f'file-{form}-amount-is-not-zero', 'file', zero, False, data=data, message='Принято заказов')
            if form == 'short':
                for task in tasks:
                    if task != 'file':
                        probe(f'{task}-short-amount', task, data=data)
                for task in ('total', 'by-city', 'weekdays', 'loader'):
                    probe(f'{task}-short-amount', task, data=data, lesson='13-files')
                restval = file.replace('csv.DictReader(source)', 'csv.DictReader(source, restval="")')
                restval = restval.replace('except (ValueError, TypeError):', 'except ValueError:')
                assert probe('file-short-amount-restval', 'file', restval, data=data) == march_report
                probe('file-missing-repeated-conflict', 'file', collapsed, False, data=data,
                      message='Для пары сумм 120 ₽ и 120 ₽ нужно строк: 2. Найдено: 1.')
        assert march_reports[0] == march_reports[1] == march_reports[2]

        april = '''order_id,date,city,drink,amount
A-1,2028-04-01,Омск,Чай
A-1,2028-04-02,Омск,Чай,90
A-1,2028-04-03,Омск,Чай,110
A-1,2028-04-03,Омск,Чай,110
'''.splitlines()
        original_april = probe('file-repeated-conflict-different-amount', 'file', data=('\n'.join(april) + '\n').encode())
        assert 'Учтённая выручка: 90 ₽' in original_april and 'Конфликтующих строк: 2' in original_april
        april[2], april[3] = april[3], april[2]
        moved_april = probe('file-repeated-conflict-moved', 'file', data=('\n'.join(april) + '\n').encode())
        assert 'Учтённая выручка: 110 ₽' in moved_april and 'Точных повторов: 1' in moved_april
        assert moved_april.count('Конфликт A-1: учтена первая сумма 110 ₽. Другая сумма 90 ₽.') == 1

        october = sample['_project_file_cases'][0][1].encode()
        probe('file-last-readable', 'file', file.replace('        first = first_by_id[order_id]', '        first = first_by_id[order_id]\n        clean[clean.index(first)] = row'), False)
        preclean = file.replace('period = None', 'period = None\nseen_before_cleaning = set()').replace(
            '        period = row["date"][:7]',
            '        if row["order_id"] in seen_before_cleaning:\n            continue\n        seen_before_cleaning.add(row["order_id"])\n        period = row["date"][:7]')
        probe('file-dedupe-before-cleaning', 'file', preclean, False)
        own_file = file.replace('Конфликт {order_id}: учтена первая сумма', 'Спорный заказ {order_id}: взята первая корректная строка')
        own_file = own_file.replace('Другая сумма', 'Вторая запись').replace('Запросить первичный чек.', 'Сверить по первичному документу.')
        own_file = own_file.replace('Полная выручка неизвестна:', 'Полную выручку определить нельзя:')
        own_file = own_file.replace('Точных повторов:', 'Точных дублей:').replace('Конфликтующих строк:', 'Конфликтов:')
        probe('file-own-notes-and-phrases', 'file', own_file)
        for name, old, new in [
            ('missing-conflict-notes', 'journal.extend(conflict_notes)', '# no notes'),
            ('wrong-first-amount', "{first['amount']} ₽", "{row['amount']} ₽"),
            ('lost-period-all-bad', 'if not clean and period:', 'if False:'),
            ('no-unreadable-IDs', '", ".join(bad_ids)', '"не указаны"'),
            ('misclassify-conflict', 'if row == first:', 'if row["amount"] == first["amount"]:'),
        ]:
            probe(f'file-{name}', 'file', file.replace(old, new), False)
        # These omissions remain visible to the recipient, not a keyword detector.
        for name, old, new in [
            ('primary-action-left-to-human', 'Запросить первичный чек.', 'Нужна кассовая квитанция.'),
            ('order-left-to-human', 'При перестановке строк выручка', 'При выборе второй записи итог'),
            ('unknown-total-left-to-human', 'Полная выручка неизвестна:', 'Истинная сумма пока неизвестна:'),
        ]:
            probe(f'file-{name}', 'file', file.replace(old, new))
        # Applied alternative: different prose and reversed sentences, thousands spaces.
        chosen = "{first['amount']}"
        other = "{row['amount']}"

        def with_note(phrase):
            labels = (f'f"- Конфликт {{order_id}}: учтена первая сумма {chosen} ₽.",\n'
                      f'                f"Другая сумма {other} ₽.",')
            assert labels in file
            return file.replace(labels, f'f"- Конфликт {{order_id}}: {phrase}",')

        alternative = with_note(f'Другая сумма {other} ₽. Приняли первый чек {chosen} ₽.')
        alternative = alternative.replace('Запросить первичный чек.', 'Нужна кассовая квитанция.')
        alternative = alternative.replace('Полная выручка неизвестна:', 'Истинная сумма пока неизвестна:')
        alternative += '\nfrom pathlib import Path\np = Path("report.md")\np.write_text(p.read_text().replace("1250 ₽", "1 250 ₽").replace("1450 ₽", "1 450 ₽"))\n'
        larger = b'order_id,date,city,drink,amount\nX1,2028-02-01,A,Tea,1250\nX1,2028-02-02,A,Tea,1450\n'
        alternative_report = probe('file-applied-alternative', 'file', alternative, data=larger)
        assert 'Другая сумма 1 450 ₽. Приняли первый чек 1 250 ₽.' in alternative_report
        probe('file-applied-alternative-wrong-selected', 'file', alternative.replace("{first['amount']}", "{row['amount']}"), False, data=larger)
        # Full ID match, not a substring of the reported B-10.
        bad_id_data = b'order_id,date,city,drink,amount\nB-1,2028-03-01,A,Tea,?\n'
        probe('file-bad-ID-substring', 'file', file.replace('", ".join(bad_ids)', '", ".join(order_id + "0" for order_id in bad_ids)'), False, data=bad_id_data)
        # Date-only conflict is explicitly checked: two equal sums still require a warning.
        october_report = probe('file-date-only-conflict', 'file', data=october)
        date_notes = [line for line in october_report.splitlines() if 'Конфликт O5:' in line]
        assert len(date_notes) == 2 and date_notes[0] == date_notes[1]
        assert 'Дата заказа изменится с 2027-10-06 на 2027-10-08' in date_notes[0]
        assert 'другой день недели' in date_notes[0] and 'выручка не изменится' in date_notes[0]
        assert '- Точных повторов: 1' in october_report and '- Конфликтующих строк: 3' in october_report
        probe('file-collapse-repeated-conflict-on-september', 'file', collapsed, False,
              message='Повторный запуск (октябрь): Добавьте отдельную строку для каждого конфликта O5.')
        november = probe('file-november-all-bad', 'file', data=sample['_project_file_cases'][1][1].encode())
        december = probe('file-december-all-bad', 'file', data=sample['_project_file_cases'][2][1].encode())
        empty = probe('file-header-only', 'file', data=sample['_project_file_cases'][3][1].encode())
        assert '# Отчёт за 2027-11' in november and '# Отчёт за 2027-12' in december
        assert 'Полная выручка неизвестна: исключены строки с нечитаемой суммой' in november
        assert '# Отчёт\n' in empty and 'Средний чек' not in empty
        assert 'Полная выручка неизвестна' not in empty
        # Reverse the conflicting ID: a new first sum must be reflected, not corrected by hand.
        rows = sample['_project_file_cases'][0][1].splitlines()
        rows[2], rows[7] = rows[7], rows[2]
        reversed_report = probe('file-conflict-reordered', 'file', data=('\n'.join(rows) + '\n').encode())
        assert 'Учтённая выручка: 2 365 ₽' in reversed_report

        def two_rows(first_amount, second_amount, drinks=('Чай', 'Раф')):
            return ('order_id,date,city,drink,amount\n'
                    f'V-13,2026-11-08,Пермь,{drinks[0]},{first_amount}\n'
                    f'V-13,2026-11-08,Пермь,{drinks[1]},{second_amount}\n').encode()

        different_prices = two_rows(175, 999)
        for mark in (',', '.'):
            wrong = with_note(f'учтена первая сумма {chosen}{mark}50 ₽, другая сумма {other}{mark}99 ₽.')
            probe(f'file-wrong-kopecks-{mark}', 'file', wrong, False, data=different_prices)
        for separator in (', ', '. ', ' и '):
            correct = with_note(f'учтена первая сумма {chosen} ₽{separator}другая сумма {other} ₽.')
            wrong = with_note(f'учтена первая сумма {other} ₽{separator}другая сумма {chosen} ₽.')
            probe(f'file-labels-{separator.strip()}-correct', 'file', correct, data=different_prices)
            probe(f'file-labels-{separator.strip()}-swapped', 'file', wrong, False, data=different_prices)
        one_amount = with_note(f'учтена первая сумма {chosen} ₽, другая сумма не указана.')
        probe('file-missing-second-equal-amount', 'file', one_amount, False, data=two_rows(175, 175))
        for phrase in (f'учтена первая читаемая запись {chosen} ₽; другая запись {other} ₽.',
                       f'{other},00 ₽ — вторая сумма, {chosen},00 ₽ — учтённая.'):
            probe('file-earlier-labels-' + phrase, 'file', with_note(phrase), data=different_prices)

        for first_amount, price, drinks, impact in [
            (175, 999, ('Чай', 'Раф'), 'вырастет на 824 ₽'),
            (999, 175, ('Раф', 'Чай'), 'уменьшится на 824 ₽'),
        ]:
            result = probe('file-different-amount-' + str(first_amount), 'file',
                           data=two_rows(first_amount, price, drinks))
            assert f'Учтённая выручка: {first_amount} ₽' in result
            assert impact in result and 'До сверки полная выручка неизвестна' in result
            assert 'Запросить первичный чек' in result
        for drinks in [('Чай', 'Раф'), ('Раф', 'Чай')]:
            result = probe('file-equal-amount-' + drinks[0], 'file', data=two_rows(175, 175, drinks))
            assert 'Учтённая выручка: 175 ₽' in result and 'Полная выручка неизвестна' not in result
            assert 'учтённая выручка не изменится' in result and 'Запросить первичный чек' in result
            assert f'Топ-3 напитка по числу принятых заказов: {drinks[0]} (1)' in result
            assert f'В рейтинге напитков заказ перейдёт с «{drinks[0]}» на «{drinks[1]}»' in result
        print(f'TOTAL: {total} regression probes passed; {len(names)} CSV mirrors match embedded cases.')


if __name__ == '__main__':
    main()
