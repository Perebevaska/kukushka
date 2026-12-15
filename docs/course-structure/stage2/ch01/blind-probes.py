import importlib.util
import json
import os
from pathlib import Path
import tempfile
import sys

sys.dont_write_bytecode = True

root = Path.cwd()
spec = importlib.util.spec_from_file_location('harness', root / 'site/assets/harness.py')
harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harness)
cards = {(d['lesson'], d['id']): d for d in json.loads((root / 'build/luna-old-cards.json').read_text())}
def run(lesson, task, case, code=None, file=None, post=None):
    d = cards['ch01/' + lesson, task]
    result = None
    with tempfile.TemporaryDirectory() as t:
        directory = Path(t)
        for name in d['files']:
            (directory / name).write_bytes((root / 'site/data' / name).read_bytes())
        if file:
            (directory / 'orders.csv').write_text(file, encoding='utf-8')
        try:
            os.chdir(directory)
            result = harness.run(code if code is not None else d['solution'], d['check'] + (post or ''), d['setup'], d['display'])
            details = ''
            if lesson == '14-project':
                output = directory / 'report.md'
                if output.is_file():
                    lines = output.read_text().splitlines()
                    details = f' | conflict_lines={sum(line.startswith("- Конфликт R-1:") for line in lines)}'
            print(f'{lesson}/{task} {case}: {result["check"]}{details}')
        finally:
            os.chdir(root)

def sol(lesson, task):
    return cards['ch01/' + lesson, task]['solution']

for lesson,task in [('04-lists','last-week'), ('09-functions','clean-city'), ('09b-style','spaces'),
                    ('11-comprehensions','moving'), ('13-files','by-city'), ('14-project','file')]:
    run(lesson, task, 'эталон')

code = sol('04-lists', 'last-week')
mutated = code.replace('57200,', '57200, 55555,')
run('04-lists','last-week','верхняя половина вместо последних семи',code.replace('[-7:]','[7:]'))
run('04-lists','last-week','сдвинутый список и верный срез',mutated)
run('04-lists','last-week','сдвинутый список и положительный индекс',mutated.replace('[-7:]','[7:]'))

code = sol('09-functions','clean-city')
alternate = code.replace('    if key in ALIASES:\n        return ALIASES[key]\n    return key.title()', '    return ALIASES.get(key, key.title())')
weak = code.replace(', "мск": "Москва"', '')
run('09-functions','clean-city','get вместо if',alternate,post="\nassert clean_city('  МсК ') == 'Москва'")
run('09-functions','clean-city','пропущен один псевдоним',weak)
run('09-functions','clean-city','фактический результат для МсК',weak,post="\nassert clean_city('  МсК ') == 'Москва', clean_city('  МсК ')")

code = sol('09b-style','spaces')
run('09b-style','spaces','перенос перед оператором в скобках',code.replace('revenue / 1314000 * 100', 'revenue / 1314000\n              * 100'))
run('09b-style','spaces','пробел перед и после запятой',code.replace(', ', ' , '))

code = sol('11-comprehensions','moving')
alternate = code.replace('revenue[i - 2:i + 1]', 'revenue[i:i + 3]').replace('range(2, len(revenue))', 'range(len(revenue) - 2)')
weak = code.replace('range(2, len(revenue))', 'range(2, 7)')
run('11-comprehensions','moving','срез от начала окна',alternate)
run('11-comprehensions','moving','длина выборки вписана в цикл',weak)
run('11-comprehensions','moving','новая строка выручки, корректное окно',alternate.replace('58400]', '58400, 90000]'))
run('11-comprehensions','moving','новая строка выручки, фиксированное окно',weak.replace('58400]', '58400, 90000]'))

csv_text = 'order_id,date,city,drink,amount\nU1,2027-01-05,Киров,Чай,400\nU2,2027-01-06,Киров,Кофе,1 250\n'
code = sol('13-files','by-city')
wrong = code.replace('int(row["amount"])', 'int(row["amount"].replace(" ", ""))')
run('13-files','by-city','ошибочное исправление суммы',wrong)
run('13-files','by-city','новый CSV без Тюмени',file=csv_text)

csv_text = ('order_id,date,city,drink,amount\nR-1,2027-01-05,Киров,Чай,100\n'
            'R-1,2027-01-06,Киров,Чай,120\nR-1,2027-01-06,Киров,Чай,120\n')
code = sol('14-project','file')
weak = code.replace('journal.extend(conflict_notes)', 'journal.extend(dict.fromkeys(conflict_notes))')
run('14-project','file','убраны одинаковые строки журнала',weak)
run('14-project','file','новый CSV с двумя одинаковыми конфликтами, эталон',file=csv_text)
run('14-project','file','новый CSV с двумя одинаковыми конфликтами, дедупликация журнала',weak,file=csv_text)
