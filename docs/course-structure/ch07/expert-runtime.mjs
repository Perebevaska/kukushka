// Run the same audit using the site's Python distribution under Node.
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const [mode, input, output, sourceExport] = process.argv.slice(2);
if (!['data', 'probes'].includes(mode) || !output) {
  console.error('usage: node expert-runtime.mjs data DATA_DIR OUTPUT | probes EXPORT OUTPUT [BASELINE_EXPORT]');
  process.exit(2);
}

const root = fileURLToPath(new URL('../../../', import.meta.url));
const indexURL = new URL('../../../site/assets/vendor/pyodide/', import.meta.url);
const { loadPyodide } = await import(new URL('pyodide.mjs', indexURL));
const py = await loadPyodide({ indexURL: fileURLToPath(indexURL) });
await py.loadPackage(['pandas', 'scikit-learn', 'matplotlib']);
for (const path of ['/site/assets', '/site/data', '/docs/course-structure/ch07']) {
  py.FS.mkdirTree(path);
}

const script = `/docs/course-structure/ch07/expert-${mode}.py`;
py.FS.writeFile(script, readFileSync(join(root, script.slice(1))));
py.FS.writeFile('/site/assets/harness.py', readFileSync(join(root, 'site/assets/harness.py')));
for (const file of ['catering_leads.csv', 'catering_labels.csv', 'guest_tiers.csv', 'guests_churn.csv']) {
  const data = mode === 'data' ? input : join(root, 'site/data');
  py.FS.writeFile('/site/data/' + file, readFileSync(join(data, file)));
}

const argv = [script, '--output', '/report.json'];
if (mode === 'probes') {
  py.FS.writeFile('/export.json', readFileSync(input));
  argv.splice(1, 0, '/export.json');
  if (sourceExport) {
    py.FS.writeFile('/baseline.json', readFileSync(sourceExport));
    argv.push('--source-export', '/baseline.json');
  }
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
