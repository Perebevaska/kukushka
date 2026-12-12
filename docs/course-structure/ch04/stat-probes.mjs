import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = fileURLToPath(new URL('../../../', import.meta.url));
const tasks = new Map(JSON.parse(readFileSync(process.argv[2], 'utf8'))
  .filter(x => x.lesson.startsWith('ch04/') && x.solution)
  .map(x => [x.lesson.slice(5) + '/' + x.id, x]));
const cases = [];
const probe = (id, name, expected, code, fixture) => cases.push({id, name, expected, code, fixture});
const original = new Map(JSON.parse(readFileSync(new URL('./before-export.json', import.meta.url), 'utf8'))
  .filter(x => x.solution).map(x => [x.lesson.slice(5) + '/' + x.id, x]));
const author = id => original.get(id).solution;
const tail = (id, name, expected, extra) => probe(id, name, expected, author(id) + '\n' + extra);
const replace = (id, name, expected, src, dst, fixture) => {
  const code = author(id).replace(src, dst);
  if (code === author(id)) throw Error('Нет исходного фрагмента ' + id);
  probe(id, name, expected, code, fixture);
};

const five = '02-histograms/five-min';
replace(five, 'явные границы', true, 'bins=24, range=(0, 120)', 'bins=range(0,121,5), histtype="step"');
replace(five, 'одна доставка перенесена с 30 на 29 минут', false, 'ax.hist(t,', 't = t.copy()\nt.loc[t[t == 30].index[0]] = 29\nax.hist(t,');
const poisson = '02b-shape/poisson-day';
tail(poisson, 'обратный порядок дат и k', true, 'per_day = per_day.iloc[::-1]\ntable = table.iloc[::-1]');
tail(poisson, 'сдвиг дат', false, 'per_day.index += pd.Timedelta(days=1)');
replace(poisson, 'раннее округление', false, 'mean ** j * math.exp(-mean)', 'lam ** j * math.exp(-lam)');
const day = '02b-shape/weekday-sqrt';
tail(day, 'сохранить номера дней при сортировке', true, 'steps = steps.iloc[::-1]');
tail(day, 'сдвиг номеров дней', false, 'steps.index = range(1,8)');
const slow = '03-boxplots/slow';
tail(slow, 'порядок доставок', true, 'ok = ok.iloc[::-1]');
tail(slow, 'сдвиг метки на одну строку', false, 'ok["slow"] = ok["slow"].shift(1, fill_value=False)');
const sigma = '03b-sigma/sigma-shops';
const shops = 'shop_id,actual_min\nA,16\nA,28\nA,10\nA,22\nA,24\nA,-12\nB,16\nB,28\nB,10\nB,22\nB,24\nB,-14\n';
probe(sigma, 'доли из округлённых стандартных отклонений', true, author(sigma) + '\nshops = shops.iloc[::-1]', shops);
probe(sigma, 'округление только в конце', false, author(sigma).replaceAll('.std().round(1)', '.std()') + '\nshops = shops.round(1)', shops);
const two = '03b-sigma/two-sigma';
replace(two, 'выборочное стандартное отклонение', true, 's.std()', 's.var(ddof=1)**0.5');
replace(two, 'генеральное вместо выборочного', false, 's.std()', 's.std(ddof=0)');
const snow = '04-slices/share-snow';
tail(snow, 'переставить строки и столбцы', true, 'ct = ct.iloc[::-1, ::-1]');
tail(snow, 'подменить подписи курьеров', false, 'ct.index = ct.index[::-1]');
replace(snow, 'доли по курьеру', false, 'normalize="columns"', 'normalize="index"');
const weeks = '05-time/full-weeks';
const period = 'created,actual_min,promised_min\n' +
 [7,7,7,8,9,10,11,12,13,14,15,16,17,18,19].map((d,i)=>'2026-09-'+String(d).padStart(2,'0')+' 12:00,'+(i<3?35:30)+',30\n').join('');
