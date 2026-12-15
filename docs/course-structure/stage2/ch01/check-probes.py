"""Reproduce the chapter 1 assessment probes in isolated working directories."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location('harness', ROOT / 'site/assets/harness.py')
harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harness)
export = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'build/tasks.json'
cards = {}
for card in json.loads(export.read_text(encoding='utf-8')):
    if card['lesson'].startswith('ch01/'):
        key = card['lesson'], card['id']
        assert key not in cards, f'Повтор ключа {key}'
        cards[key] = card


def solution(lesson, task):
    return cards[f'ch01/{lesson}', task]['solution']


def edit(code, original, replacement):
    assert code.count(original) == 1, original
    return code.replace(original, replacement, 1)


def probe(label, lesson, task, expected, code=None, csv=None, check=None, show=None):
    card = cards[f'ch01/{lesson}', task]
    previous = Path.cwd()
    with tempfile.TemporaryDirectory() as folder:
        directory = Path(folder)
        for file in card['files']:
            source = ROOT / 'site/data' / file
            (directory / file).write_bytes(source.read_bytes())
        if csv is not None:
            (directory / 'orders.csv').write_text(csv, encoding='utf-8')
        try:
            os.chdir(directory)
            result = harness.run(
                code if code is not None else card['solution'],
                card['check'] if check is None else check,
                card['setup'],
                card['display'],
            )
            print(f'{label} [{lesson}/{task}] зачёт={result["check"]["passed"]}')
            if result['check']['msg']:
                print(f'  {result["check"]["msg"]}')
            if result['error']:
                print(f'  {result["error"]["text"]}')
            if show is not None:
                show(result, directory)
            assert result['ok'], f'{label} — код должен завершиться без ошибки'
            assert result['check']['passed'] is expected, f'{label} — изменился вердикт'
        finally:
            os.chdir(previous)


def stdout(result, directory):
    print(f'  Вывод: {result["out"].strip()!r}')


def evidence_lines(result, directory):
    if (directory / 'report.md').is_file():
        report = (directory / 'report.md').read_text(encoding='utf-8')
    else:
        report = result['out']
    for line in report.splitlines():
        if line.startswith(('Топ-3', '- Конфликт', 'Нет принятых заказов', 'Учтённая выручка:')):
            print(f'  {line}')


# Два сохранённых экспорта до приёмки. Новые выгрузки обязаны пройти исправленные проверки.
digest = hashlib.sha256(export.read_bytes()).hexdigest()
baseline = digest == 'd5c20f81d4536a985e7f04d953c1fe8931bb86fd5630b5bd2411d7ae478c7571'
legacy = baseline or digest == 'af4e72be7175c2f78fd1b02981fea99d5d21d15b254f915e6bd03957c3208e3f'
c = solution('exam-1', 'shift')
probe('АК01 эталон', 'exam-1', 'shift', True, show=stdout)
probe('АК01 правильная сумма с разрядным пробелом', 'exam-1', 'shift', False,
      edit(c, 'print(revenue)', 'print(f"{revenue:,} ₽".replace(",", " "))'), show=stdout)
probe('АК01 вывод увеличен в десять раз', 'exam-1', 'shift', baseline,
      edit(c, 'print(revenue)', 'print(revenue * 10)'), show=stdout)

c = solution('exam-1', 'top2')
correct = edit(c, 'sum(sorted(checks, reverse=True)[:2])', 'sum(sorted(checks)[-2:])')
wrong = edit(c, 'top2_sum = sum(sorted(checks, reverse=True)[:2])', '''largest = max(checks)
second = 0
for check in checks:
    if second < check < largest:
        second = check
top2_sum = largest + second''')
probe('АК02 возрастающая сортировка и хвост', 'exam-1', 'top2', True, correct)
probe('АК02 два различных максимума', 'exam-1', 'top2', legacy, wrong)
input_line = 'checks = [450, 1280, 320, 990, 610, 1150]'
changed_line = 'checks = [900, 600, 900, 100]'
independent = 'assert top2_sum == 1800, f"Фактическая сумма {top2_sum}, требуется 1800."'
probe('АК02 независимый ожидаемый итог на повторах', 'exam-1', 'top2', True,
      edit(correct, input_line, changed_line) + '\nprint(top2_sum)', check=independent, show=stdout)
probe('АК02 два различных максимума на повторах', 'exam-1', 'top2', False,
      edit(wrong, input_line, changed_line) + '\nprint(top2_sum)', check=independent, show=stdout)

c = solution('exam-1', 'share-fn')
wrong = edit(c, 'round(part / total * 100, 1)', 'int(part / total * 1000 + 0.5) / 10')
probe('АК03 правило округления из урока', 'exam-1', 'share-fn', True)
probe('АК03 половины всегда округляются вверх', 'exam-1', 'share-fn', True, wrong)
independent = 'assert share(1, 16) == 6.2, f"Получено {share(1, 16)}, требуется 6.2."'
probe('АК03 round на новой паре (1, 16)', 'exam-1', 'share-fn', True,
      c + '\nprint(share(1, 16))', check=independent, show=stdout)
probe('АК03 округление вверх на новой паре (1, 16)', 'exam-1', 'share-fn', False,
      wrong + '\nprint(share(1, 16))', check=independent, show=stdout)

csv_report = '''order_id,date,city,drink,amount
CASE-A,2027-01-05,Киров,Чай,100
case-a,2027-01-05,Омск,Какао,100
CASE-A,2027-01-06,Киров,Чай,120
case-a,2027-01-07,Омск,Какао,120
'''
probe('АК04 два разных ID и одна пара сумм', '14-project', 'file', not legacy,
      csv=csv_report, show=evidence_lines)
probe('АК04 контроль с разными ID после нормализации', '14-project', 'file', True,
      csv=csv_report.replace('case-a', 'case-b'), show=evidence_lines)

c = solution('14-project', 'file')
with_foreign = edit(c, 'journal.extend(conflict_notes)', '''journal.extend(conflict_notes)
journal.append("- Конфликт V-13: учтена первая сумма 175 ₽. Другая сумма 999 ₽.")''')
probe('АК05 посторонний конфликт из образца', '14-project', 'file', legacy,
      with_foreign, show=evidence_lines)
probe('АК05 посторонний конфликт рядом с настоящим', '14-project', 'file', legacy,
      with_foreign, csv=csv_report.replace('case-a', 'case-b'), show=evidence_lines)

c = solution('14-project', 'report')
names_csv = '''order_id,date,city,drink,amount
R1,2027-01-05,Киров,Ёжевичный чай,300
R2,2027-01-05,Киров,Ежевичный чай,200
R3,2027-01-06,Киров,Матча,100
'''
rename = edit(c, 'f"{drink} ({count})"', "f\"{drink.replace('Ё', 'Е')} ({count})\"")
probe('АК06 два разных исходных названия', '14-project', 'report', True,
      csv=names_csv, show=evidence_lines)
probe('АК06 подмена буквы Ё в готовом отчёте', '14-project', 'report', legacy,
      rename, csv=names_csv, show=evidence_lines)

zero_csv = '''order_id,date,city,drink,amount
FREE-1,2027-01-05,Киров,Чай,0
FREE-2,2027-01-05,Омск,Какао,0
'''
wrong = edit(c, 'if not orders:', 'if not orders or sum(row["amount"] for row in orders) == 0:')
probe('АК07 ветвление по нулевой выручке', '14-project', 'report', legacy, wrong)
probe('АК07 два принятых бесплатных заказа', '14-project', 'report', True, csv=zero_csv, show=evidence_lines)
probe('АК07 бесплатные заказы перепутаны с отсутствием заказов', '14-project', 'report', False,
      wrong, csv=zero_csv, show=evidence_lines)

c = solution('09-functions', 'clean-city')
missed_alias = edit(c, ', "мск": "Москва"', '')
probe('АК08 словарь без объявления для Москвы', '09-functions', 'clean-city', legacy, missed_alias)
independent = '''
actual = clean_city("  МсК ")
assert actual == "Москва", f"Получено {actual!r}, нужна Москва."
'''
probe('АК08 сверка варианта get с московским сокращением', '09-functions', 'clean-city', True,
      edit(c, '    if key in ALIASES:\n        return ALIASES[key]\n    return key.title()',
           '    return ALIASES.get(key, key.title())'), check=independent)
probe('АК08 сверка с московским сокращением', '09-functions', 'clean-city', False,
      missed_alias, check=independent)

c = solution('09b-style', 'spaces')
probe('АК09 исходное решение', '09b-style', 'spaces', True)
probe('АК09 только пробельный перенос перед оператором', '09b-style', 'spaces', not legacy,
      edit(c, 'revenue / 1314000 * 100', 'revenue / 1314000\n              * 100'), show=stdout)
probe('АК09 лишний пробел перед запятой', '09b-style', 'spaces', legacy,
      edit(c, 'print(revenue, share)', 'print(revenue , share)'), show=stdout)

c = solution('11-comprehensions', 'moving')
fixed = edit(c, 'range(2, len(revenue))', 'range(2, 7)')
probe('АК10 фиксированный диапазон', '11-comprehensions', 'moving', legacy, fixed)
probe('АК10 фиксированный диапазон по изменённому входу', '11-comprehensions', 'moving', legacy,
      edit(fixed, '58400]', '58400, 90000]') + '\nprint(ma3)', show=stdout)
probe('АК10 правильное окно по изменённому входу', '11-comprehensions', 'moving', not legacy,
      edit(c, '58400]', '58400, 90000]') + '\nprint(ma3)', show=stdout)

probe('ПС01 старый отказ KeyError закрыт', '13-files', 'by-city', True,
      csv='order_id,date,city,drink,amount\nU1,2027-01-05,Киров,Чай,400\nU2,2027-01-06,Киров,Кофе,1 250\n')
c = solution('14-project', 'file')
repeat = '''order_id,date,city,drink,amount
R-1,2027-01-05,Киров,Чай,100
R-1,2027-01-06,Киров,Чай,120
R-1,2027-01-06,Киров,Чай,120
'''
probe('ПС02 две правильные конфликтные строки', '14-project', 'file', True, csv=repeat, show=evidence_lines)
probe('ПС02 старый зачёт при потере строки закрыт', '14-project', 'file', False,
      edit(c, 'journal.extend(conflict_notes)', 'journal.extend(dict.fromkeys(conflict_notes))'), csv=repeat)
