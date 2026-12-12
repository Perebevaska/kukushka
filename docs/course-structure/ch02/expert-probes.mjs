import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const site = new URL('../../../site/', import.meta.url);
const runtime = new URL('assets/vendor/pyodide/', site);
const { loadPyodide } = await import(new URL('pyodide.mjs', runtime));
const exportFile = process.argv[2];
if (!exportFile) throw new Error('node expert-probes.mjs EXPORT.json');
const cards = new Map(JSON.parse(readFileSync(exportFile, 'utf8'))
  .filter(({ lesson, kind }) => lesson.startsWith('ch02/') && kind === 'task')
  .map(card => [`${card.lesson.slice(5)}/${card.id}`, card]));
const py = await loadPyodide({ indexURL: fileURLToPath(runtime) });
const cwd = '/home/pyodide/';
const harness = readFileSync(new URL('assets/harness.py', site));
py.FS.writeFile(cwd + '_dsc_harness.py', harness);
await py.loadPackage(['pandas', 'duckdb'], { messageCallback() {}, errorCallback() {} });
const grade = py.pyimport('_dsc_harness').run;
console.log(py.runPython(`import sys, pandas, duckdb, sqlite3\nstr((sys.version.split()[0], pandas.__version__, duckdb.__version__, sqlite3.sqlite_version))`));
console.log(`Node ${process.version} | Pyodide ${py.version}`);

let mismatches = 0;
async function probe(id, name, expected, code, { files = {}, runOnly = false } = {}) {
  const card = cards.get(id);
  if (!card) throw new Error(`Unknown card ${id}`);
  const source = typeof code === 'function' ? code(card) : code;
  for (const file of card.files) {
    py.FS.writeFile(cwd + file, files[file] ?? readFileSync(new URL(`data/${file}`, site)));
  }
  await py.loadPackagesFromImports([card.setup, source, card.check].join('\n'), { messageCallback() {}, errorCallback() {} });
  const result = grade(source, runOnly ? 'pass' : card.check, card.setup, card.display);
  const { ok, check, out, error, display } = result.toJs({ dict_converter: Object.fromEntries });
  result.destroy();
  const shown = display?.html || display?.text || out;
  const accepted = runOnly ? ok && /cost_s/.test(shown) && /category/.test(shown) : check?.passed === true;
  if (accepted !== expected) mismatches++;
  const feedback = error?.text || check?.msg || (runOnly && accepted ? 'Выведена таблица с category и cost_s.' : out || 'Верно!');
  console.log(JSON.stringify({ id, name, expected, accepted, feedback }));
}

const solution = card => card.solution;
const append = source => card => `${card.solution}\n${source}`;
const change = (pattern, replacement) => card => {
  if (!card.solution.includes(pattern)) throw new Error(`Unmatched mutation ${pattern} in ${card.lesson}/${card.id}`);
  return card.solution.replace(pattern, replacement);
};

await probe('01-dataframe/load', 'shape after parsing datetime and row reorder', true, append(`df['datetime'] = pd.to_datetime(df['datetime'])\ndf = df.iloc[::-1]`));
await probe('01-dataframe/load', 'usecols guessed to include only the ID', false, change('"orders_3m.csv")', '"orders_3m.csv", usecols=["order_id"])'));
await probe('02-select/loc', 'correct rows reordered', true, append('large = large.iloc[::-1]'));
await probe('02-select/loc', 'first order repeated in place of another', false, append('large.iloc[1] = large.iloc[0]'));
await probe('04-groupby/avg-of-avg', 'means computed with SQL', true, `import duckdb\nimport pandas as pd\nd = pd.read_csv('orders_3m.csv').dropna(subset=['client_id'])\nclient_avg = duckdb.sql('SELECT ROUND(AVG(m), 1) FROM (SELECT AVG(amount) AS m FROM d GROUP BY client_id)').fetchone()[0]\norder_avg = duckdb.sql('SELECT ROUND(AVG(amount), 1) FROM d').fetchone()[0]`);
await probe('04-groupby/avg-of-avg', 'unweighted mean reused for the order-level mean', false, append('order_avg = client_avg'));
await probe('04a-guest-metrics/repeat', 'month expressed by inclusive start and exclusive end', true, change('df["datetime"].str.startswith("2026-10")', '(df["datetime"] >= "2026-10-01") & (df["datetime"] < "2026-11-01")'));
await probe('04a-guest-metrics/repeat', 'whole autumn instead of October', false, change('df["datetime"].str.startswith("2026-10") & ', ''));