replace(weeks, 'разные веса дней и неполная неделя', true, /days = s\.resample.*\n/, 'days = s.resample("W")["late"].apply(lambda v: v.index.normalize().nunique())\n', period);
replace(weeks, 'среднее дневных долей', false, 's.resample("W")["late"].mean()', 's.resample("D")["late"].mean().resample("W").mean()', period);
const matrix = '06-correlation/matrix';
tail(matrix, 'обе оси переставлены с ключами', true, 'cm = cm.iloc[::-1,::-1]');
tail(matrix, 'обе оси переименованы без данных', false, 'cm.columns = cm.columns[::-1]\ncm.index = cm.index[::-1]');
const corr = '06-correlation/confounder';
tail(corr, 'выбор по максимальному модулю', true, 'max_within = r_within[max(r_within,key=lambda k: abs(r_within[k]))]');
tail(corr, 'знак потерян при сравнении по модулю', false, 'max_within = -max_within');
const rank = '06-correlation/spearman';
replace(rank, 'ранги с одинаковыми средними местами', true, 'd["distance_km"].rank()', 'd["distance_km"].rank(method="average")');
tail(rank, 'разность округлённых', false, 'diff = round(r_spearman - r_pearson, 2)');
const bins = '06-correlation/binned';
tail(bins, 'таблица с ключами от последнего интервала', true, 'bins_t = bins_t.iloc[::-1]');
tail(bins, 'численность вместо медиан', false, 'ax.lines[0].set_ydata(bins_t["n"].to_numpy())');
tail(bins, 'ошибочная подпись корзин', false, 'bins_t.index = bins_t.index[::-1]');
const delay = '08-eda/delay-bins';
tail(delay, 'обратный порядок корзин', true, 'by_delay = by_delay.iloc[::-1]');
tail(delay, 'подмена только подписей корзин', false, 'by_delay.index = by_delay.index[::-1]');
const comparison = '08-eda/simpson';
const compare = original.get(comparison).starter + `
a = t.loc[t.shop == "A"].set_index("route")
b = t.loc[t.shop == "B"].set_index("route")
a_better_everywhere = ((a.late / a.n) < (b.late / b.n)).all()
a_better_total = a.late.sum()/a.n.sum() < b.late.sum()/b.n.sum()`;
probe(comparison, 'сравнить по ключам фильтрами pandas', true, compare);
replace(comparison, 'среднее без весов', false, 'total = s["late"] / s["n"]', 'total = t.groupby("shop")["pct"].mean()');
const ratings = '09-project/ratings';
replace(ratings, 'отношение двух счётчиков', true, '(r10.dropna() <= 3).mean()', '(r10 <= 3).sum()/r10.count()');
replace(ratings, 'знаменатель из всех доставок группы', false, 'r10.dropna()', 'r10');
const own = '09-project/own';
tail(own, 'другая последовательность находок', true, 'findings.reverse()');
tail(own, 'повторить один признак', false, 'findings[1] = findings[0].copy()');
const report = '09-project/report';
replace(report, 'выбор лидера через сортировку', true, '.mean().idxmax() if len(ok)', '.mean().sort_values(ascending=False,kind="stable").index[0] if len(ok)');
replace(report, 'фиксированный тип курьера', false, /leader = .* if len\(ok\)/, 'leader = "пеший" if len(ok)');
replace(report, 'нулевое время без подгруппы', false, 'if len(selected30) else None', 'if len(selected30) else 0');

const stacked = '04-slices/stacked';
tail(stacked, 'порядок погоды', true, 'ct = ct.iloc[:,::-1]');
tail(stacked, 'подмена месяцев', false, 'ct.index = ct.index[::-1]');
const heat = '04-slices/heatmap';
tail(heat, 'размеры по ключам', true, 'n = n.iloc[::-1,::-1]');
tail(heat, 'подмена часов в n', false, 'n.columns = n.columns[::-1]');
tail(heat, 'подмена значений pv', false, 'pv = 1 - pv');
const idx = '05-time/index100';
tail(idx, 'перестановка городов по ключам', true, 'idx = idx.iloc[:,::-1]');
tail(idx, 'сдвиг дат', false, 'idx.index += pd.Timedelta(days=7)');
const pyDir = join(root, 'site/assets/vendor/pyodide') + '/';
const { loadPyodide } = await import(pathToFileURL(pyDir + 'pyodide.mjs').href);
const py = await loadPyodide({ indexURL: pyDir });
py.FS.writeFile('/home/pyodide/_dsc_harness.py', readFileSync(join(root, 'site/assets/harness.py'), 'utf8'));
await py.loadPackage(['pandas', 'matplotlib'], { messageCallback() {} });
py.runPython('import sys; sys.path.insert(0, "/home/pyodide"); import _dsc_harness');
const run = py.pyimport('_dsc_harness').run;
for (const id of new Set(cases.map(c=>c.id))) probe(id, 'эталон', true, tasks.get(id).solution);
let n = 0;
for (const c of cases) {
  const task = tasks.get(c.id);
  for (const f of task.files) py.FS.writeFile('/home/pyodide/' + f, f==='deliveries.csv' && c.fixture ? c.fixture : readFileSync(join(root, 'site/data', f)));
  const r = run(c.code, task.check, task.setup || null, !!task.display);
  const result = r.toJs({dict_converter: Object.fromEntries});
  r.destroy();
  const actual = !!result.check?.passed;
  const message = result.error?.text || result.check?.msg || '';
  if (c.expected !== actual || !result.ok) n++;
  console.log(JSON.stringify({...c,actual,message,error: result.error?.type || null}));
}
console.error('Pyodide', py.version, 'проб', cases.length, 'расхождений или ошибок', n);
process.exit(n ? 1 : 0);
