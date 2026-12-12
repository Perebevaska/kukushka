# Глава 1. Независимая рецензия

12 декабря 2026 года. Исходная версия `c785fb0c`, рабочая редакция по экспорту `final.json`. Pyodide 314.0.7, Python 3.14.2. Сначала проверил спорные решения своим кодом в штатном [исполнителе](../../../site/assets/harness.py), затем сверил [ведомости эксперта](expert.md) и [карту методиста](methodist.md).

**Итог по проверкам.** Все 48 адресных вердиктов совпали с ожиданиями. Это 15 исходных решений, 32 варианта и [программа ученика до правок](student/before.py). У 20 из 48 запусков фактический вердикт отличается от исходной версии. В это число входят разные варианты одной ошибки и изменения условий. Оно не измеряет число дефектов или улучшение успеваемости. Набор пересекается с экспертными пробами, складывать их нельзя.

**Проверка журнала.** В [222 записях](student/attempts.jsonl) найдено 219 уникальных пар «урок, ID». Все 164 программных запуска воспроизведены с теми же вердиктами. Зачтено 161 из 161 карточки, включая 12 задач контрольной. Остальные три запуска относятся к заведомо неисправным заготовкам. Ещё 58 записей относятся к прогнозам и вопросам. В [сентябрьском файле](student/after-report.md) сходятся оба баланса, `41 = 37 + 3 + 1` и `37 = 9 + 8 + 8 + 12`. Исходная проба до изменений в эти числа не включена.

## Ученические наблюдения

| ID и решение | Свидетельство и вывод |
|---|---|
| У01 · Подтвердить разницу входов шагов 7 и 8 | В [исходной записи](student/before.md) возник вопрос о месяце пустого списка. Для функции без дат допустим только «Отчёт». В CSV с датами и нечитаемыми суммами период известен. После пояснения правильная программа по-прежнему проходит оба пустых месяца и файл только с заголовком. |
| У02 · Скорректировать оценку сложности | Ученик задумался о двух направлениях сортировки и конфликте при одинаковой сумме. [Первый код](student/before.py) уже использовал `(-pair[1], pair[0])` и различал изменение даты и дня недели. Нет основания считать это неудавшейся попыткой. Оставить пример равной частоты и сравнение первой записи со всеми последующими. Проверить через неделю на других названиях. |
| У03 · Отклонить как дефект страницы | В текстовой выдаче для `fix-quote` и `fix-name` была только фраза «Код завершился с ошибкой — сначала исправьте её (сообщение выше)». При повторе исполнитель также вернул `SyntaxError` в строке 1 и `NameError` в строке 2. [Интерфейс](../../../site/assets/lesson.js) показывает `res.error.text`. При передаче задания текстом сохранять оба поля. В `fix-return` уже зафиксирован `TypeError` строки 4. Все три сбоя воспроизводятся на заведомо сломанных заготовках. |
| У04 · Подтвердить ограничение входной пробы | В [дневнике](student/diary.md) правильно названы 3 строки, 200 ₽ по Перми, 290 ₽ по смене и `None`. Ученик отдельно отметил, что пока не уверен, как запрограммировать группировку и пропуск испорченной суммы. Сохранить возможность перейти к первому уроку и отсутствие автоматического зачёта. |
| У05 · Отклонить дополнительное обязательное упражнение без наблюдаемого сбоя | Ученик правильно определил сегмент для 599,50 ₽ и 600 ₽, выполнил контрольную, в `parse` пропустил пустые строки. Таблица накопителя, сопоставление с `CASE` и `GROUP BY` помогли объяснить действия. Возврат к памятке в уроке 12 относится к чтению теории. Для решения о темпе нужен пилот с людьми. |
| У06 · P3 · Подтвердить запрос на пробный файл | Самым трудным ученик назвал переход от готового списка к журналу. В сентябре нет конфликтов, а скрытые запуски не показывают ученику полученный текст. Дать рядом с шагом 8 небольшой CSV для добровольной проверки. Для одного ID заменить город при неизменных 90 ₽, для другого поменять 100 ₽ на 120 ₽. После смены первых записей по обоим ID выручка изменится только на 20 ₽. Ученик должен также назвать, между какими городами переместятся 90 ₽. |

**Перенос.** В [январском прогнозе](student/transfer.md) ученик до запуска назвал 300 и 340 ₽ по двум заказам, изменение среднего со 150 до 170 ₽ и обе причины запроса чеков. Сверил [первый](student/transfer-1.md) и [второй](student/transfer-2.md) отчёты. Обе суммы, баланс записей и знак разницы совпали с прогнозом. Сортировка по частоте и названию требуется уже в обязательной части проекта. В [карточке знаний](student/knowledge.md) важно сохранить оговорку ученика о необходимости сверяться с примером.

