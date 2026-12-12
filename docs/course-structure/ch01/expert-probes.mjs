// Из корня: node docs/course-structure/ch01/expert-probes.mjs /tmp/tasks.json
import { readFileSync } from 'node:fs';
import { loadPyodide } from '../../../site/assets/vendor/pyodide/pyodide.mjs';
import { resolve } from 'node:path';
// --before соответствует формулировкам c785fb0c. Десять упражнений
// раньше допускали любой метод, теперь прямо просят указанный инструмент.
const before = process.argv.includes('--before');
const tasks = JSON.parse(readFileSync(process.argv[2], 'utf8'))
  .filter(t => t.lesson.startsWith('ch01/') && t.kind === 'task');
const py = await loadPyodide({indexURL:resolve('site/assets/vendor/pyodide')+'/'});
py.FS.writeFile('harness.py',readFileSync('site/assets/harness.py'));
py.runPython('import sys; sys.path.insert(0,"/home/pyodide"); import harness');
const run = py.pyimport('harness').run;
console.log(process.version, 'Pyodide', py.version, 'Python', py.runPython('sys.version.split()[0]'));
let n = 0, diff = 0;
function probe(id, label, expected, code, csv) {
  const matches = tasks.filter(t => (t.lesson+'/'+t.id).endsWith('/'+id));
  if (matches.length !== 1) throw Error(id);
  const [task] = matches;
  const program = typeof code === 'function' ? code(task.solution) : code ?? task.solution;
  if (code && program === task.solution) throw Error('Нет изменения: '+label);
  for (const f of task.files ?? []) py.FS.writeFile(f, readFileSync('site/data/'+f));
  if (csv) py.FS.writeFile('orders.csv',csv);
  if (py.FS.analyzePath('report.md').exists) py.FS.unlink('report.md');
  const result = run(program,task.check,task.setup ?? null,false);
  const r = result.toJs({dict_converter:Object.fromEntries});
  result.destroy();
  const passed = !!r.check?.passed;
  n++;
  if (passed !== expected) diff++;
  console.log([id, label, expected?'+':'-', passed?'+':'-', r.check?.msg || r.error?.text || ''].join('\t').trimEnd());
  if (csv && py.FS.analyzePath('report.md').exists) console.log(py.FS.readFile('report.md',{encoding:'utf8'}));
}
const edit = (a,b) => s => s.replace(a,b);
probe('receipt','цены из переменных',true,`a = 210
b = 260
print("Латте", a)
print("Раф", b)
print("Итого:", a+b)`);
probe('receipt','цена вписана вручную',false,`print("Латте 210")
print("Раф 260")
print("Итого: 470")`);
probe('avg-check','формат и приведение к float',before,edit('round(revenue / orders, 2)', 'float(f"{revenue / orders:.2f}")'));
probe('avg-check','округлён лишь вывод',false,s=>s.replace('round(revenue / orders, 2)','revenue / orders').replace('print(avg_check)','print(round(avg_check, 2))'));
probe('clean','два края строки',before,edit('.strip()', '.lstrip().rstrip()'));
probe('price-parse','пробелы через split',before,edit('price_text.replace(" ", "")','"".join(price_text.split())'));
probe('price-parse','потеря копеек',false,(s=>s.replace('price = float','price = int(float')+')'));
probe('append','добавление через extend',before,edit('append("Тюмень")','extend(["Тюмень"])'));
probe('queue','два append',before,edit('queue.extend(["Мокко", "Чай"])','queue.append("Мокко")\nqueue.append("Чай")'));
probe('spread','разница крайних значений',before,edit('max(revenue) - min(revenue)', 'sorted(revenue)[-1] - sorted(revenue)[0]'));
probe('04-lists/top3','сортировка копии по возрастанию',true,s=>s.split('\n')[0]+'\ntop3 = sorted(revenue)[-1:-4:-1]');
probe('04-lists/top3','сортировка исходника',false,s=>s.split('\n')[0]+'\nrevenue.sort(reverse=True)\ntop3 = revenue[:3]');
probe('manual-sum','цикл while',before,edit('for r in revenue:\n    total += r','i = 0\nwhile i < len(revenue):\n    total += revenue[i]\n    i += 1'));
probe('enumerate','индекс плюс единица',true,`menu = ["Латте", "Капучино", "Раф"]
for i, item in enumerate(menu):
    print(f"{i+1}. {item}")`);
probe('enumerate','без требуемого enumerate',false,`menu = ["Латте", "Капучино", "Раф"]
for i in range(len(menu)):
    print(f"{i+1}. {menu[i]}")`);
