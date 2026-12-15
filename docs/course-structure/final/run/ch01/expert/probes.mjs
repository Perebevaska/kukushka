import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const [exportFile] = process.argv.slice(2);
const tasks = JSON.parse(readFileSync(exportFile, 'utf8'))
  .filter(task => task.lesson.startsWith('ch01/') && task.kind === 'task');
const pyodideDir = resolve('site/assets/vendor/pyodide');
const { loadPyodide } = await import(pathToFileURL(resolve(pyodideDir, 'pyodide.mjs')));
const py = await loadPyodide({ indexURL: pyodideDir + '/' });
py.FS.writeFile('harness.py', readFileSync('site/assets/harness.py'));
py.runPython('import harness, sys');
const run = py.pyimport('harness').run;
console.log(process.version, 'Pyodide', py.version, 'Python', py.runPython('sys.version.split()[0]'));

let submissions = 0;
let discrepancies = 0;

function replace(before, after) {
  return code => {
    if (!code.includes(before)) throw Error('Нет заменяемого фрагмента ' + before);
    return code.replace(before, after);
  };
}

function probe(key, title, expected, variant, input, showOutput = false) {
  const task = tasks.find(candidate => candidate.lesson + '/' + candidate.id === 'ch01/' + key);
  if (!task) throw Error(key);
  const code = typeof variant === 'function' ? variant(task.solution) : variant;
  if (code === task.solution) throw Error('Нет отличий от эталона ' + key + '/' + title);
  for (const filename of task.files ?? []) {
    py.FS.writeFile(filename, readFileSync('site/data/' + filename));
  }
  if (input) py.FS.writeFile('orders.csv', input);
  if (py.FS.analyzePath('report.md').exists) py.FS.unlink('report.md');
  if (py.FS.analyzePath('answer.txt').exists) py.FS.unlink('answer.txt');
  const result = run(code, task.check, task.setup ?? null, !!task.display);
  const submission = result.toJs({dict_converter: Object.fromEntries});
  result.destroy();
  const actual = !!submission.check?.passed;
  submissions++;
  discrepancies += Number(actual !== expected);
  const verdict = value => value ? 'зачёт' : 'отказ';
  console.log([key, title, verdict(expected), verdict(actual),
    submission.check?.msg || submission.error?.text || ''].join('\t'));
  if (showOutput && py.FS.analyzePath('report.md').exists) {
    console.log(py.FS.readFile('report.md', {encoding: 'utf8'}));
  }
  if (showOutput && submission.out && !input) console.log(submission.out);
}

probe('01-start/one-print', 'одна команда с переносом внутри строки', true,
  String.raw`print("Открыто\nс 8:00 до 22:00")`);
probe('01-start/one-print', 'две команды при таком же выводе', false,
  'print("Открыто")\nprint("с 8:00 до 22:00")');

probe('02-numbers/growth', 'отношение индексов минус единица', true, replace('(new - old) / old', '(new / old - 1)'));
probe('02-numbers/growth', 'процент от нового месяца', false, replace('(new - old) / old', '(new - old) / new'));

probe('03-strings/sku', 'части и join', true,
  replace('f"{name[:3].upper()}-{size}-{str(year)[-2:]}"', '"-".join([name[:3].upper(), size, str(year)[-2:]])'));
probe('03-strings/sku', 'только первая буква заглавная', false, replace('name[:3].upper()', 'name[:3].capitalize()'));

probe('04-lists/median', 'два центральных после обратной сортировки', true,
  replace('sorted(revenue)', 'sorted(revenue, reverse=True)'));
probe('04-lists/median', 'только один центральный', false,
  replace('(s[mid - 1] + s[mid]) / 2', 's[mid]'));
probe('04-lists/median', 'целочисленный результат вместо дробного', false,
  replace('(s[mid - 1] + s[mid]) / 2', '(s[mid - 1] + s[mid]) // 2'));

probe('04-lists/median', 'правильный расчёт с комментарием для сверки', true,
  code => code + '\n# Центральные значения для проверки: 45100 и 47600.');

const adjacent = replace(
  'for i in range(1, len(revenue)):\n    changes.append(round((revenue[i] - revenue[i - 1]) / revenue[i - 1] * 100, 1))',
  'previous = revenue[0]\nfor today in revenue[1:]:\n    changes.append(round((today - previous) / previous * 100, 1))\n    previous = today');