Отдельно запустил итоговую программу ученика на данных марта 2028 года. В двух файлах по четыре строки, у B нечитаемая сумма. При порядке A в 100, 120, 120 ₽ получены две конфликтующие строки и 100 ₽ выручки. При порядке 120, 100, 120 ₽ получены один конфликт, один точный повтор и 120 ₽. Направление изменения суммы при замене первой строки и ID нечитаемой суммы в обоих файлах верны. Мартовские запуски выполнял рецензент.

## Проверки и решения

| ID, приоритет и вердикт | Что воспроизвёл и как проверил правку |
|---|---|
| Э01 · P2 · Подтвердить | Условия `avg-check`, `clean`, `price-parse`, `append`, `queue`, `spread`, `manual-sum`, `two-conditions`, `ranking`, `menu` теперь называют требуемый способ. Сохранённые в [ведомости](expert-after.txt) отказы за другой способ соответствуют новым условиям. Менять прежние результаты задним числом оснований нет. |
| Р01 · P2 · Подтвердить дополнительные скрытые требования | В `total-avg` деление на 7 давало «Посчитайте сумму и количество функциями, а не вписывайте». В `print-each` два вызова, в `plan` два самостоятельных `if`, в `count-range` цикл `while`, в `07/report` точный вывод через `.format` также отклонялись. В редакции до сдачи названы функции, число вызовов, способ ветвления, цикл и f-строки. Отказы сохранились. На равенстве плана и выручки теперь отклоняется `>`. |
| Э02, М8 · P1 · Скорректировать правку | Отказ для `and(...)` со словами «Объедините два условия через and» и зачёт `>= 500` подтвердились. Если отрабатывается `and`, требование достаточно назвать. В [условии](../../../content/ch01/06-if.md) теперь также названы имена входов и смена длины. Проходят скобки без пробела, отклоняются `>= 500`, `> 504` и фиксированная длина 7. На проверке ровно 500 исключается, 501 учитывается. |
| Э03 · P1 · Скорректировать проверочный пример | Сначала вариант `prices[item]` отклонялся с фразой «Достаньте значение по ключу». На промежуточном меню проходил минимум цен или выбор второй позиции. Теперь капучино за 215 ₽ стоит первым, латте дешевле. Оба ошибочных решения отклонены, ключ в переменной принят. |
| Э04 · P1 · Скорректировать проверку вывода | В промежуточной версии поиск цифр в строке принимал `-190984` и `1909840`, но отклонял формат из [урока 3](../../../content/ch01/03-strings.md) с фразой «Вы получили итог. Выведите его после сложения двух результатов через print(total)». При проверке границ числа формат «Выручка: 190,984.00 ₽» принят. Подмена знака, лишний нуль и отсутствие вывода отклонены. |
| Р02 · P1 · Подтвердить | В `count-by` вызов одной функции в двух итерациях получал «Используйте функцию для обоих подсчётов». После проверки на двух новых списках решение проходит. В `not-number` и `zero` обработчик с одним классом в кортеже отвергался сообщениями «Ловите именно ValueError» и «Ловите ZeroDivisionError». Теперь оба варианта приняты. Целочисленное деление на ненулевом входе отклонено, 301 / 2 должно дать 150,5. |
| Э05, М9 · P1 · Подтвердить с уточнениями Э03–04 | В `loader` ответ «Не нашёл переменную orders» требовал имя вне условия. При проверке результата вызова вариант с `rows` проходит. На другом пути проверяются преобразования и сохранение повторов. |
| Э06, М7 · P1 · Расширить на `kpi` | В сентябре деление 16 370 на 37 при округлении и отбрасывании дроби даёт 442. Ошибка `//` проходила все три шага. На [суммах 100, 100, 102](../../../tools/checks/fixtures/ch01_orders_rounding.csv) ожидается 101 ₽. В `kpi`, `report` и `file` ответ 100 ₽ теперь отклоняется. В двух последних проходят все три альтернативные подписи показателей из условия. |
| Э07, М10 · P1 · Подтвердить | Раньше в октябре программа получала «Сверьте суммы конфликта O2» при верно указанных 690 и 1690 ₽. Теперь приняты «в отчёте / альтернативная сумма», «по первой записи / по другой записи», «зачтено / другая сумма». Переставленные роли отклонены. В шаге 8 названы две гарантированные пары подписей. Полноту свободного объяснения проверяет читатель. |

## Методические решения

