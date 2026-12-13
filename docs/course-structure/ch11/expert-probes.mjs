import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const cases = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const pyDir = resolve('site/assets/vendor/pyodide') + '/';
const { loadPyodide } = await import(pathToFileURL(pyDir + 'pyodide.mjs').href);
const py = await loadPyodide({ indexURL: pyDir });
const cwd = '/home/pyodide/';
const quiet = { messageCallback() {}, errorCallback() {} };
py.FS.writeFile(cwd + 'harness.py', readFileSync('site/assets/harness.py'));
await py.loadPackagesFromImports('import numpy, pandas, sklearn', quiet);
py.runPython(`
import sys, warnings
sys.path.insert(0, '/home/pyodide')
import harness, numpy, pandas, sklearn
from sklearn.exceptions import ConvergenceWarning
warnings.filterwarnings('ignore', category=ConvergenceWarning)
warnings.filterwarnings('ignore', category=RuntimeWarning)
`);
console.log(JSON.stringify({
  pyodide: py.version,
  node: process.version,
  python: py.runPython("sys.version.split()[0]"),
  numpy: py.runPython("numpy.__version__"),
  pandas: py.runPython("pandas.__version__"),
  sklearn: py.runPython("sklearn.__version__"),
}));
const run = py.pyimport('harness').run;
for (const { files, code, check, setup, ...trial } of cases) {
  for (const file of files) py.FS.writeFile(cwd + file, readFileSync('site/data/' + file));
  await py.loadPackagesFromImports([setup, code, check].join('\n'), quiet);
  const result = run(code, check, setup);
  const report = result.toJs({ dict_converter: Object.fromEntries });
  result.destroy();
  console.log(JSON.stringify({
    ...trial, accepted: report.check.passed, ran: report.ok,
    message: report.check.msg, error: report.error, out: report.out,
  }));
}
