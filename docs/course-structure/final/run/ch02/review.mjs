// Запуск из корня проекта. Аргументы — исходный экспорт и при желании экспорт после правок.
// Программы берём только из первого экспорта и исходных журналов учеников.
import {readFileSync as read} from 'node:fs';
import {resolve} from 'node:path';

const site = resolve(process.env.DS_SITE || 'site');
const vendor = site + '/assets/vendor/pyodide/';
const {loadPyodide} = await import(vendor + 'pyodide.mjs');
const py = await loadPyodide({indexURL: vendor});
py.FS.writeFile('_dsc_harness.py', read(site + '/assets/harness.py'));
const run = py.pyimport('_dsc_harness').run;
const tasks = file => JSON.parse(read(file, 'utf8')).filter(t => t.lesson.startsWith('ch02/') && t.kind === 'task');
const original = tasks(process.argv[2]);
const grading = tasks(process.argv[3] || process.argv[2]);
const cases = [];

for (const mode of ['core', 'full']) {
    const attempts = read(new URL('./' + mode + '/attempts.jsonl', import.meta.url), 'utf8')
        .trim().split('\n').map(s => JSON.parse(s));
    for (const a of attempts) {
        const failed = attempts.some(x => x.name === a.name && x.id === a.id && !x.passed);
        if (typeof a.answer !== 'string' || (!failed && !['conclusion', 'verdicts', 'validate', 'p-tables'].includes(a.id))) continue;
        const expected = a.passed || (a.name === '05-merge' && ['per-seat', 'margin'].includes(a.id));
        cases.push([a.name, a.id, a.answer, mode, expected]);
    }
}
for (const t of original) {
    const name = t.lesson.slice(5), id = t.id;
    const add = (label, code, expected = false) => cases.push([name, id, code, label, expected]);
    const src = t.solution;
    if (id === 'validate' && name === '05-merge') {
        add('orders', src.replaceAll('df', 'orders'), true);
        add('one_to_many', src.replace('many_to_one', 'one_to_many'));
        add('KeyError', src.replace('except pd.errors.MergeError:', 'except Exception: # should be MergeError').replace('on="shop_id"', 'on="shop"'));
    }
    if (['align', 'cheap', 'subquery'].includes(id)) add('menu', src + '\nassert not pd.read_csv("menu.csv").empty', true);
    if (id === 'conclusion') {
        add('free text', src.replace('сравнить декабрь', 'сопоставить результаты PRM-1 и сравнить декабрь'), true);
        add('neutral', src.replace('рост выручки', 'изменение выручки'), true);
        add('mean', src.replace('sum().idxmax()', 'mean().idxmax()'));
    }
    if (id === 'verdicts') {
        add('H1', src.replace('(growth > 0).all()', '(growth + 1).prod() > 1'));
        add('H6', src.replace('margin["не кофе"] - margin["кофе"]', 'margin.round(1)["не кофе"] - margin.round(1)["кофе"]'));
        add('H4', src.replace('diff_pct >= 5', 'round(diff_pct, 1) >= 5'));
    }
    if (id === 'p-tables') add('inner', src.split('empty_orders =')[0] +
        'empty_orders=duckdb.sql("SELECT count(*) FROM orders o JOIN items i USING(order_id) WHERE i.order_id IS NULL").fetchone()[0]');
}
let mismatches = 0;
for (const [name, id, code, who, expected] of cases) {
    const t = grading.find(t => t.lesson === 'ch02/' + name && t.id === id);
    for (const f of t.files) py.FS.writeFile(f, read(site + '/data/' + f));
    await py.loadPackagesFromImports([code, t.setup, t.check].join('\n'), {messageCallback(){}, errorCallback(){}});
    // После SQL-проекта таблица shops в общей БД заслоняет DataFrame другого урока.
    // Браузер создаёт отдельную среду на странице каждого урока.
    if (code.includes('import duckdb')) py.runPython("import duckdb; duckdb.set_default_connection(duckdb.connect(':memory:'))");
    const result = run(code, t.check, t.setup || null, !!t.display);
    const r = result.toJs({dict_converter: Object.fromEntries});
    result.destroy();
    if (expected !== r.check.passed) mismatches++;
    console.log(JSON.stringify({name, id, who, expected, passed: r.check.passed,
        message: (r.error?.text || r.check?.msg || '').split('\n')[0]}));
}
console.log(JSON.stringify({total: cases.length, mismatches, pyodide: py.version}));
