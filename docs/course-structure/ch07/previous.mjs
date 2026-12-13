// Последняя ноябрьская сдача для каждой задачи из перепроверки 25 ноября.
import { readFileSync as read } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';
const dir = resolve('site/assets/vendor/pyodide') + '/';
const {loadPyodide} = await import(pathToFileURL(dir+'pyodide.mjs'));
const py = await loadPyodide({indexURL:dir});
py.FS.writeFile('_dsc_harness.py',read('site/assets/harness.py'));
const run = py.pyimport('_dsc_harness').run;
const tasks = new Map(JSON.parse(read(process.argv[2])).filter(t=>t.lesson.startsWith('ch07/')&&t.kind==='task')
  .map(t=>[t.lesson.slice(5)+'/'+t.id,t]));
const probes = read(new URL('./previous.jsonl',import.meta.url),'utf8').trim().split('\n').map(JSON.parse);
assert.deepEqual(new Set(probes.filter(p=>p.name==='november').map(p=>p.id)),new Set(tasks.keys()));
// У старой программы порядок совпадений не задан. Проверяем её отдельно
// от нового ответа, в котором изменился только способ разрешения ничьей.
if (process.argv.includes('--ties')) {
  const prior = probes.find(p => p.id==='08-tuning/top30');
  const code = prior.code.replace('np.argsort(-p)', "np.argsort(-p, kind='stable')");
  assert.notEqual(code,prior.code);
  probes.push({...prior, name:'stable-sort', code});
  prior.expected=false;
}
const quiet={messageCallback(){},errorCallback(){}};
for(const {id,name,expected,code} of probes){
  const t = tasks.get(id);
  for(const f of t.files) py.FS.writeFile(f,read('site/data/'+f));
  await py.loadPackagesFromImports([code,t.check,t.setup||''].join('\n'),quiet);
  const x = run(code,t.check,t.setup||null,!!t.display);
  const r = x.toJs({dict_converter:Object.fromEntries}); x.destroy();
  console.log(JSON.stringify({id,name,expected,passed:r.check?.passed,msg:r.error?.text||r.check?.msg}));
  if(!r.ok||r.check?.passed!==expected) process.exitCode=1;
}
