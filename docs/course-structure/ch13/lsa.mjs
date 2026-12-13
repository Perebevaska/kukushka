// Программы первых двух сдач без исправлений, затем подмены выдачи.
import {readFileSync as read} from 'node:fs';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const here = path => new URL('./'+path,import.meta.url);
const site = new URL('../../../site/',import.meta.url);
const base = new URL('assets/vendor/pyodide/',site);
const {loadPyodide} = await import(new URL('pyodide.mjs',base));
const py = await loadPyodide({indexURL:fileURLToPath(base)});
const fs = py.FS;
fs.writeFile('_dsc_harness.py',read(new URL('assets/harness.py',site)));
fs.writeFile('reviews_text.csv',read(new URL('data/reviews_text.csv',site)));
const run = py.pyimport('_dsc_harness').run;
const answers = read(here('student/attempts.jsonl'),'utf8').trim().split('\n')
  .map(JSON.parse).filter(t=>t.name==='04-embeddings' && t.id==='lsa');
assert.equal(answers.length,2);
const quiet = {messageCallback(){},errorCallback(){}};
for (const [phase, path] of [['before',here('before-export.json')],['after',process.argv[2]]]) {
  const task = JSON.parse(read(path)).find(t=>t.lesson==='ch13/04-embeddings' && t.id==='lsa');
  const [stable, other] = answers.map(a=>a.answer);
  const variants = [
    ['stable',stable,phase==='after'],['default',other,true],
    ['third tie',other+"\nneighbours[-1]='R-40312'",phase==='after'],
    ['raw',other+'\nexplained=svd.explained_variance_ratio_.sum()',true],
    ['low',other+'\nexplained=0.70',phase==='before'],
    ['high',other+'\nexplained=0.72',phase==='before'],
    ['duplicate',other+'\nneighbours[-1]=neighbours[0]',false],
    ['self',other+"\nneighbours[-1]='R-40002'",false],
    ['missing',other+"\nneighbours[-1]='R-00000'",false],
    ['far',other+"\nneighbours[-1]='R-40020'",false],
    ['both tied',other+"\nneighbours=['R-40036','R-40184','R-41663']",false],
  ];
  for (const [label,code,expected] of variants) {
    await py.loadPackagesFromImports([code,task.check,task.setup||''].join('\n'),quiet);
    const x = run(code,task.check,task.setup||null,!!task.display);
    const result = x.toJs({dict_converter:Object.fromEntries}); x.destroy();
    console.log(phase,label,result.check?.passed,result.check?.msg);
    assert(result.ok && result.check?.passed===expected,label);
  }
}
