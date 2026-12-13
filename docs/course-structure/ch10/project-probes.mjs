// Pass the JSON produced by project-probes.py EXPORT --prepare.
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const packageDir = resolve('site/assets/vendor/pyodide') + '/';
const { loadPyodide } = await import(pathToFileURL(packageDir + 'pyodide.mjs'));
const pyodide = await loadPyodide({ indexURL: packageDir });
await pyodide.loadPackage(['scikit-learn', 'pandas'], { messageCallback() {} });
pyodide.FS.writeFile('probes.json', readFileSync(process.argv[2]));
pyodide.FS.writeFile('harness.py', readFileSync('site/assets/harness.py'));
for (const filename of ['deliveries.csv', 'daily_sales.csv']) {
    pyodide.FS.writeFile(filename, readFileSync('site/data/' + filename));
}
process.exitCode = pyodide.runPython(`
import harness
import json
import platform
import pandas
import sklearn

print(json.dumps(dict(python=platform.python_version(), pandas=pandas.__version__, sklearn=sklearn.__version__)))
with open('probes.json') as source:
    probes = json.load(source)
mismatches = 0
for trial in probes['trials']:
    card = probes['current'][trial['id']]
    result = harness.run(trial['code'], card['check'], card['setup'], card['display'])
    check = result['check'] or {}
    got = bool(check.get('passed'))
    mismatches += got != trial['expected']
    print(json.dumps({key: trial[key] for key in ('id', 'case', 'expected')} |
                     dict(passed=got, reply=check.get('msg'), error=result['error']), ensure_ascii=False))
print(json.dumps(dict(probes=len(probes['trials']), mismatches=mismatches)))
int(bool(mismatches))
`);