const shareId = '04b-pivot/ch-share';
const deliveryFixture = `order_id,datetime,shop_id,drink,size,qty,amount,client_id,channel
D1,2026-09-01 09:00,PORT,Чай,S,1,45,,доставка
D2,2026-09-01 09:30,PORT,Чай,S,1,25,,с собой
D3,2026-09-01 10:00,PORT,Чай,S,1,80,,зал
D4,2026-09-02 09:00,SQUARE,Чай,S,1,90,,доставка
D5,2026-09-02 09:30,SQUARE,Чай,S,1,810,,зал
`;
const byAbsoluteDelivery = append('low_delivery = pv["доставка"].idxmin()\nlow_share = round(share.loc[low_delivery, "доставка"], 3)');
await probe(shareId, 'column division then transpose, both axes reordered', true, `import pandas as pd\nd = pd.read_csv('orders_3m.csv')\npv = d.groupby(['shop_id', 'channel'])['amount'].sum().unstack(fill_value=0).iloc[::-1, ::-1]\nshare = (pv.T / pv.T.sum()).T\nlow_delivery = share['доставка'].idxmin()\nlow_share = round(share.loc[low_delivery, 'доставка'], 3)`);
await probe(shareId, 'unchanged values under rotated shop labels', false, append('share.index = list(share.index[1:]) + [share.index[0]]'));
await probe(shareId, 'divide by the channel total', false, change('pv.div(pv.sum(axis=1), axis=0)', 'pv / pv.sum()'));
await probe(shareId, 'lose precision before choosing the minimum', false, change('pv.div(pv.sum(axis=1), axis=0)', 'pv.div(pv.sum(axis=1), axis=0).round(3)'));
await probe(shareId, 'absolute delivery revenue decides even when shares are correct', false, byAbsoluteDelivery);
await probe(shareId, 'reference when SQUARE has no takeaway and PORT earns less in delivery', true, solution, { files: { 'orders_3m.csv': deliveryFixture } });
await probe(shareId, 'absolute delivery revenue chooses PORT on changed orders', false, byAbsoluteDelivery, { files: { 'orders_3m.csv': deliveryFixture } });

await probe('05b-join-index/align', 'merge on the key with reordered directory', true, change('shops["revenue"] = shops["shop_id"].map(rev).fillna(0)', 'shops = shops.iloc[::-1].merge(rev.rename("revenue"), on="shop_id", how="left")\nshops["revenue"] = shops["revenue"].fillna(0)'));
await probe('05b-join-index/align', 'place totals by position with one blank shop', false, change('shops["revenue"] = shops["shop_id"].map(rev).fillna(0)', 'shops["revenue"] = [*rev.to_list(), 0]'));
await probe('06b-timezones/local-time', 'correct wall time with shuffled events', true, append('ev = ev.iloc[::-1]'));
await probe('06b-timezones/local-time', 'same UTC+5 offset for Kazan', false, change('"KZN": 3', '"KZN": 5'));
await probe('07-duckdb/reconcile', 'SQL cursor results with channel keys', true, change('t = duckdb.sql("SELECT channel, ROUND(AVG(amount), 2) AS avg FROM df GROUP BY channel").df()\nsql_avg = dict(zip(t["channel"], t["avg"]))', 'sql_avg = dict(duckdb.sql("SELECT channel, ROUND(AVG(amount), 2) FROM df GROUP BY channel").fetchall())'));
await probe('07-duckdb/reconcile', 'start counting cups instead of calculating mean check in SQL', false, change('ROUND(AVG(amount), 2) AS avg', 'SUM(qty) AS avg'));
await probe('07a-sql-python/sqlite-func', 'SQLite named parameters', true, card => card.solution.replace('s.city = ?', 's.city = :city').replace(' = ?\n', ' = :month\n').replace('params=(city, month)', 'params={"city": city, "month": month}'));
await probe('07a-sql-python/sqlite-func', 'month fixed to June', false, change('params=(city, month)', 'params=(city, "2026-06")'));
await probe('07c-sql-frames/w-range', 'equivalent inclusive six days expressed in hours', true, change('INTERVAL 6 DAYS PRECEDING', 'INTERVAL 144 HOURS PRECEDING'));
await probe('07c-sql-frames/w-range', 'row frame used for both columns', false, change('RANGE BETWEEN INTERVAL 6 DAYS PRECEDING', 'ROWS BETWEEN 6 PRECEDING'));
await probe('08-jupyter/fix-order', 'compute row count before revenue but after loading', true, change('revenue = df["amount"].sum()\nn = len(df)', 'n = len(df)\nrevenue = df["amount"].sum()'));
await probe('08-jupyter/fix-order', 'uses the old order of the cells', false, card => card.starter);