probe('05-for/dod', 'переменная для предыдущего дня', true, adjacent);
probe('05-for/dod', 'сравнение каждого дня с первым', false, code => adjacent(code).replace('\n    previous = today', ''));

probe('06-if/combo', 'проверка делимости на 15', true, replace('n % 3 == 0 and n % 5 == 0', 'n % 15 == 0'));
probe('06-if/combo', 'кофе отсекает заказы комбо', false,
  replace('if n % 3 == 0 and n % 5 == 0:\n        print("комбо")\n    elif n % 3 == 0:\n        print("кофе")',
    'if n % 3 == 0:\n        print("кофе")\n    elif n % 15 == 0:\n        print("комбо")'));

probe('07-tables/from-text', 'разбивка на строки методом splitlines', true, replace('text.split("\\n")', 'text.splitlines()'));
probe('07-tables/from-text', 'цены остаются строками', false, replace('int(price)', 'price'));

const averageByCity = `orders = [["Пермь", 450], ["Казань", 320], ["Пермь", 610], ["Казань", 280],
          ["Тюмень", 500], ["Пермь", 390], ["Тюмень", 215]]
grouped = {}
for city, amount in orders:
    if city not in grouped:
        grouped[city] = []
    grouped[city].append(amount)
avg_check = {}
for city, amounts in grouped.items():
    avg_check[city] = round(sum(amounts) / len(amounts))`;
probe('08-dicts/avg-by', 'списки заказов по ключу города', true, averageByCity);
probe('08-dicts/avg-by', 'деление на число заказов сети', false,
  averageByCity.replace('len(amounts)', 'len(orders)'));

const counter = replace('counts[x] = counts.get(x, 0) + 1',
  'if x not in counts:\n            counts[x] = 0\n        counts[x] += 1');
probe('09-functions/count-by', 'инициализация только нового ключа', true, counter);
probe('09-functions/count-by', 'считаются лишь уникальные строки', false, replace('for x in items:', 'for x in set(items):'));
probe('09-functions/count-by', 'правильная функция, группы считают вручную', false, replace(
  'drinks = count_by(orders)\ncities = count_by(order_cities)',
  'drinks = {name: orders.count(name) for name in orders}\ncities = {city: order_cities.count(city) for city in order_cities}'));

const tidy = replace('    return round(revenue / orders, ndigits=2)',
  '    average = revenue / orders\n    return round(average, ndigits=2)');
probe('09b-style/tidy', 'промежуточная переменная с обычными пробелами', true, tidy);
probe('09b-style/tidy', 'перенос строки перед оператором, как в объяснении', true, replace(
  '    return round(revenue / orders, ndigits=2)',
  '    return round(\n        revenue\n        / orders,\n        ndigits=2,\n    )'));
probe('09b-style/tidy', 'потеря защиты от деления на ноль', false, replace(
  '    if orders == 0:\n        return 0\n', ''));

probe('10-tuples-sets/retained-share', 'два пересечения методом', true,
  replace('len(s & o & n)', 'len(s.intersection(o).intersection(n))'));
probe('10-tuples-sets/retained-share', 'вернулся хотя бы в одном месяце', false,
  replace('len(s & o & n)', 'len(s & (o | n))'));

probe('11-comprehensions/moving', 'окно от первого индекса', true,
  replace('revenue[i - 2:i + 1]) / 3) for i in range(2, len(revenue))', 'revenue[i:i + 3]) / 3) for i in range(len(revenue) - 2)'));
probe('11-comprehensions/moving', 'неполные окна в хвосте', false,
  replace('revenue[i - 2:i + 1]) / 3) for i in range(2, len(revenue))', 'revenue[i:i + 3]) / 3) for i in range(len(revenue))'));

probe('12-errors/error-report', 'отдельные ветви обработки', true, replace(
  '    except (ValueError, ZeroDivisionError) as e:\n        name = type(e).__name__\n        errors[name] = errors.get(name, 0) + 1',
  '    except ValueError:\n        errors["ValueError"] = errors.get("ValueError", 0) + 1\n    except ZeroDivisionError:\n        errors["ZeroDivisionError"] = errors.get("ZeroDivisionError", 0) + 1'));
