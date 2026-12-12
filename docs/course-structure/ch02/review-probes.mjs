// From repository root: node docs/course-structure/ch02/review-probes.mjs EXPORT [--before]
import {readFileSync as read} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
const tasks = new Map(JSON.parse(read(process.argv[2], 'utf8'))
    .filter(x => x.lesson.startsWith('ch02/') && x.kind === 'task')
    .map(x => [x.lesson.slice(5) + '/' + x.id, x]));
const attempts = read(new URL('./student/attempts.jsonl', import.meta.url), 'utf8').trim().split('\n').map(s => JSON.parse(s));
const before = process.argv.includes('--before');
const cases = [];
function probe(id, label, expected, source, old = expected) {
    cases.push({id, label, expected: before ? old : expected, source});
}
const first = '01-dataframe/load', avg = '04-groupby/avg-of-avg', conv = '04a-guest-metrics/conversion',
    pivot = '04b-pivot/ch-share', drinks = '05-merge/margin', align = '05b-join-index/align',
    reconcile = '07-duckdb/reconcile', sql = '07a-sql-python/sqlite-func',
    markdown = '08a-nb-report/md-after', load = '09-project/load',
    margin = '09-project/margin', verdict = '09-project/verdicts';

const orders = 'import pandas as pd\ndf = pd.read_csv("orders_3m.csv")\n';
probe(first, 'index', true, orders + 'df = df.set_index("order_id").sort_index(ascending=False)\nn_rows = df.shape[0]');
probe(first, 'one-column', false, orders + 'df = df[["amount"]]\nn_rows = len(df)', true);
probe(first, 'shifted-values', false, orders + 'df["amount"] = df.amount.sort_values().to_list()\nn_rows = len(df)', true);

const averages = orders + `
g = df.groupby("client_id").amount.agg(["sum", "size"])
client_avg = round((g["sum"] / g["size"]).mean(), 1)
order_avg = round(g["sum"].sum() / g["size"].sum(), 1)`;
probe(avg, 'counts', true, averages);
probe(avg, 'same-denominator', false, averages + '\norder_avg = client_avg');

const pair = attempts.filter(x => x.name + '/' + x.id === conv);
if (pair.length < 2) throw Error('Need both original conversion attempts');
probe(conv, 'student-first', false, pair[0].answer);
probe(conv, 'student-retry', true, pair[1].answer);
const conversion = tasks.get(conv).starter + `
g = guests.merge(orders[["guest_id"]].drop_duplicates(), how="left", indicator=True, on="guest_id")
ok = g["_merge"].eq("both")
conv_all = round(ok.sum() / len(g), 3)
conv = ok.groupby(g["source"]).mean().round(3).to_dict()
lost_app = len(g.loc[~ok & g.source.eq("приложение")])`;
probe(conv, 'distinct-left', true, conversion);
probe(conv, 'orders-denominator', false, conversion + '\nconv_all = round(orders.guest_id.notna().mean(), 3)');

const shares = orders + `
pv = df.groupby(["channel", "shop_id"]).amount.sum().unstack(fill_value=0).T.iloc[::-1]
share = (pv.T / pv.sum(axis=1)).T
low_delivery = share["доставка"].nsmallest(1).index[0]
low_share = round(share.at[low_delivery, "доставка"], 3)`;
probe(pivot, 'transpose', true, shares);
probe(pivot, 'rubles', false, shares.replace('share["доставка"]', 'pv["доставка"]'), true);
probe(pivot, 'across-stores', false, shares.replace('(pv.T / pv.sum(axis=1)).T', 'pv / pv.sum()'));
probe(pivot, 'swap-labels', false, shares + '\nshare.index = share.index[::-1]');

const costs = tasks.get(drinks).starter + `
cost = df.drink.map(menu.set_index("drink").cost_s) * df["size"].map(SIZE_K) * df.qty
rate = 1 - cost.groupby(df.drink).sum() / df.amount.groupby(df.drink).sum()
best_margin = rate.nlargest(1).index[0]`;
probe(drinks, 'cost-map', true, costs);
probe(drinks, 'no-qty', false, costs.replace(' * df.qty', ''));
const matched = orders + `
shops = pd.read_csv("shops.csv").iloc[::-1]
rev = df.groupby("shop_id").amount.sum()
shops["revenue"] = rev.reindex(shops.shop_id, fill_value=0).to_list()`;
probe(align, 'reindex', true, matched);
probe(align, 'positions', false, matched.replace('rev.reindex(shops.shop_id, fill_value=0).to_list()', 'rev.to_list() + [0]'));

const separate = orders + `
import duckdb
pd_avg = df.groupby("channel").amount.mean().round(2).to_dict()
sql_avg = dict(duckdb.sql("SELECT channel, round(sum(amount)/count(*), 2) FROM 'orders_3m.csv' GROUP BY channel").fetchall())
match = pd_avg == sql_avg`;
probe(reconcile, 'csv-sql', true, separate);
probe(reconcile, 'per-cup', false, separate.replace('count(*)','sum(qty)'));
const query = `import sqlite3
def city_revenue(con, city, month):
    q = """SELECT SUM(qty * price)
           FROM orders JOIN order_items USING(order_id) JOIN shops USING(shop_id)
           WHERE city = :city AND ordered_at LIKE :period"""
    return con.execute(q, {"city": city, "period": month + "-%"}).fetchone()[0] or 0`;
probe(sql, 'named', true, query);
probe(sql, 'no-qty', false, query.replace('qty * ', ''));
probe(sql, 'null', false, query.replace(' or 0', ''));

