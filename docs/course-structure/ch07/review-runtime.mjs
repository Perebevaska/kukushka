// Запуск того же набора проб через Pyodide из статического сайта.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
const base = new URL('./', import.meta.url);
const site = new URL('../../../site/', base);
const pyDir = new URL('assets/vendor/pyodide/', site);
const {loadPyodide} = await import(new URL('pyodide.mjs', pyDir));
const py = await loadPyodide({indexURL:fileURLToPath(pyDir)});
const rows = JSON.parse(readFileSync(process.argv[2], 'utf8')).filter(x=>x.lesson.startsWith('ch07/') && x.solution);
const put = (file, data)=>py.FS.writeFile('/home/pyodide/'+file, data);
put('harness.py', readFileSync(new URL('assets/harness.py', site)));
put('review.py', readFileSync(new URL('review-probes.py', base)));
put('export.json', JSON.stringify(rows));
for(const file of new Set(rows.flatMap(x=>x.files||[]))) put(file,readFileSync(new URL('data/'+file,site)));
await py.loadPackage(['scikit-learn','matplotlib','pandas'],{messageCallback(){}});
py.globals.set('selected',JSON.stringify(process.argv.slice(3)));
console.log(py.runPython("import json, review\nreview.run('export.json', only=json.loads(selected))"));
