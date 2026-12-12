import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const [exportFile, theoryFile, templateFile] = process.argv.slice(2);
if (!exportFile) throw new Error('usage: node expert-probes.mjs export.json [pipeline.md] [template.ipynb]');

const root = fileURLToPath(new URL('../../../', import.meta.url));
const pyDir = join(root, 'site/assets/vendor/pyodide') + '/';
const { loadPyodide } = await import(pathToFileURL(pyDir + 'pyodide.mjs').href);
const py = await loadPyodide({ indexURL: pyDir });
py.FS.writeFile('/home/pyodide/_dsc_harness.py', readFileSync(join(root, 'site/assets/harness.py'), 'utf8'));
await py.loadPackage(['pandas', 'openpyxl'], { messageCallback() {} });
py.runPython('import sys; sys.path.insert(0, "/home/pyodide"); import _dsc_harness');
const run = py.pyimport('_dsc_harness').run;
const chapter = JSON.parse(readFileSync(exportFile, 'utf8')).filter(x => x.lesson.startsWith('ch03/'));
const tasks = new Map(chapter.filter(x => x.kind === 'task').map(x => [x.lesson.slice(5) + '/' + x.id, x]));
const cases = [];
const probe = (id, name, expected, code, fixture) => cases.push({id, name, expected, code, fixture});
const author = id => tasks.get(id).solution;
const append = (id, tail) => author(id) + '\n' + tail;

const spaces = `import pandas as pd
df = pd.read_csv("clients_raw.csv")
with_spaces = [c for c, s in df.items()
               if any(isinstance(v, str) and v != v.strip() for v in s)]`;
probe('01-inspect/spaces', 'по ячейкам', true, spaces);
probe('01-inspect/spaces', 'не отличает внутренний пробел', false, spaces.replace('v != v.strip()', '" " in v'));
probe('01-inspect/spaces', 'пустая ячейка и внутренний пробел', true, spaces, {
  'clients_raw.csv': 'name,inner,code,empty\n" Анна",A B," X ",\nИван,C,,\n,,"K ",\n',
});

const mechanism = `import pandas as pd
guests = pd.read_csv("guests_churn.csv")
missing = guests["avg_check"].isna()
miss_by_app = (guests.assign(missing=missing).groupby("app")
               .agg(fraction=("missing", "mean"))["fraction"].sort_index(ascending=False))
n_missing_with_visits = (missing & guests["visits_90d"].gt(0)).sum()
mechanism = "not_applicable" if n_missing_with_visits == 0 else "check_required"`;
probe('02-missing/mechanism', 'группировка агрегатом и сравнение визитов', true, mechanism);
probe('02-missing/mechanism', 'число пропусков вместо доли', false, mechanism.replace('("missing", "mean")', '("missing", "sum")'));
probe('02-missing/mechanism', 'не проверяет визиты', false, mechanism.replace(/n_missing_with_visits = .*\nmechanism = .*/, 'mechanism = "not_applicable"'));

const reconcile = '02-missing/reconcile';
probe(reconcile, 'переставить строки с ключами', true, append(reconcile, 'by_client = by_client.iloc[::-1]'));
probe(reconcile, 'переставить только суммы', false, append(reconcile,
  'by_client.iloc[:2] = by_client.iloc[:2].to_numpy()[::-1]'));

const born = `from datetime import datetime
import pandas as pd
df = pd.read_csv("clients_raw.csv")
def one_date(value):
    if pd.isna(value):
        return pd.NaT
    try:
        return datetime.strptime(value, "%d.%m.%Y" if "." in value else "%Y-%m-%d")
    except ValueError:
        return pd.NaT
born = pd.to_datetime(df["birth_date"].map(one_date)).iloc[::-1]
n_born = born.notna().sum()`;
probe('03-types/born', 'strptime и перестановка с индексом', true, born);
probe('03-types/born', 'переставлены только значения', false, born.replace('.iloc[::-1]', '.iloc[::-1].reset_index(drop=True)'));
probe('03-types/born', 'подстановка Unix-эпохи', false, born.replaceAll('return pd.NaT', 'return datetime(1970, 1, 1)'));
probe('03-types/born', 'двусмысленные даты и невозможный день', true, born, {
  'clients_raw.csv': 'birth_date\n1990-05-04\n07.02.1991\n30.02.2002\n" "\n',
});