- **М1, М2, М6 — подтвердить.** Первая подсказка `load` ведёт к обязательной задаче `total`. Ученик различил 16 820 ₽ до исключения повтора и 16 370 ₽ после него. В [собранном уроке](../../../site/ch01/09-functions.html) переход к `fix-return` идёт после объяснения возврата, к `p-func` после ветвления, к `report-line` после параметров по умолчанию. В уроке 13 названия «Битых строк» и «Нечитаемые суммы» совпадают с отчётом.
- **М3, М4 — подтвердить.** При суммах 100, 120, 120 ₽ для одного ID с прочими полями без изменений получаются два конфликта. При порядке 120, 100, 120 ₽ останутся конфликт и точный повтор. Критерий для читателя — назвать выбранную сумму, последствия перестановки и первичный чек. В [коде страницы](../../../site/assets/lesson.js) три отметки самопроверки хранятся отдельно. Из вердикта автоматики нельзя заключить, что получатель прочитал файл или коллега дал отзыв.
- **М5 — подтвердить.** В [уроке 4](../../../content/ch01/04-lists.md) пример переноса строки доступен без звёздочки. Ученик знает о пустых строках до `parse`. При разделении по переносу строки «Нижний Тагил» остаётся целым. Все 12 заданий входят в результат контрольной. По журналу ученик справился с ней самостоятельно.

## Повтор проверки

Из корня проекта выполнить команды ниже. Первый знак в выводе означает ожидание по итоговой редакции, второй — фактический вердикт. Для сравнения можно подставить сохранённый экспорт исходной версии. Второй этап исполняет только программные ответы [ученика](student/attempts.jsonl), включая намеренные запуски неисправных заготовок. Третий запускает его код на двух мартовских файлах в памяти Pyodide. Это технические повторы, они не увеличивают число самостоятельных решений. Вопросы, браузерный прогресс и время работы человека скрипт не проверяет.

```sh
.venv/bin/python tools/build.py --check --export /tmp/ch01-review.json
sed -n '/^```js$/,/^```$/p' docs/course-structure/ch01/review.md | sed '1d;$d' | node --input-type=module - /tmp/ch01-review.json
```

<details>
<summary>Исполнимые пробы Pyodide</summary>

