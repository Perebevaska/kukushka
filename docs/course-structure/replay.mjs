// Из корня: node docs/course-structure/replay.mjs ch03 /tmp/tasks.json
import {readFileSync as read} from 'node:fs';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const chapter=process.argv.splice(2,1)[0];
const site = new URL('../../site/',import.meta.url);
const base = new URL('assets/vendor/pyodide/',site);
const {loadPyodide} = await import(new URL('pyodide.mjs',base));
const py = await loadPyodide({indexURL:fileURLToPath(base)});
const tasks = new Map(JSON.parse(read(process.argv[2],'utf8'))
  .filter(t=>t.lesson.startsWith(chapter+'/') && t.kind==='task')
  .map(t=>[t.lesson.slice(5)+'/'+t.id,t]));
const profile=chapter==='ch15'?(process.argv.includes('--core')?'core':'full'):'student';
if(profile==='core'){
  const core=JSON.parse(read(new URL(chapter+'/before.json',import.meta.url))).filter(r=>r.core).map(r=>r.lesson);
  for (const id of tasks.keys()) if (!core.includes(id.split('/')[0])) tasks.delete(id);
}
const attempts=read(new URL(chapter+'/'+profile+'/attempts.jsonl',import.meta.url),'utf8').trim().split('\n').map(s=>JSON.parse(s));
const fs=py.FS;
fs.writeFile('_dsc_harness.py',read(new URL('assets/harness.py',site)));
const callbacks={messageCallback(){},errorCallback(){}};
if([...tasks.values()].some(t=>t.files.some(f=>f.endsWith('.xlsx'))))await py.loadPackage('openpyxl',callbacks);
const run=py.pyimport('_dsc_harness').run;
const ids=new Set();
let count=0;
for(const a of attempts){
  const key=a.name+'/'+a.id;
  const task=tasks.get(key);
  if(!task)continue;
  count++;
  for(const name of task.files)fs.writeFile(name,read(new URL('data/'+name,site)));
  await py.loadPackagesFromImports([a.answer,task.check,task.setup||''].join('\n'),callbacks);
  const result=run(a.answer,task.check,task.setup||null,!!task.display);
  const r=result.toJs({dict_converter:Object.fromEntries});result.destroy();
  // В журнале сохраняется первоначальный отказ, даже если проверку исправили.
  const expected = process.argv.includes('--original') ? a.passed : (a.rechecked ?? a.passed);
  assert.equal(!!r.check?.passed,expected,key+' '+(r.error?.text||r.check?.msg));
  if(expected)ids.add(key);
  else console.log(key, r.error?.text||r.check?.msg);
}
console.log('Совпало вердиктов:',count,'зачтено карточек:',ids.size,'из',tasks.size);
if(!process.argv.includes('--partial'))assert.equal(ids.size,tasks.size);