const excel = '03b-excel/auto-header';
probe(excel, 'обход листов справа налево', true, author(excel).replace('sheet_name=["План", "Факт"]', 'sheet_name=["Факт", "План"]'));
probe(excel, 'жёсткие номера заголовка', false, author(excel).replace('sheet[sheet[0] == "Код"].index[0]', '{"План": 3, "Факт": 4}[name]'));

const keepLast = '04-duplicates/keep-last';
probe(keepLast, 'обратный порядок c сохранением выбранных анкет', true, append(keepLast,
  'clients = clients.iloc[::-1].reset_index(drop=True)'));
probe(keepLast, 'ранняя версия вместо поздней', false, author(keepLast).replace('keep="last"', 'keep="first"'));
probe(keepLast, 'обмен телефонами между картами', false, append(keepLast,
  'clients.loc[:1, "phone"] = clients.loc[:1, "phone"].to_numpy()[::-1]'));

const drinks = '05-strings/drinks';
probe(drinks, 'корректный результат отсортирован', true, append(drinks,
  'pos = pos.sort_values(["drink", "id"]).reset_index(drop=True)'));
probe(drinks, 'одна продажа получила другой напиток', false, append(drinks,
  'pos.loc[0, "drink"] = next(name for name in sorted(menu["drink"]) if name != pos.loc[0, "drink"])'));
probe(drinks, 'удалены реквизиты продажи', false, append(drinks, 'pos = pos[["id", "drink"]]'));
probe(drinks, 'новый напиток и повтор записи', true, author(drinks), {
  'pos_december.csv': 'id;time;shop;drink;size;qty;price;discount\n1;01.12.2026 10:00;PRM-1; Амерекано;M;2;145,50;0%\n2;01.12.2026 10:01;PRM-1;Чай лимонный;M;1;150,50;0%\n2;01.12.2026 10:01;PRM-1;Чай лимонный;M;1;150,50;0%\n',
  'menu.csv': 'drink\nАмерикано\n',
});

const quartiles = '06-categories/quartiles';
probe(quartiles, 'qcut индексированных сумм в обратном порядке', true, author(quartiles).replace('.sum()\nq =', '.sum().sort_index(ascending=False)\nq ='));
probe(quartiles, 'квартиль по чекам, а не по гостям', false, author(quartiles).replace('df.groupby("client_id")["amount"].sum()', 'df.loc[df["client_id"].notna(), "amount"]'));
probe(quartiles, 'две покупки одной карты и анонимный заказ', true, author(quartiles), {
  'orders_3m.csv': 'client_id,amount\nL,60\nL,60\nM,100\nN,60\nO,20\n,999\n',
});

const flagQty = '07-anomalies/flag-qty';
probe(flagQty, 'строки с прикреплённым флагом переставлены', true, append(flagQty,
  'pos = pos.sort_values(["suspicious", "id"]).reset_index(drop=True)'));
probe(flagQty, 'строки с флагом удалены', false, append(flagQty, 'pos = pos[~pos["suspicious"]].copy()'));
probe(flagQty, 'флаги не изменены, реквизиты продаж стёрты', false, append(flagQty,
  'pos = pos[["suspicious"]]'));

const full = '08-pipeline/full';
probe(full, 'альтернативный выбор свежей анкеты', true, author(full).replace(
  'df.sort_values("signup_date")\n              .drop_duplicates(subset=["client_id"], keep="last")',
  'df.loc[df.groupby("client_id")["signup_date"].idxmax()].sort_values("signup_date")'));
probe(full, 'обрезать телефон с добавочным', false, author(full).replace('digits.where(ok).str[-10:]', 'digits.str[-10:]'));

const january = '08-pipeline/january';
probe(january, 'сохранить исходный индекс и поменять способ убрать префикс', true,
  author(january).replace('.str.removeprefix("гор.").str.removeprefix("г.")', '.str.replace(r"^г(?:ор)?[.]", "", regex=True)'));
probe(january, 'сбросить индекс', false,
  author(january).replace('.str.capitalize())', '.str.capitalize().reset_index(drop=True))'));

const guests = '09-project/guests';
probe(guests, 'порядок строк не существенен', true, append(guests, 'guests = guests.iloc[::-1].reset_index(drop=True)'));
probe(guests, 'количество чашек вместо количества заказов', false, author(guests).replace('orders=("order_id", "count")', 'orders=("qty", "sum")'));