const markdownId = '08a-nb-report/md-after';
await probe(markdownId, 'ordinary phrase, empty section, last cell is a subheading', true, card => `${card.starter.split('def missing_conclusions')[0]}
def missing_conclusions(cells):
    sections = []
    for i, (kind, text) in enumerate(cells):
        if kind == 'markdown' and text.startswith('## '):
            sections.append((i, text[3:]))
    result = []
    for (begin, heading), (end, _) in zip(sections, sections[1:] + [(len(cells), '')]):
        kind, text = cells[end - 1]
        if begin + 1 == end or kind != 'markdown' or not text.strip() or text.startswith('#'):
            result.append(heading)
    return result
bad = missing_conclusions(outline)`);
await probe(markdownId, 'any Markdown counts as a conclusion', false, change(' and bool(text.strip()) and not text.startswith("#")', ''));
await probe(markdownId, 'last section never checked', false, change('    if title is not None and not has_conclusion(last):     # последний раздел\n        result.append(title)', ''));

const projectLoad = '09-project/load';
const orderText = readFileSync(new URL('data/orders_3m.csv', site), 'utf8');
const [orderHeader, firstOrder] = orderText.split(/\r?\n/);
const missingShop = firstOrder.split(',');
missingShop[0] = 'CHANGED-ID';
missingShop[2] = 'UNKNOWN-SHOP';
const missingDirectoryFile = { 'orders_3m.csv': `${orderHeader}\n${missingShop.join(',')}\n${firstOrder}\n` };
const innerJoin = card => card.solution.replaceAll(', how="left", validate="many_to_one"', '');
await probe(projectLoad, 'merge on keys with both directories reordered', true, card => card.solution.replace('shops, on=', 'shops.iloc[::-1], on=').replace('menu, on=', 'menu.iloc[::-1], on='));
await probe(projectLoad, 'inner merge instead of left with validated cardinality', false, innerJoin);
await probe(projectLoad, 'left but unchecked duplicates in the directory', false, card => card.solution.replaceAll(', validate="many_to_one"', ''));
await probe(projectLoad, 'unknown shop key stays in the output with missing shop attributes', true, solution, { files: missingDirectoryFile });

const marginId = '09-project/margin';
await probe(marginId, 'first run of the starter displays category and cost_s', true, card => card.starter, { runOnly: true });
await probe(marginId, 'DuckDB aggregates total costs and revenues before dividing', true, `import duckdb
x = duckdb.sql("""
    SELECT category, ROUND(100 * (1 - SUM(cost_s * qty *
        CASE size WHEN 'S' THEN 1 WHEN 'M' THEN 1.25 WHEN 'L' THEN 1.5 END) / SUM(amount)), 1) AS rate
    FROM "full" GROUP BY category ORDER BY category DESC
""").df()
margin = x.set_index('category')['rate']`);
await probe(marginId, 'cost of one cup per order row', false, change(' * full["qty"]', ''));
await probe(marginId, 'mean of percentages of individual transactions', false, change('((g["amount"] - g["cost"]) / g["amount"] * 100).round(1)', '((1 - full["cost"] / full["amount"]) * 100).groupby(full["category"]).mean().round(1)'));

const verdictId = '09-project/verdicts';
await probe(verdictId, 'pass with conditional expressions instead of a verdict helper', true, card => {
  const source = card.solution.replace('def verdict(ok):\n    return "подтвердилась" if ok else "не подтвердилась"\n\n', '');
  return source.replace(/^(verdicts\[\"H[12456]\"\] = )verdict\((.*)\)$/gm, '$1"подтвердилась" if ($2) else "не подтвердилась"');
});
await probe(verdictId, 'persistent hard-coded H1, H4, H5 and H6 with computed H2', false, card => card.solution
  .replace(/^verdicts\["H([1456])"\] = verdict\(.*\)$/gm, (_, id) => `verdicts["H${id}"] = "${['1','5'].includes(id) ? '' : 'не '}подтвердилась"`));
await probe(verdictId, 'one first maximum cannot resolve seat ties', false, card => card.solution.replace(/^verdicts\["H2"\] = .*$/m, 'verdicts["H2"] = verdict(shops["seats"].idxmax() == shops["revenue"].idxmax())'));

await probe('11-sql-project/p-checks', 'count a one-row-per-order table', true, solution);
await probe('11-sql-project/p-checks', 'count line items rather than orders', false, card => card.solution.replace('SELECT order_id, SUM(qty * price) AS total FROM items GROUP BY order_id', 'SELECT order_id, qty * price AS total FROM items'));

console.log(JSON.stringify({ mismatches }));
process.exitCode = Number(mismatches !== 0);
