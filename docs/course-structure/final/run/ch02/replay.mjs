// Проверка исходных программ двух профилей. Плитки в интерфейсе проверены отдельно.
import {readFileSync as read} from 'node:fs';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const site = new URL('../../../../../site/', import.meta.url);
const base = new URL('assets/vendor/pyodide/',site);
const {loadPyodide} = await import(new URL('pyodide.mjs',base));
const cards = new Map(JSON.parse(read(process.argv[2] || 'build/tasks.json','utf8'))
  .filter(t=>t.lesson.startsWith('ch02/') && t.kind==='task')
  .map(t=>[t.lesson.slice(5)+'/'+t.id,t]));
const after = process.argv.includes('--after');
for(const mode of ['core','full']){
  const py=await loadPyodide({indexURL:fileURLToPath(base)});
  py.FS.writeFile('_dsc_harness.py',read(new URL('assets/harness.py',site)));
  await py.loadPackage(['pandas','duckdb'],{messageCallback(){},errorCallback(){}});
  const run=py.pyimport('_dsc_harness').run;
  const solved=new Set();
  let total=0, changed=0;
  const lines=read(new URL(mode+'/attempts.jsonl',import.meta.url),'utf8').trim().split('\n');
  for(const a of lines.map(s=>JSON.parse(s))){
    if(typeof a.answer!=='string') continue;
    const id=a.name+'/'+a.id, t=cards.get(id);
    for(const f of t.files) py.FS.writeFile(f,read(new URL('data/'+f,site)));
    const result=run(a.answer,t.check,t.setup||null,!!t.display);
    const r=result.toJs({dict_converter:Object.fromEntries});result.destroy();
    const fixed=after && mode==='full' && !a.passed && ['05-merge/per-seat','05-merge/margin'].includes(id);
    if(fixed) {changed++;console.log(mode,id,'раньше отказ, ожидается зачёт');}
    assert.equal(!!r.check?.passed,a.passed||fixed,id+' '+(r.error?.text||r.check?.msg));
    if(r.check?.passed) solved.add(id);
    total++;
  }
  assert.equal(solved.size,mode==='core'?140:173);
  assert.equal(changed,after && mode==='full'?2:0);
  console.log(mode,'проверено отправок',total,'решено задач',solved.size,'изменилось вердиктов',changed);
}