const home = '09-project/home';
const homeByMapping = `import pandas as pd
shops = pd.read_csv("shops.csv")
order_locations = orders.shop_id.map(shops.set_index("shop_id").city)
home_locations = orders.client_id.map(clients.set_index("client_id").city)
known = order_locations.notna() & home_locations.notna()
same = known & order_locations.eq(home_locations)
home_comparable = known.sum()
home_matches = same.sum()
home_excluded = len(orders) - home_comparable
home_pct = round(100 * home_matches / home_comparable, 1)
travelers = order_locations.groupby(orders.client_id).nunique().ge(2).sum()
`;
probe(home, 'map по двум ключам вместо merge', true, homeByMapping);
probe(home, 'все заказы в знаменателе', false, homeByMapping.replace(' / home_comparable', ' / len(orders)'));
probe(home, 'нет проверки обеих географий и знаменателя', false, 'home_pct = 85.1\ntravelers = 73');
if (tasks.get(home).check.includes("need('home_comparable')")) {
  probe(home, 'в исключённых пропущены заказы без карты', false,
    homeByMapping.replace('len(orders) - home_comparable', 'orders.client_id.notna().sum() - home_comparable'));
  probe(home, 'правильный процент не подтверждает число совпадений', false,
    homeByMapping + '\nhome_matches += 1');
}

const report = '09-project/report';
probe(report, 'нормализованные итоги вычислены после перестановки заказов', true, author(report).replace(
  'clients = clean_clients(raw)\n    stats', 'clients = clean_clients(raw)\n    orders = orders.iloc[::-1]\n    stats'));
probe(report, 'вместо переданной CRM всегда исходная', false, author(report).replace(
  'clients = clean_clients(raw)\n    stats', 'clients = clean_clients(pd.read_csv("clients_raw.csv"))\n    stats'));

const summarize = py.runPython('import sys, pandas; (sys.version.split()[0], pandas.__version__)').toJs();
const kinds = Object.groupBy(chapter, x => x.kind);
console.log(JSON.stringify({environment: {node: process.version, pyodide: py.version, python: summarize[0], pandas: summarize[1]},
  coverage: Object.fromEntries([...new Set(chapter.map(item => item.lesson))].map(lesson => [lesson,
    Object.fromEntries(Object.entries(kinds).map(([kind, items]) => [kind, items.filter(x => x.lesson === lesson).length]))]))}));
for (const {id, name, expected, code, fixture} of cases) {
  const task = tasks.get(id);
  for (const f of task.files) {
    py.FS.writeFile('/home/pyodide/' + f, fixture?.[f] ?? readFileSync(join(root, 'site/data', f)));
  }
  const proxy = run(code, task.check, task.setup ?? null, false);
  const result = proxy.toJs({dict_converter: Object.fromEntries});
  proxy.destroy();
  const actual = result.check?.passed === true;
  console.log(JSON.stringify({id, name, expected, actual, message: result.check?.msg || result.error?.text || ''}));
}

for (const name of ['clients_raw.csv', 'orders_3m.csv', 'shops.csv']) {
  py.FS.writeFile('/home/pyodide/' + name, readFileSync(join(root, 'site/data', name)));
}
const template = readFileSync(templateFile ?? join(root, 'site/notebooks/ch03-project-template.ipynb'), 'utf8');
const theory = readFileSync(theoryFile ?? join(root, 'content/ch03/08-pipeline.md'), 'utf8');
const pipelineExample = theory.split('## Вся очистка анкет')[1].split('```')[1].replace(/^python\n/, '');
py.globals.set('project_template_json', template);
py.globals.set('pipeline_example', pipelineExample);
py.globals.set('project_report_code', author('09-project/report'));
py.globals.set('project_clean_code', author('08-pipeline/full'));
py.runPython(readFileSync(join(root, 'docs/course-structure/ch03/expert-project.py'), 'utf8'));
try {
  console.log(py.runPython(`import json
project_ns, clean_ns = {}, {}
exec(project_report_code, project_ns)
exec(project_clean_code, clean_ns)
json.dumps({"project": check_project(clean_ns["clean_clients"], project_ns["report"],
                                    json.loads(project_template_json), pipeline_example)}, ensure_ascii=False)`));
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
