import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const [tasks, cases] = process.argv.slice(2);
const root = fileURLToPath(new URL('../../../', import.meta.url));
const pyDir = join(root, 'site/assets/vendor/pyodide') + '/';
const { loadPyodide } = await import(pathToFileURL(join(pyDir, 'pyodide.mjs')).href);
const py = await loadPyodide({ indexURL: pyDir });
await py.loadPackage(['pandas', 'matplotlib', 'duckdb'], { messageCallback() {} });
const write = (target, source) => py.FS.writeFile(target, readFileSync(source));
write('/home/pyodide/_dsc_harness.py', join(root, 'site/assets/harness.py'));
write('/home/pyodide/expert_run.py', new URL('./expert-run.py', import.meta.url));
write('/home/pyodide/expert_tasks.json', tasks);
write('/home/pyodide/expert_cases.json', cases);
py.FS.mkdir('/home/pyodide/data');
for (const name of ['orders_3m.csv', 'deliveries.csv', 'preorders.csv', 'preorder_guests.csv', 'app_funnel.csv']) {
  write('/home/pyodide/data/' + name, join(root, 'site/data', name));
}
console.log(py.runPython(`
import sys
sys.path.insert(0, "/home/pyodide")
from expert_run import read_inputs, run_cases
tasks, cases = read_inputs("expert_tasks.json", "expert_cases.json")
run_cases(tasks, cases, "data", ".")
`));
console.error('Pyodide', py.version, 'проб', py.runPython('len(cases)'));