probe('12-errors/error-report', 'все ошибки записаны как ошибки значения', false,
  replace('name = type(e).__name__', 'name = "ValueError"'));

probe('13-files/weekdays', 'сначала сумма по дате, затем объединение одинаковых дней недели', true,
  code => code.replace('by_weekday = {}', 'by_date = {}').replace(
    'day = dt.date.fromisoformat(row["date"]).weekday()\n        by_weekday[day] = by_weekday.get(day, 0) + amount',
    'date = dt.date.fromisoformat(row["date"])\n        by_date[date] = by_date.get(date, 0) + amount\nby_weekday = {}\nfor date, amount in by_date.items():\n    day = date.weekday()\n    by_weekday[day] = by_weekday.get(day, 0) + amount'));
probe('13-files/weekdays', 'сумма по календарному дню вместо дня недели', false,
  replace('.weekday()', '.day'));

const parse = replace('for line in text.split("\\n"):', 'for line in text.splitlines():');
probe('exam-1/parse', 'splitlines и вызов parse_line в цикле', true, parse);
probe('exam-1/parse', 'повторный разбор полей в обход parse_line', false, replace(
  'city, cups, price = parse_line(line)', 'city, cups, price = line.split(";")\n        cups, price = int(cups), int(price)'));
probe('exam-1/parse', 'тот же правильный расчёт внутри отдельной функции', true,
  code => code.slice(0, code.indexOf('total = 0')) + `def total_revenue(text):
    total = 0
    for line in text.splitlines():
        if line.strip():
            city, cups, price = parse_line(line)
            total += cups * price
    return total

total = total_revenue(text)
print(total)`, undefined, true);
probe('exam-1/revenue-by', 'setdefault и прибавление по заданному ключу', true,
  `def revenue_by(orders, field):
    revenue = {}
    for order in orders:
        group = order[field]
        revenue.setdefault(group, 0)
        revenue[group] += order['amount']
    return revenue`);
probe('exam-1/revenue-by', 'счётчик заказов вместо выручки', false,
  replace('o["amount"]', '1'));

const newMonth = readFileSync('docs/course-structure/final/run/ch01/expert/transfer.csv');
probe('14-project/report', 'валюта словами, порядок полей обратный', true, code => code
  .replace(' + " ₽"', ' + " рублей"')
  .replace('return "\\n".join(lines)', 'return "\\n".join(lines[:1] + lines[:0:-1])'));
probe('14-project/report', 'средний чек вниз вместо округления', false,
  replace('round(revenue / len(orders))', 'revenue // len(orders)'));
probe('14-project/report', 'числа по заказам подписаны как число чашек', false,
  replace('по числу принятых заказов: {drink_line}', 'по числу чашек: {drink_line}'));
probe('14-project/file', 'отдельные накопители и перестановка полей, март', true, code => code
  .replace(' + " ₽"', ' + " рублей"')
  .replace('return "\\n".join(lines)', 'return "\\n".join(lines[:1] + lines[:0:-1])')
  .replace('if row == first:', 'if all(row[key] == first[key] for key in row):'), newMonth, true);
probe('14-project/file', 'сравнение конфликтов только по сумме', false, replace(
  'if row == first:', 'if row["amount"] == first["amount"]:'), newMonth);
probe('14-project/file', 'дописать отчёт вместо перезаписи', false, replace(
  'open("report.md", "w"', 'open("report.md", "a"'), newMonth);
probe('14-project/file', 'одна строка журнала для двух конфликтующих записей с одинаковыми полями', false,
  replace('journal.extend(conflict_notes)', 'journal.extend(dict.fromkeys(conflict_notes))'), newMonth, true);
const shortRow = newMonth.toString('utf8').replace('M-20,2029-03-04,Томск,Какао,—', 'M-20,2029-03-04,Томск,Какао');
probe('14-project/file', 'отсутствующее последнее поле суммы пропущено и записано в журнал', true,
  replace('except ValueError:', 'except (ValueError, TypeError):'), shortRow, true);
console.log('Проб:', submissions, 'расхождений:', discrepancies);
process.exitCode = Number(discrepancies > 0);
