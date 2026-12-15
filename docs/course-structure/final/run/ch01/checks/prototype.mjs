import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const root = execFileSync('git', ['rev-parse', '--show-toplevel'], { encoding: 'utf8' }).trim();
const exported = JSON.parse(readFileSync(resolve(process.argv[2] ?? 'build/tasks.json'), 'utf8'));
const task = id => exported.find(entry => entry.kind === 'task' && entry.lesson === 'ch01/14-project' && entry.id === id);
const file = task('file');
assert.ok(file, 'Нет карточки ch01/14-project/file');

const pyDir = join(root, 'site/assets/vendor/pyodide') + '/';
const { loadPyodide } = await import(pathToFileURL(pyDir + 'pyodide.mjs').href);
const py = await loadPyodide({ indexURL: pyDir });
const cwd = '/home/pyodide';
py.FS.chdir(cwd);
py.FS.writeFile(`${cwd}/_check_harness.py`, readFileSync(join(root, 'site/assets/harness.py')));
py.runPython('import sys; sys.path.insert(0, "/home/pyodide"); import _check_harness');
const run = py.pyimport('_check_harness').run;

function replaceOne(text, before, after) {
  assert.equal(text.split(before).length, 2, `Ожидалось одно вхождение ${before}`);
  return text.replace(before, after);
}

function coverMissingAmount(text) {
  assert.ok(text.includes('except ValueError:'));
  return text.replaceAll('except ValueError:', 'except (ValueError, TypeError):');
}

const readAmount = "            except ValueError:\n                bad += 1";
const qualityAmount = "            except ValueError:\n                bad_ids.append(row['order_id'])";
const onlyReadCheck = replaceOne(file.check, readAmount, coverMissingAmount(readAmount));
const onlyQualityCheck = replaceOne(file.check, qualityAmount, coverMissingAmount(qualityAmount));
const bothChecks = replaceOne(onlyReadCheck, qualityAmount, coverMissingAmount(qualityAmount));
const reference = replaceOne(file.solution, '        except ValueError:', '        except (ValueError, TypeError):');
const alternate = replaceOne(file.solution, 'for row in csv.DictReader(source):',
  'for row in csv.DictReader(source, restval=""):')
  .replace('учтена первая сумма', 'в отчёте —')
  .replace('Другая сумма', 'Альтернативная сумма —');
const wrongCode = replaceOne(reference, 'int(row["amount"])', 'int(row["amount"] or 0)');

const july = `order_id,date,city,drink,amount
A-1,2028-07-02,Пермь,Чай,?
A-1,2028-07-04,Пермь,Чай,175
B-2,2028-07-04,Казань,Кофе,250
A-1,2028-07-04,Пермь,Раф,999
B-2,2028-07-04,Казань,Кофе,250
A-1,2028-07-04,Пермь,Раф,999
C-3,2028-07-05,Казань,Латте,—
`;
const march = readFileSync(new URL('../expert/transfer.csv', import.meta.url), 'utf8');
const september = readFileSync(join(root, 'site/data/orders.csv'), 'utf8');
const months = [
  { period: '2028-07', csv: july, broken: 'C-3,2028-07-05,Казань,Латте', badIds: 'A-1, C-3',
    counts: [2, 2, 3], revenue: 425, average: 212 },
  { period: '2029-03', csv: march, broken: 'M-20,2029-03-04,Томск,Какао', badIds: 'M-20',
    counts: [3, 1, 3], revenue: 302, average: 101 },
].map(month => ({
  ...month,
  empty: replaceOne(month.csv, `${month.broken},—`, `${month.broken},`),
  short: replaceOne(month.csv, `${month.broken},—`, month.broken),
}));

function probe(name, card, code, check, csv, status, message) {
  const reportPath = `${cwd}/report.md`;
  if (py.FS.analyzePath(reportPath).exists) py.FS.unlink(reportPath);
  py.FS.writeFile(`${cwd}/orders.csv`, csv);
  const result = run(code, check, card.setup ?? null, card.display ?? false);
  const verdict = result.toJs({ dict_converter: Object.fromEntries });
  result.destroy();
  const state = verdict.ok ? (verdict.check.passed ? 'зачёт' : 'отказ проверки') : 'ошибка программы';
  assert.equal(state, status, `${name}. ${verdict.error?.text ?? verdict.check.msg}`);
  assert.equal(py.FS.readFile(`${cwd}/orders.csv`, { encoding: 'utf8' }), csv, name);
  const detail = verdict.error?.text?.split('\n')[0] ?? verdict.check.msg;
  if (message) assert.match(detail, message, name);
  console.log(`${name} | ${state}${detail ? ` | ${detail}` : ''}`);
  return py.FS.analyzePath(reportPath).exists ? py.FS.readFile(reportPath, { encoding: 'utf8' }) : null;
}

