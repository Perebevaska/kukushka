import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const [input, output] = process.argv.slice(2);
const root = new URL('../../../', import.meta.url);
const dist = new URL('site/assets/vendor/pyodide/', root);
const {loadPyodide} = await import(new URL('pyodide.mjs', dist));
const py = await loadPyodide({indexURL: fileURLToPath(dist)});
await py.loadPackage(['pandas', 'scikit-learn']);
const script = '/docs/course-structure/ch07/money-probes.py';
for (const path of [script, '/site/assets/harness.py', '/site/data/guests_churn.csv',
                    '/site/data/catering_leads.csv', '/site/data/catering_labels.csv']) {
  py.FS.mkdirTree(path.slice(0, path.lastIndexOf('/')));
  py.FS.writeFile(path, readFileSync(new URL(path.slice(1), root)));
}
py.FS.writeFile('/input.json', readFileSync(input));
try {
  process.exitCode = py.runPython(`
import runpy, sys
sys.argv = ["${script}", "/input.json", "/output.json"]
try:
    runpy.run_path(sys.argv[0], run_name="__main__")
except SystemExit as exc:
    status = int(exc.code)
status
`);
  writeFileSync(output, py.FS.readFile('/output.json'));
  console.log('Pyodide', py.version);
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
