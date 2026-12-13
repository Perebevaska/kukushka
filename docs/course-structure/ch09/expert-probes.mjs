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
if (process.argv[3] === '--values') {
  const values = readFileSync(new URL('./expert-values.py', import.meta.url), 'utf8');
  py.runPython(values);
  process.exit(0);
}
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
  const result = run(code, task.check, task.setup, task.display);
  const { check, error, out } = result.toJs({ dict_converter: Object.fromEntries });
  result.destroy();
  console.log(JSON.stringify({ ...trial, passed: Boolean(check?.passed), message: check?.msg, error, out }));
}
