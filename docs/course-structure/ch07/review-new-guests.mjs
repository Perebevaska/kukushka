// Обе попытки из дневника и три дополнительные проверки сохранности данных.
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
const base = new URL('./', import.meta.url);
const site = new URL('../../../site/', base);
const read = p => readFileSync(p, 'utf8');
const src = read(process.argv[2]);
const task = JSON.parse(src).find(r=>r.lesson==='ch07/07-pipeline' && r.id==='new-guests');
const [first, second] = read(new URL('student/attempts.jsonl',base)).trim().split('\n').map(JSON.parse)
  .filter(r=>r.name==='07-pipeline' && r.id==='new-guests').map(r=>r.answer);
const cases = [
  ['first', false, first],
  ['second', true, second],
  ['clean-value', false, first.replace('probabilities.argmax()])', 'probabilities.argmax()].replace("N-", ""))')],
  ['clean-column', false, 'new["guest_id"] = new["guest_id"].str.replace("N-", "").astype(int)\n'+first],
  ['fractional-flags', false, second+'\nflag = [f + 0.3 for f in flag]'],
];
const pyDir = new URL('assets/vendor/pyodide/',site);
const {loadPyodide} = await import(new URL('pyodide.mjs',pyDir));
const py = await loadPyodide({indexURL:fileURLToPath(pyDir)});
await py.loadPackage(['scikit-learn','pandas'],{messageCallback(){}});
for (const [file,path] of [['harness.py','assets/harness.py'],['guests_churn.csv','data/guests_churn.csv']]) {
  py.FS.writeFile('/home/pyodide/'+file, readFileSync(new URL(path,site)));
}
py.globals.set('params', JSON.stringify({task,cases}));
const result = JSON.parse(py.runPython(`import json, harness, sys
task, cases = json.loads(params).values()
inspect = harness.run("print(new['guest_id'].tolist(), type(new['guest_id'].iloc[0]))", None,task['setup'])
out = dict(python=sys.version.split()[0], inspect=inspect['out'], cases=[])
for name, expect, code in cases:
    r = harness.run(code, task['check'], task['setup'], task.get('display', False))
    out['cases'].append(dict(name=name, expected=expect, code=code, actual=r['check']['passed'],
                             msg=r['check']['msg'], error=r['error']))
json.dumps(out)`));
result.sha256 = createHash('sha256').update(src).digest('hex');
console.log(JSON.stringify(result,null,2));
