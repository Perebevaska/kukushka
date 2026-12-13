// Из корня проекта запустить node docs/course-structure/ch11/review.mjs [экспорт из build.py]
import {readFileSync as read} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
const dir = resolve('site/assets/vendor/pyodide') + '/';
const {loadPyodide} = await import(pathToFileURL(dir+'pyodide.mjs'));
const py = await loadPyodide({indexURL:dir});
const here = path => new URL('./'+path,import.meta.url);
const frozen = here('before-export.json');
for (const [file,src] of Object.entries({
  'frozen.json': frozen, 'tasks.json':process.argv[2]||frozen, '_dsc_harness.py':'site/assets/harness.py'
})) py.FS.writeFile(file,read(src));
for (const name of ['deliveries.csv','guests_churn.csv']) py.FS.writeFile(name,read('site/data/'+name));
await py.loadPackage(['scikit-learn','pandas','matplotlib'],{messageCallback(){}});
py.globals.set('only',process.env.REVIEW_ONLY || '');
process.exitCode = py.runPython(read(here('review.py'),'utf8'));