const parsons = '07a-sql-python/p-sqlite';
const printFirst = attempts.find(x => x.name + '/' + x.id === parsons).answer;
probe(parsons, 'print-first', true, printFirst);
probe(parsons, 'close-first', true, printFirst.replace(/(print[^\n]+)\n(con.close\(\))/, '$2\n$1'));

const scan = tasks.get(markdown).starter.split('def missing_conclusions')[0] + `
def missing_conclusions(cells):
    starts = [i for i,(k,t) in enumerate(cells) if k == "markdown" and t.startswith("## ")]
    missing = []
    for a,b in zip(starts, starts[1:] + [len(cells)]):
        k, t = cells[b-1]
        if k != "markdown" or not t.strip() or t.startswith("#"):
            missing.append(cells[a][1][3:])
    return missing
bad = missing_conclusions(outline)`;
probe(markdown, 'intervals', true, scan);
probe(markdown, 'spaces', false, scan.replace('t.strip()', 't'));
probe(markdown, 'subheading', false, scan.replace('t.startswith("#")', 't.startswith("## ")'));
probe(markdown, 'mandatory-word', false, scan.replace('not t.strip()', 'not t.startswith("Вывод")'));

const joins = `import pandas as pd
df = pd.read_csv("orders_3m.csv", parse_dates=["datetime"])
shops = pd.read_csv("shops.csv")
menu = pd.read_csv("menu.csv")
assert shops.shop_id.is_unique
assert menu.drink.is_unique
full = df.join(shops.set_index("shop_id"), on="shop_id").join(menu.set_index("drink"), on="drink")
same_rows = len(full) == len(df)`;
probe(load, 'join-index', true, joins);
probe(load, 'runtime-error', true, joins.replace('assert shops.shop_id.is_unique', 'if shops.shop_id.duplicated().any(): raise RuntimeError("Повтор кода кофейни")'));
probe(load, 'inner', false, joins.replace('on="drink"', 'on="drink", how="inner"'), true);
probe(load, 'unchecked-menu', false, joins.replace('assert menu.drink.is_unique', ''), true);
probe(load, 'unchecked-shops', false, joins.replace('assert shops.shop_id.is_unique', ''), true);

const proportions = tasks.get(margin).starter + `
cost = full.cost_s * full["size"].map(SIZE_K) * full.qty
gross = (full.amount - cost).groupby(full.category).sum()
margin = (100 * gross / full.groupby("category").amount.sum()).round(1).sort_index(ascending=False)`;
probe(margin, 'gross', true, proportions);
probe(margin, 'no-qty', false, proportions.replace(' * full.qty', ''));
probe(margin, 'percentage-mean', false, proportions + '\nmargin = ((1 - cost/full.amount)*100).groupby(full.category).mean().round(1)');

const rules = `import pandas as pd
t = full.datetime.dt
monthly = full.groupby(t.month).amount.sum()
s = full.groupby("shop_id").agg(total=("amount","sum"), seats=("seats","max"))
common = s.query("total == total.max()").seats.max() == s.seats.max()
card = full.groupby(full.client_id.notna()).amount.mean()
day, hour = full.groupby([t.dayofweek,t.hour]).size().idxmax()
cost = full.cost_s * full["size"].map(dict(S=1, M=1.25, L=1.5)) * full.qty
pct = 100 * (1 - cost.groupby(full.category).sum()/full.groupby("category").amount.sum())
rules = {"H1": monthly.diff().dropna().min() > 0, "H2": common,
         "H4": card[True] >= card[False] * 1.05, "H5": day >= 5 and hour < 12,
         "H6": pct["не кофе"] >= pct["кофе"] + 3}
verdicts = {k: "подтвердилась" if ok else "не подтвердилась" for k,ok in rules.items()}`;
probe(verdict, 'comprehension', true, rules, false);
probe(verdict, 'first-max', false, rules.replace('"H2": common','"H2": s.seats.idxmax() == s.total.idxmax()'));
probe(verdict, 'first-seen', false, rules.replace('groupby("shop_id")', 'groupby("shop_id", sort=False)').replace('"H2": common', '"H2": s.seats.idxmax() == s.total.idxmax()'));
probe(verdict, 'revenue-first', false, rules.replace('"H2": common', '"H2": s.loc[s.total.idxmax(), "seats"] == s.seats.max()'));
probe(verdict, 'old-growth', false, rules.replace('monthly.diff().dropna().min() > 0', 'True'));

const base = resolve('site/assets/vendor/pyodide') + '/';
const {loadPyodide} = await import(pathToFileURL(base + 'pyodide.mjs').href);
const py = await loadPyodide({indexURL:base});
py.FS.writeFile('_dsc_harness.py', read('site/assets/harness.py'));
py.runPython('import sys; sys.path.insert(0,"/home/pyodide"); import _dsc_harness');
const run = py.pyimport('_dsc_harness').run;
for (const {id, label, expected, source} of cases) {
    const task = tasks.get(id);
    for (const f of task.files) py.FS.writeFile(f, read('site/data/' + f));
    await py.loadPackagesFromImports([source,task.setup,task.check].join('\n'), {messageCallback(){}});
    const result = run(source, task.check, task.setup ?? null, !!task.display);
    const r = result.toJs({dict_converter:Object.fromEntries});
    result.destroy();
    const passed = r.check?.passed;
    const msg = [r.error?.text, r.check?.msg].filter(Boolean).join(' ');
    console.log(JSON.stringify({id, label, expected, passed, msg}));
    if (expected !== passed || r.error) process.exitCode = 1;
}