function assertMonthReport(report, month) {
  const [accepted, bad, dupes] = month.counts;
  for (const line of [`# Отчёт за ${month.period}`, `Принято заказов: ${accepted}`,
    `Учтённая выручка: ${month.revenue} ₽`, `Средний чек: ${month.average} ₽`, 'Строк в выгрузке: 7',
    `Битых строк: ${bad}`, `Дублей: ${dupes}`, 'Точных повторов: 1', 'Конфликтующих строк: 2',
    `Нечитаемые суммы: ${month.badIds}.`]) {
    assert.ok(report.includes(line), line);
  }
}

const typeError = /TypeError: int\(\).*NoneType/;
console.log(`Node ${process.version}; Pyodide ${py.version}; Python ${py.runPython('sys.version.split()[0]')}`);

for (const month of months) {
  const label = month.period;
  for (const [description, check] of [['только _read_orders', onlyReadCheck],
    ['только _quality_details', onlyQualityCheck]]) {
    probe(`${label} / ${description}`, file, reference, check, month.short, 'отказ проверки', typeError);
  }
  probe(`${label} / обе функции проверки, прежний эталон`, file, file.solution, bothChecks,
    month.short, 'ошибка программы', typeError);
  for (const [description, solution] of [['эталон с расширенным except', reference],
    ['альтернатива с restval и другими подписями', alternate]]) {
    const empty = probe(`${label} / действующая проверка / ${description} / пустое поле`,
      file, solution, file.check, month.empty, 'зачёт');
    const short = probe(`${label} / действующая проверка / ${description} / отсутствующее поле`,
      file, solution, file.check, month.short, 'отказ проверки', typeError);
    assert.equal(short, empty);

    for (const [amount, csv] of [['прочерк', month.csv], ['пустое поле', month.empty],
      ['отсутствующее поле', month.short]]) {
      const report = probe(`${label} / обе функции проверки / ${description} / ${amount}`,
        file, solution, bothChecks, csv, 'зачёт');
      assert.equal(report, empty);
      assertMonthReport(report, month);
    }
  }
  for (const [amount, csv] of [['пустое поле', month.empty], ['отсутствующее поле', month.short]]) {
    probe(`${label} / неверная подстановка 0 / ${amount}`, file, wrongCode, bothChecks,
      csv, 'отказ проверки', /Проверьте поле «Принято заказов»/);
  }
}

// Изолированно проверяем, что новый месяц можно встроить в повторный запуск с сентября.
const tokens = months.map(month => [month.period + ' без разделителя суммы', month.short]);
const repeatedCheck = replaceOne(bothChecks, '_original_dir = _Path.cwd()',
  `_project_file_cases.extend(${JSON.stringify(tokens)})\n_original_dir = _Path.cwd()`);
probe('сентябрь и прежние контрольные CSV / действующая версия', file, file.solution,
  file.check, september, 'зачёт');
probe('сентябрь и повтор с двумя новыми CSV / прежний эталон', file, file.solution,
  repeatedCheck, september, 'отказ проверки', /Повторный запуск.*int\(\).*NoneType/);
for (const [label, solution] of [['эталон', reference], ['альтернатива', alternate]]) {
  probe(`сентябрь и повтор с двумя новыми CSV / ${label}`, file, solution,
    repeatedCheck, september, 'зачёт');
}

const short = months[0].short;
const load = task('load');
const robustLoad = replaceOne(load.solution, '        except ValueError:', '        except (ValueError, TypeError):');
probe('тот же CSV в шаге 1 / исправлен только код', load, robustLoad, load.check, short, 'отказ проверки', typeError);
probe('тот же CSV в шаге 1 / исправлены код и проверка', load, robustLoad,
  replaceOne(load.check, '        except ValueError:', '        except (ValueError, TypeError):'), short, 'зачёт');
const report = task('report');
const robustSetup = { ...report, setup: replaceOne(report.setup, '        except ValueError:', '        except (ValueError, TypeError):') };
probe('тот же CSV в шаге 7 / исправлена общая проверка', report, report.solution,
  coverMissingAmount(report.check), short, 'ошибка программы', typeError);
probe('тот же CSV в шаге 7 / исправлены общая проверка и подготовка clean', robustSetup, report.solution,
  coverMissingAmount(report.check), short, 'зачёт');
