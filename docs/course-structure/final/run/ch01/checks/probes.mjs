import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const root = execFileSync('git', ['rev-parse', '--show-toplevel'], { encoding: 'utf8' }).trim();
const tasks = new Map(JSON.parse(readFileSync(resolve(process.argv[2] ?? 'build/tasks.json'), 'utf8'))
  .filter(task => task.kind === 'task' && task.lesson.startsWith('ch01/'))
  .map(task => [`${task.lesson}/${task.id}`, task]));
const pyDir = join(root, 'site/assets/vendor/pyodide') + '/';
const { loadPyodide } = await import(pathToFileURL(pyDir + 'pyodide.mjs').href);
const py = await loadPyodide({ indexURL: pyDir });
const cwd = '/home/pyodide';
py.FS.chdir(cwd);
py.FS.writeFile(`${cwd}/_ch01_harness.py`, readFileSync(join(root, 'site/assets/harness.py')));
py.runPython('import sys; sys.path.insert(0, "/home/pyodide"); import _ch01_harness');
const run = py.pyimport('_ch01_harness').run;

function item(id) {
  const task = tasks.get(`ch01/${id}`);
  assert.ok(task, `Не найдена карточка ${id}`);
  return task;
}

function edit(code, original, replacement) {
  assert.ok(code.includes(original), `Не найден участок исходной программы: ${original}`);
  return code.replace(original, replacement);
}

function probe(name, task, code, expected, observed = expected, csv = undefined, message = undefined) {
  for (const name of py.FS.readdir(cwd)) {
    if (name.endsWith('.csv') || name === 'report.md') py.FS.unlink(`${cwd}/${name}`);
  }
  for (const filename of task.files ?? []) {
    py.FS.writeFile(`${cwd}/${filename}`, readFileSync(join(root, 'site/data', filename)));
  }
  if (csv !== undefined) py.FS.writeFile(`${cwd}/orders.csv`, csv);
  const result = run(code, task.check, task.setup ?? null, task.display ?? false);
  const r = result.toJs({ dict_converter: Object.fromEntries });
  result.destroy();
  assert.equal(r.ok, true, `${name}: ${r.error?.text}`);
  const verdict = passed => passed ? 'зачёт' : 'отказ';
  console.log(`${name} | ожидался ${verdict(expected)} | ${verdict(r.check.passed)}${r.check.msg ? ` | ${r.check.msg}` : ''}`);
  assert.equal(r.check.passed, observed, name);
  if (message) assert.match(r.check.msg, message);
  if (csv !== undefined) {
    assert.equal(py.FS.readFile(`${cwd}/orders.csv`, { encoding: 'utf8' }), csv, name);
    return py.FS.readFile(`${cwd}/report.md`, { encoding: 'utf8' });
  }
}

console.log(`Node ${process.version}; Pyodide ${py.version}; Python ${py.runPython('sys.version.split()[0]')}`);

const parse = item('exam-1/parse');
const ownParse = String.raw`def parse_line(line):
    city, *numbers = line.split(";")
    return [city] + [int(value) for value in numbers]

text = "Пермь;412;205\nКазань;538;198\n\nТюмень;297;214\n"
records = map(parse_line, filter(str.strip, text.splitlines()))
total = sum(cups * price for city, cups, price in records)
`;
probe('parse / map и filter', parse, ownParse, true);
const unusedParse = edit(ownParse, 'records = map(parse_line, filter(str.strip, text.splitlines()))',
  'records = ((city, int(cups), int(price))\n'
  + '           for city, cups, price in (line.split(";") for line in text.splitlines() if line.strip()))');
probe('parse / правильная сумма без вызова функции', parse, unusedParse, false);

const revenueBy = item('exam-1/revenue-by');
const ownAggregation = `from collections import defaultdict

def revenue_by(orders, field):
    grouped = defaultdict(int)
    for row in orders:
        grouped[row[field]] += row["amount"]
    return dict(grouped)
`;
probe('revenue-by / defaultdict без общих накопителей', revenueBy, ownAggregation, true);
probe('revenue-by / последняя сумма вместо итога', revenueBy,
  edit(ownAggregation, 'grouped[row[field]] +=', 'grouped[row[field]] ='), false);
probe('revenue-by / группировка всегда по городу', revenueBy,
  edit(ownAggregation, 'grouped[row[field]]', 'grouped[row["city"]]'), false);

const report = item('14-project/report');
const ownReport = report.solution.replace('Средний чек:', 'Средний чек по принятым заказам —')
  .replace('Лучший город:', 'Город с наибольшей выручкой —')
  .replace('Топ-3 напитка по числу принятых заказов:', 'Топ-3 напитков по количеству заказов —');
