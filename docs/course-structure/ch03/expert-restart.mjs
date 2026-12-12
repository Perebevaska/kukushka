import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const [exportFile] = process.argv.slice(2);
if (!exportFile) throw new Error('usage: node expert-restart.mjs export.json');

const root = fileURLToPath(new URL('../../../', import.meta.url));
const pyDir = join(root, 'site/assets/vendor/pyodide') + '/';
const { loadPyodide } = await import(pathToFileURL(pyDir + 'pyodide.mjs').href);
const py = await loadPyodide({ indexURL: pyDir });
await py.loadPackage(['pandas', 'openpyxl'], { messageCallback() {} });
const home = '/home/pyodide';
const readData = name => readFileSync(join(root, 'site/data', name));
py.FS.writeFile(`${home}/_dsc_harness.py`, readFileSync(join(root, 'site/assets/harness.py')));
py.runPython('import sys; sys.path.insert(0, "/home/pyodide"); import _dsc_harness');
const run = py.pyimport('_dsc_harness').run;

const tasks = new Map(JSON.parse(readFileSync(exportFile, 'utf8'))
  .filter(task => task.kind === 'task' && task.lesson.startsWith('ch03/'))
  .map(task => [`${task.lesson.slice(5)}/${task.id}`, task]));
const author = id => tasks.get(id).solution;

function probe(id, name, expected, code, fixture, diagnostic = false) {
  const task = tasks.get(id);
  for (const file of task.files) {
    py.FS.writeFile(`${home}/${file}`, fixture?.[file] ?? readData(file));
  }
  const result = run(code, task.check, task.setup ?? null, false);
  const { out, error, check } = result.toJs({ dict_converter: Object.fromEntries });
  result.destroy();
  console.log(JSON.stringify({ id, name, expected, actual: check?.passed === true,
    output: out.trim(), message: error?.text || check?.msg || '', diagnostic }));
}

const spaces = '01-inspect/spaces';
const numericSpaces = { 'clients_raw.csv': 'code,inner,empty\n" 123 ",A B,\n456,C,\n' };
const detectSpaces = `import pandas as pd
df = pd.read_csv('clients_raw.csv', dtype=str)
with_spaces = [col for col in df if any(isinstance(v, str) and v != v.strip() for v in df[col])]
print(with_spaces)`;
probe(spaces, 'внешние пробелы в столбце вроде числового', true, detectSpaces, numericSpaces);
probe(spaces, 'тип определён по цифрам, внешние пробелы потеряны', false,
  detectSpaces.replace(', dtype=str', ''), numericSpaces);

const mechanism = '02-missing/mechanism';
const classifyMissing = `import pandas as pd
g = pd.read_csv('guests_churn.csv')
missing = g['avg_check'].isna()
miss_by_app = missing.groupby(g['app']).mean()
n_missing_with_visits = (missing & g['visits_90d'].gt(0)).sum()
mechanism = 'not_applicable' if n_missing_with_visits == 0 else 'check_required'
print(miss_by_app.tolist(), int(n_missing_with_visits), mechanism)`;
const missingFixture = 'app,visits_90d,avg_check\n0,0,\n0,0,\n0,1,100\n1,0,\n1,2,200\n';
probe(mechanism, 'доли 2/3 и 1/2, все пропуски у гостей без покупок', true, classifyMissing,
  { 'guests_churn.csv': missingFixture });
probe(mechanism, 'те же доли, один чек потерян при наличии покупок', false, classifyMissing,
  { 'guests_churn.csv': missingFixture.replace('0,0,\n0,0,', '0,0,\n0,2,') }, true);

const book = 'zerno_finance.xlsx';
py.FS.writeFile(`${home}/${book}`, readData(book));
py.runPython(`import openpyxl
book = openpyxl.load_workbook('/home/pyodide/zerno_finance.xlsx')
for name, rows in [('План', 1), ('Факт', 3)]:
    book[name].insert_rows(1, rows)
    book[name].cell(1, 1, 'Новая служебная строка')
book.save('/home/pyodide/_shifted.xlsx')`);
const excel = '03b-excel/auto-header';
const shifted = { [book]: py.FS.readFile(`${home}/_shifted.xlsx`) };
probe(excel, 'независимо сдвинутые шапки: План +1, Факт +3', true,
  `${author(excel)}\nprint(heads, pf.loc['KZN-2'].to_dict())`, shifted);
probe(excel, 'номера из сдвинутой книги вшиты в программу', false,
  author(excel).replace('sheet[sheet[0] == "Код"].index[0]', '{"План": 4, "Факт": 7}[name]'), shifted);

