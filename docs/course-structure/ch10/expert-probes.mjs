import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const input = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const pyodideDir = resolve('site/assets/vendor/pyodide') + '/';
const { loadPyodide } = await import(pathToFileURL(pyodideDir + 'pyodide.mjs').href);
const py = await loadPyodide({ indexURL: pyodideDir });
const workingDirectory = '/home/pyodide/';
const quiet = { messageCallback() {}, errorCallback() {} };
const files = new Set(Object.values(input.current).flatMap(task => task.files));
for (const name of files) {
  py.FS.writeFile(workingDirectory + name, readFileSync('site/data/' + name));
}
py.FS.writeFile(workingDirectory + 'harness.py', readFileSync('site/assets/harness.py'));
await py.loadPackagesFromImports('import numpy, pandas, sklearn', quiet);
py.runPython('import sys; sys.path.insert(0, "/home/pyodide"); import harness, numpy, pandas, sklearn');
const source = readFileSync(new URL('./expert-probes.py', import.meta.url), 'utf8');
py.runPython(source.slice(source.indexOf('def fixture('),source.indexOf('def metadata(')));
const fixture=py.globals.get('fixture');
let misses=0;
const run = py.pyimport('harness').run;
console.log(JSON.stringify({
  pyodide: py.version,
  node: process.version,
  python: py.runPython('sys.version.split()[0]'),
  numpy: py.runPython('numpy.__version__'),
  pandas: py.runPython('pandas.__version__'),
  sklearn: py.runPython('sklearn.__version__'),
  trials: input.trials.length,
}));
for (const { code, ...trial } of input.trials) {
  const task = input.current[trial.id];
  if(task.files.includes('deliveries.csv')){
    py.FS.writeFile(workingDirectory + 'deliveries.csv',readFileSync('site/data/deliveries.csv'));
    if(trial.fixture)fixture(trial.fixture,'deliveries.csv');
  }
  const result = run(code, task.check, task.setup, task.display);
  const { check, error, out } = result.toJs({ dict_converter: Object.fromEntries });
  result.destroy();
  if(Boolean(check?.passed)!==trial.expected)misses++;
  console.log(JSON.stringify({ ...trial, passed: Boolean(check?.passed), message: check?.msg, error, out }));
}
process.exitCode = misses ? 1 : 0;