probe('two-conditions','два if',before,edit(' and amounts[i] > 500:\n        perm_big', ':\n        if amounts[i] > 500:\n            perm_big'));
probe('segment','в обратном порядке',true,`avg_check = 600
if avg_check >= 600:
    segment = "высокий"
elif avg_check >= 300:
    segment = "средний"
else:
    segment = "низкий"`);
probe('segment','потеря 599,50',false,edit('avg_check < 600','avg_check <= 599'));
probe('weighted','два суммирования',true,s=>s.split('total_revenue =')[0]+'avg_price = round(sum(n*p for c,n,p in sales) / sum(n for c,n,p in sales),2)');
probe('weighted','среднее цен',false,s=>s.split('total_revenue =')[0]+'avg_price = sum(p for c,n,p in sales)/len(sales)');
probe('lookup','название хранится в переменной',true,edit('price = prices["Капучино"]','drink = "Капучино"\nprice = prices[drink]'));
probe('lookup','другой напиток',false,edit('price = prices["Капучино"]','price = prices["Раф"]'));
probe('fix-return','промежуточное значение',true,edit('return cups * price', 'subtotal = cups * price\n    return subtotal'));
probe('fix-return','не выведен итог',false,edit('print(total)',''));
probe('review','номера в другом порядке',true,'bad = [5,3,2]');
probe('review','двойная претензия к имени',false,'bad = [2,3,4,5]');
probe('dupes','список и множество',true,(s=>s.replace('repeated = set()','repeated = []').replace('repeated.add(i)','if i not in repeated: repeated.append(i)')));
probe('dupes','лишние строки вместо повторяемых ID',false,s=>s.replace('repeated = set()','repeated = []').replace('repeated.add(i)','repeated.append(i)'));
probe('ranking','метод sort',before,edit('ranking = [row[0] for row in sorted(sales, key=lambda row: row[1], reverse=True)]','sales.sort(key=lambda row: -row[1])\nranking = [row[0] for row in sales]'));
probe('ranking','обратное направление',false,edit('reverse=True','reverse=False'));
probe('bad-lines','другая нумерация с поправкой',true,s=>s.replace('), 1):','), 0):').replace('append(n)','append(n+1)'));
probe('bad-lines','с нуля',false,edit('append(n)','append(n-1)'));
probe('menu','Path.read_text',before,`from pathlib import Path
menu = [s.strip() for s in Path('menu.txt').read_text(encoding='utf-8').splitlines() if s.strip()]`);
// Проверки того же навыка другим способом с соблюдением уточнённого метода.
probe('avg-check','именованный аргумент',true,edit('round(revenue / orders, 2)','round(revenue / orders, ndigits=2)'));
probe('clean','другая нормализация',true,edit('.title()', '.capitalize()'));
probe('clean','регистр сохранён',false,edit('.title()', ''));
probe('price-parse','обратный порядок замен',true,edit('.replace(" ", "").replace(",", ".")','.replace(",", ".").replace(" ", "")'));
probe('append','город из переменной',true,edit('cities.append("Тюмень")','city = "Тюмень"\ncities.append(city)'));
probe('append','присвоен ответ append',false,edit('cities.append','cities = cities.append'));
probe('queue','список добавлений задан отдельно',true,edit('queue.extend(["Мокко", "Чай"])','incoming = ["Мокко", "Чай"]\nqueue.extend(incoming)'));
probe('queue','последний вместо первого',false,edit('queue.pop(0)','queue.pop()'));
probe('spread','разница по переменным',true,edit('spread = max(revenue) - min(revenue)','low = min(revenue)\nhigh = max(revenue)\nspread = high - low'));
probe('spread','перепутан знак',false,edit('max(revenue) - min(revenue)','min(revenue) - max(revenue)'));
probe('manual-sum','индексы',true,edit('for r in revenue:\n    total += r','for i in range(len(revenue)):\n    total += revenue[i]'));
probe('manual-sum','накопитель сбрасывается',false,edit('total += r','total = r'));
probe('two-conditions','условие на двух строках',true,edit('if cities[i] == "Пермь" and amounts[i] > 500:', 'if (cities[i] == "Пермь"\n            and amounts[i] > 500):'));
probe('two-conditions','включено 500 ₽',false,edit('amounts[i] > 500','amounts[i] >= 500'));
probe('lookup','ответ вписан после присваивания',false,s=>s+'\nprice = 190');
probe('ranking','сортировка по отрицательной выручке',true,edit('row: row[1], reverse=True','row: -row[1]'));
probe('menu','чтение целиком',true,`with open("menu.txt", encoding="utf-8") as f:
    menu = [s.strip() for s in f.read().splitlines() if s.strip()]`);