const cards = { 'clients_raw.csv': `client_id,signup_date,phone,city
K-17,2026-10-12,+7 (912) 345-67-89,Казань
A-4,2026-10-09,89123456789,Москва
K-17,2026-10-12,+7 (912) 345-67-89,Казань
 k-17 ,2026-10-10,9123456789,Пермь
Z-1,2026-10-10,+7 (922) 345-67-89,Уфа
z-1,2026-09-11,89223456789,Москва
` };
const keep = '04-duplicates/keep-last';
probe(keep, 'свежая анкета стоит перед прежней, общий телефон двух карт сохранён', true,
  `${author(keep)}\nprint(clients.set_index('client_id')['city'].sort_index().to_dict())`, cards);
probe(keep, 'берёт последнюю строку без сортировки по дате', false,
  author(keep).replace('.sort_values("signup_date")', ''), cards);
const phone = '05-strings/shared-phone';
probe(phone, 'общий телефон двух карт и повторные анкеты одной карты', true, `${author(phone)}\nprint(shared)`, cards);
probe(phone, 'считает число анкет вместо числа разных карт', false,
  author(phone).replace('.nunique()', '.count()'), cards);

const quartiles = '06-categories/quartiles';
const purchase = 'client_id,amount\nL,120\nM,100\nN,60\nO,20\n,999\n';
const split = purchase.replace('L,120', 'L,60\nL,60');
const printQuartile = '\nprint(top_share)';
probe(quartiles, 'одна покупка лидирующей карты, 120 ₽', true,
  author(quartiles) + printQuartile, { 'orders_3m.csv': purchase });
probe(quartiles, 'две покупки той же карты по 60 ₽', true,
  author(quartiles) + printQuartile, { 'orders_3m.csv': split });
probe(quartiles, 'разбивает чеки при покупке в две части 54 и 66 ₽', false,
  author(quartiles).replace('df.groupby("client_id")["amount"].sum()', 'df.loc[df["client_id"].notna(), "amount"]')
    + printQuartile, { 'orders_3m.csv': purchase.replace('L,120', 'L,54\nL,66') });

const full = '08-pipeline/full';
const numericCrm = `client_id,name,gender,birth_date,city,phone,signup_date,bonus,source
A,Анна,ж,1990-01-03,Казань,0001234567,2026-01-10,-1,от друзей
B,Борис,м,1990-01-04,Казань,89123456789,2026-02-10,0,от друзей
C,Вера,ж,1990-01-05,Казань,9123456789,2026-03-10,719.5,от друзей
D,Глеб,м,1990-01-06,Казань,9123456789,2026-04-10,10000,от друзей
E,Дина,ж,1990-01-07,Казань,+7 (912) 345-67-89,2026-05-10,10001,от друзей
F,Елена,ж,1990-01-08,Казань,9123456789,2026-06-10,,от друзей
`;
py.FS.writeFile(`${home}/_numeric_crm.csv`, numericCrm);
const assertNumeric = `from io import StringIO
numeric = pd.read_csv('_numeric_crm.csv', dtype={'phone': 'string'})
assert pd.api.types.is_numeric_dtype(numeric['bonus'])
first = clean_clients(numeric)
assert first['bonus'].isna().tolist() == [True, False, False, False, True, True]
assert first['bonus'].dropna().tolist() == [0, 719.5, 10000]
assert first.loc[first['client_id'].eq('A'), 'phone'].item() == '0001234567'
reopened = pd.read_csv(StringIO(first.to_csv(index=False)), dtype={'phone': 'string'})
for input_table in (first, reopened):
    pd.testing.assert_frame_equal(first, clean_clients(input_table), check_dtype=False)
print(first['bonus'].dropna().tolist(), 'совпали после повторной очистки DataFrame и CSV')`;
probe(full, 'вызов clean_clients на новой CRM с числовыми бонусами', true,
  `${author(full)}\n${assertNumeric}`);
probe(full, 'та же CRM вместо clients_raw.csv в проверке карточки', true,
  `${author(full)}\n${assertNumeric}`, { 'clients_raw.csv': numericCrm });

const homeCity = '09-project/home';
const unknownHome = { 'orders_3m.csv': `order_id,datetime,shop_id,client_id,amount
1,2026-10-25 10:00,PRM-1,Z-PROBE,250
2,2026-10-27 10:00,KZN-1,Z-PROBE,350
3,2026-10-27 11:00,KZN-1,,300
` };
probe(homeCity, 'нет сравнимых заказов, карта купила в двух городах', true,
  `${author(homeCity)}\nprint(home_pct, travelers)`, unknownHome);
probe(homeCity, 'нулевая доля вместо пропуска при пустом знаменателе', false,
  `${author(homeCity)}\nhome_pct = 0.0\nprint(home_pct, travelers)`, unknownHome);

const report = '09-project/report';
probe(report, 'report предполагает текстовые бонусы в любой CRM', false, `${author(report)}
original_report = report
def report(raw, orders):
    raw = raw.assign(bonus=raw['bonus'].str.strip())
    return original_report(raw, orders)`);
