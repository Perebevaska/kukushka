// Run the same evidence in the browser's Python distribution under Node.
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../../../', import.meta.url));
const [mode, input, output] = process.argv.slice(2);
if (!['data', 'probes'].includes(mode) || !output) {
  console.error('usage: node expert-runtime.mjs data DATA_DIR OUTPUT | probes EXPORT OUTPUT');
  process.exit(2);
}

const indexURL = new URL('../../../site/assets/vendor/pyodide/', import.meta.url);
const { loadPyodide } = await import(new URL('pyodide.mjs', indexURL));
const py = await loadPyodide({ indexURL: fileURLToPath(indexURL) });
await py.loadPackage(['pandas', 'scikit-learn']);
for (const path of ['/site/assets', '/site/data', '/docs/course-structure/ch06']) {
  py.FS.mkdirTree(path);
}

const sourceDir = '/docs/course-structure/ch06';
const script = `${sourceDir}/expert-${mode}.py`;
py.FS.writeFile(script, readFileSync(join(root, script.slice(1))));
py.FS.writeFile('/site/assets/harness.py', readFileSync(join(root, 'site/assets/harness.py')));
for (const name of ['deliveries', 'guest_orders', 'guests_churn', 'guests_churn_dates', 'guests_current']) {
  const file = name + '.csv';
  const data = mode === 'data' ? input : join(root, 'site/data');
  py.FS.writeFile('/site/data/' + file, readFileSync(join(data, file)));
}

const argv = [script, '--output', '/report.json'];
if (mode === 'probes') {
  py.FS.writeFile('/export.json', readFileSync(input));
  argv.splice(1, 0, '/export.json');
}
py.globals.set('expert_argv', argv);

let exitCode;
try {
  exitCode = py.runPython(`
import runpy
import sys
sys.argv = list(expert_argv)
try:
    runpy.run_path(sys.argv[0], run_name="__main__")
except SystemExit as error:
    code = error.code
else:
    code = 0
code
`);
} catch (error) {
  console.error(error.message);
  process.exit(1);
}
writeFileSync(output, py.FS.readFile('/report.json'));
console.log(`Pyodide ${py.version} · ${mode} · exit ${exitCode}`);
process.exitCode = exitCode;