probe('report / допустимые подписи и тире', report, ownReport, true);
probe('report / обрезание дробного среднего', report,
  edit(ownReport, 'round(revenue / len(orders))', 'int(revenue / len(orders))'), false);
probe('report / рейтинг по выручке вместо частоты', report,
  edit(ownReport, 'drinks[drink] = drinks.get(drink, 0) + 1',
    'drinks[drink] = drinks.get(drink, 0) + row["amount"]'), false);

const file = item('14-project/file');
const month = `order_id,date,city,drink,amount
A-1,2028-07-02,Пермь,Чай,?
A-1,2028-07-04,Пермь,Чай,175
B-2,2028-07-04,Казань,Кофе,250
A-1,2028-07-04,Пермь,Раф,999
B-2,2028-07-04,Казань,Кофе,250
A-1,2028-07-04,Пермь,Раф,999
C-3,2028-07-05,Казань,Латте,—
`;
const ownFile = file.solution.replace('учтена первая сумма', 'в отчёте —')
  .replace('Другая сумма', 'Альтернативная сумма —');
const full = probe('file / другой месяц, допустимые подписи', file, ownFile, true, true, month);
const dayHeader = '# Отчёт за 2028-07';
for (const line of [dayHeader, 'Принято заказов: 2', 'Учтённая выручка: 425 ₽',
  'Средний чек: 212 ₽', 'Строк в выгрузке: 7', 'Битых строк: 2', 'Дублей: 3',
  'Точных повторов: 1', 'Конфликтующих строк: 2', 'Нечитаемые суммы: A-1, C-3',
  'При перестановке строк выручка вырастет на 824 ₽', 'Полная выручка неизвестна']) {
  assert.ok(full.includes(line), line);
}
const conflictLines = text => text.split('\n').filter(line => line.startsWith('- Конфликт A-1:'));
assert.equal(conflictLines(full).length, 2);
probe('file / замена первого заказа следующим', file,
  edit(ownFile, '        first = first_by_id[order_id]',
    '        first = first_by_id[order_id]\n'
    + '        index = next(i for i, kept in enumerate(clean) if kept["order_id"] == order_id)\n'
    + '        clean[index] = row'), false, false, month);
const condensed = probe('file / одна строка журнала на два конфликта', file,
  edit(ownFile, 'journal.extend(conflict_notes)', 'journal.extend(dict.fromkeys(conflict_notes))'),
  false, true, month);
assert.equal(conflictLines(condensed).length, 1);
assert.ok(condensed.includes('Конфликтующих строк: 2'));

const robustFile = edit(ownFile, '        except ValueError:', '        except (ValueError, TypeError):');
const blankAmount = edit(month, 'C-3,2028-07-05,Казань,Латте,—', 'C-3,2028-07-05,Казань,Латте,');
const shortRow = edit(blankAmount, 'C-3,2028-07-05,Казань,Латте,', 'C-3,2028-07-05,Казань,Латте');
const blankReport = probe('file / пустое поле суммы', file, robustFile, true, true, blankAmount);
const shortReport = probe('file / отсутствующее поле суммы', file, robustFile, true, false,
  shortRow, /Проверка споткнулась: TypeError: int\(\)/);
assert.equal(blankReport, full);
assert.equal(shortReport, blankReport);
probe('report / заказы переименованы в чашки', report,
  edit(ownReport, 'Топ-3 напитков по количеству заказов', 'Топ-3 напитков по количеству чашек'), false, true);

const markup = item('11-comprehensions/markup');
const ownMarkup = markup.starter + '\nnew_prices = [round(price * 110 / 100) for price in prices]\n';
probe('markup / одно списковое включение', markup, ownMarkup, true);
probe('markup / то же решение с пояснением', markup,
  ownMarkup + '# Здесь append не нужен.\n', true, false);
const floorMarkup = edit(ownMarkup, 'round(price * 110 / 100)', 'price * 110 // 100');
probe('markup / отбрасывание дробной части', markup, floorMarkup, false, true);
py.runPython(edit(ownMarkup, '[210, 190, 260, 150]', '[199]'));
assert.equal(py.runPython('new_prices[0]'), 219);
py.runPython(edit(floorMarkup, '[210, 190, 260, 150]', '[199]'));
assert.equal(py.runPython('new_prices[0]'), 218);
console.log('markup / контроль на цене 199: округление 219, целочисленное деление 218');
