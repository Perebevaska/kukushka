// node docs/course-structure/ch10/review.mjs [экспорт из tools/build.py]
// Входные программы всегда берутся из заготовок c42b0795 и review.py.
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
for (const name of ['deliveries.csv','daily_sales.csv']) py.FS.writeFile(name,read('site/data/'+name));
await py.loadPackage(['scikit-learn','pandas'],{messageCallback(){}});
process.exitCode = py.runPython(read(here('review.py'),'utf8'));