probe('menu','пустая строка сохранена',false,`with open("menu.txt", encoding="utf-8") as f:
    menu = [s.strip() for s in f]`);
for (const id of ['revenue-by','loader','dedupe','14-project/report','file']) probe(id,'автор',true);
const group = `def revenue_by(orders, field):
    sums = {}
    for row in orders:
        if row[field] not in sums:
            sums[row[field]] = 0
        sums[row[field]] += row["amount"]
    return sums`;
probe('revenue-by','ветка без get',true,group);
probe('revenue-by','ключ всегда city',false,group.replaceAll('row[field]', 'row["city"]'));
probe('revenue-by','последняя сумма',false,group.replace('+=','='));
probe('revenue-by','пустой список возвращает None',false,group.replace('return sums','if orders: return sums'));
const reader = `import csv
from datetime import date
def load_orders(path):
    result = []
    with open(path, newline='', encoding='utf8') as f:
        rows = csv.reader(f)
        fields = next(rows)
        for values in rows:
            row = dict(zip(fields, values))
            try:
                row['amount'] = int(row['amount'])
            except ValueError:
                continue
            row['date'] = date.fromisoformat(row['date'])
            result.append(row)
    return result
orders = load_orders('orders.csv')
avg_check = round(sum(row['amount'] for row in orders) / len(orders))`;
probe('loader','csv.reader и zip',true,reader);
probe('loader','локальное имя rows вместо orders',true,reader.replaceAll(/\borders\b(?!\.csv)/g,'rows'));
probe('loader','фиксированный путь',false,reader.replace('open(path','open("orders.csv"'));
probe('loader','удаление повторов при чтении',false,reader.replace('result.append(row)','if row not in result: result.append(row)'));
probe('dedupe','первый заказ по ключу',true,`groups = {}
for row in orders:
    if row["order_id"] not in groups:
        groups[row["order_id"]] = row
clean = list(groups.values())
n_dupes = len(orders) - len(clean)`);
probe('dedupe','последняя версия',false,`clean = list({r["order_id"]: r for r in orders}.values())
n_dupes = len(orders) - len(clean)`);
const report = '14-project/report';
probe(report,'свободный порядок, подпись, тире',true,s=>s.replace('Средний чек:', 'Средний чек по принятым заказам —').replace('join(lines)','join([lines[0]] + lines[:0:-1])'));
probe(report,'сентябрь навсегда',false,edit('orders[0]["date"].isoformat()[:7]', '"2026-09"'));
probe(report,'ошибка округления вниз',false,edit('round(revenue / len(orders))','revenue // len(orders)'));
probe(report,'лидер по частоте',false,edit('max(by_city, key=by_city.get)','max(by_city, key=lambda city: sum(row["city"] == city for row in orders))'));
probe(report,'неверная подпись топа',false,edit('по числу принятых заказов','по сумме заказов'));
probe('file','режим добавления',false,edit('open("report.md", "w"', 'open("report.md", "a"'));
probe('file','ошибка округления вниз',false,edit('round(revenue / len(orders))','revenue // len(orders)'));
probe('file','идентификация дубля только по сумме',false,edit('if row == first:', 'if row["amount"] == first["amount"]:'));
probe('file','пропущены пояснения о перестановке и проверке',true,edit('" ".join(note)', '" ".join(note[:2])'));
probe('file','альтернатива через запятую',true,edit('₽.",\n                f"Другая сумма','₽, другая сумма'));
probe('file','синонимы в подписях',true,s=>s.replace('учтена первая сумма','в отчёте').replace('Другая сумма','Альтернативная сумма'));
probe('file','суммы переставлены',false,s=>s.replace("первая сумма {first['amount']}","первая сумма {row['amount']}").replace("Другая сумма {row['amount']}","Другая сумма {first['amount']}"));
const header = 'order_id,date,city,drink,amount\n';
const base = 'X-7,2028-07-04,Омск,Чай,175\n';
const change = 'X-7,2028-07-04,Омск,Раф,999\n';
const tail = 'X-8,2028-07-03,Киров,Морс,—\nX-9,2028-07-04,Уфа,Кофе,202\n';
probe('file','одинаковые цены, спорный напиток',true,null,header+base+change.replace('999','175'));
probe('file','сначала 175',true,null,header+base+change+base+tail);
probe('file','сначала 999',true,null,header+change+base+base+tail);
console.log('Всего',n,'расхождений',diff);
process.exitCode = Number(diff > 0);