```js
import { readFileSync as read } from 'node:fs';
import { resolve } from 'node:path';

const root = resolve('site/assets/vendor/pyodide') + '/';
const { loadPyodide } = await import(root + 'pyodide.mjs');
const py = await loadPyodide({ indexURL: root });
py.FS.writeFile('harness.py', read('site/assets/harness.py'));
py.runPython('import harness');
const run = py.pyimport('harness').run;
const student = 'docs/course-structure/ch01/student/';
const tasks = JSON.parse(read(process.argv[2])).filter(x => x.lesson.startsWith('ch01/') && x.solution);
const attempts = read(student + 'attempts.jsonl', 'utf8').trim().split('\n').map(line => JSON.parse(line));
console.log('Pyodide', py.version, 'Python', py.runPython('import platform; platform.python_version()'));
let failures = 0, count = 0;

function submit(task, code) {
  for (const name of task.files ?? []) py.FS.writeFile(name, read('site/data/' + name));
  if (py.FS.analyzePath('report.md').exists) py.FS.unlink('report.md');
  const raw = run(code, task.check, task.setup ?? null, !!task.display);
  const result = raw.toJs({ dict_converter: Object.fromEntries });
  raw.destroy();
  return result;
}

function probe(key, id, label, want, transform = x => x) {
  const task = tasks.find(x => x.lesson.startsWith('ch01/' + key) && x.id === id);
  const code = transform(task.solution);
  if (code === task.solution && label !== 'base') throw Error('Не выполнена замена ' + label);
  const { check, error } = submit(task, code);
  const ok = want === check?.passed;
  if (!ok) failures++;
  count++;
  console.log(key, id, label, want ? '+' : '-', check?.passed ? '+' : '-', check?.msg, error?.text ?? '');
}

const change = (a, b) => s => s.replace(a, b);
for (const [key, id] of [
  ['04','total-avg'], ['05','print-each'], ['06','plan'], ['06','count-range'],
  ['06','two-conditions'], ['07','report'], ['08','lookup'], ['09','fix-return'],
  ['09','count-by'], ['12','not-number'], ['12','zero'], ['13','loader'],
  ['14','kpi'], ['14','report'], ['14','file']
]) probe(key, id, 'base', true);

probe('04','total-avg','formula',false,change('len(revenue)','7'));
probe('05','print-each','extra',false,change('print(city)', 'print(city, end="")\n    print()'));
probe('06','plan','limit',false,change('>= plan:', '> plan:'));
probe('06','plan','two-if',false,change('else:', 'if revenue < plan:'));
probe('06','count-range','upper',false,change('a < 600:', 'a < 601:'));
probe('06','count-range','while',false,change(/for a in amounts:[\s\S]+/,
  'i = 0\nwhile i < len(amounts):\n    if 300 <= amounts[i] < 600:\n        count_mid += 1\n    i += 1'));
probe('06','two-conditions','limit',false,change('> 500','>= 500'));
probe('06','two-conditions','above',false,change('> 500:', '> 504:'));
probe('06','two-conditions','no-spaces',true,change('and amounts[i] > 500:', 'and(amounts[i] > 500):'));
probe('06','two-conditions','seven',false,change('range(len(cities))','range(7)'));
probe('07','report','format',false,change(/print\(f[\s\S]+/,
  'print("{:<8}{:>6}".format("Город","Чашки"))\nfor city, cups, price in sales:\n    print("{:<8}{:>6}".format(city,cups))'));
probe('08','lookup','cheapest',false,change('prices["Капучино"]','min(prices.values())'));
probe('08','lookup','second',false,change('prices["Капучино"]','list(prices.values())[1]'));
probe('08','lookup','indirect',true,change('price = prices["Капучино"]','item = "Капучино"\nprice = prices[item]'));
for (const [label, want, print] of [
  ['grouped', true, 'print(f"Выручка: {total:,.2f} ₽")'],
  ['negative', false, 'print(-total)'], ['tenfold', false, 'print(10 * total)'], ['silent', false, '']
]) probe('09','fix-return',label,want,change('print(total)',print));
probe('09','count-by','loop',true,change('drinks = count_by(orders)\ncities = count_by(order_cities)',
  'answers = []\nfor rows in [orders, order_cities]:\n    answers.append(count_by(rows))\ndrinks = answers[0]\ncities = answers[1]'));
probe('12','not-number','tuple',true,change('except ValueError:', 'except (ValueError,):'));
probe('12','zero','tuple',true,change('except ZeroDivisionError:', 'except (ZeroDivisionError,):'));
probe('12','zero','integer',false,change('revenue / orders','revenue // orders'));
probe('13','loader','rename',true,change(/\borders\b(?!\.csv)/g,'rows'));
probe('14','kpi','floor',false,change('round(revenue / n_orders)','revenue // n_orders'));
for (const id of ['report','file']) {
  probe('14',id,'floor',false,change('round(revenue / len(orders))','revenue // len(orders)'));
  probe('14',id,'allowed',true,s => s.replace('Средний чек:', 'Средний чек по принятым заказам:')
    .replace('Лучший город:', 'Город с наибольшей выручкой:')
    .replace('Топ-3 напитка по числу принятых заказов:', 'Топ-3 напитков по количеству заказов:'));
}
for (const [label, want, one, two] of [
  ['alternate',true,'в отчёте','Альтернативная сумма'], ['record',true,'по первой записи','По другой записи'],
  ['reversed',false,'другая сумма','Учтённая сумма'], ['ledger',true,'зачтено','Другая сумма']
]) probe('14','file',label,want,s => s.replace('учтена первая сумма',one).replace('Другая сумма',two));
probe('14','file','student',true,() => read(student + 'before.py','utf8'));
console.log('Адресных проб', count, 'расхождений', failures);

let replays = 0, differences = 0;
const solved = new Set();
for (const row of attempts) {
  const task = tasks.find(x => x.lesson === 'ch01/' + row.name && x.id === row.id);
  if (!task) continue;
  const { check, error } = submit(task, row.answer);
  replays++;
  if (check?.passed !== row.passed) differences++;
  if (check?.passed) solved.add(task.lesson + '/' + task.id);
  else console.log(row.name, row.id, check?.msg, error?.text ?? '');
}
console.log('Переиграно', replays, 'различий', differences, 'решено', solved.size, 'из', tasks.length);
process.exitCode = Number(failures > 0 || differences > 0 || solved.size !== tasks.length);

const program = attempts.find(x => x.name === '14-project' && x.id === 'file' && x.passed)?.answer;
if (program) {
  for (const [amounts, sum, exact, conflicts] of [[[100,120,120],100,0,2], [[120,100,120],120,1,1]]) {
    const header = 'order_id,date,city,drink,amount\n';
    const rows = amounts.map(value => 'A,2028-03-08,Тюмень,Чай,' + value + '\n').join('');
    py.FS.writeFile('orders.csv', header + rows + 'B,2028-03-08,Уфа,Кофе,—\n');
    py.FS.unlink('report.md');
    py.runPython('exec(' + JSON.stringify(program) + ', {})');
    const text = py.FS.readFile('report.md', { encoding: 'utf8' });
    console.log(text);
    for (const field of ['2028-03', 'Принято заказов: 1', 'Учтённая выручка: ' + sum + ' ₽',
      'Средний чек: ' + sum + ' ₽', 'Битых строк: 1', 'Точных повторов: ' + exact,
      'Конфликтующих строк: ' + conflicts, 'Нечитаемые суммы: B']) {
      if (!text.includes(field)) throw Error('Нет поля ' + field);
    }
  }
}
```

</details>
