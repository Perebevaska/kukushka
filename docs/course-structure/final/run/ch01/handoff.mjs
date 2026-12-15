// Получателю доступны только четыре отчёта. Создаём файлы заново в памяти Pyodide.
import {loadPyodide} from '../../../../../site/assets/vendor/pyodide/pyodide.mjs';
import {resolve,join} from 'node:path';
import {readFileSync as read, writeFileSync, mkdirSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const folder=fileURLToPath(new URL('.',import.meta.url));
const dest=process.argv[2];
mkdirSync(dest);
for (const [mode,labels] of [['core',['A','C']],['full',['D','B']]]){
  const rows=read(join(folder,mode,'attempts.jsonl'),'utf8').trim().split('\n').map(JSON.parse);
  const a=rows.find(r=>r.id==='file'&&r.name==='14-project'&&r.passed);
  const py=await loadPyodide({indexURL:resolve('site/assets/vendor/pyodide')+'/'});
  for (const [i,file] of ['site/data/orders.csv',join(folder,'expert/transfer.csv')].entries()){
    py.FS.writeFile('orders.csv',read(file));
    py.FS.writeFile('report.md','СТАРЫЙ ОТЧЁТ');
    py.runPython(a.answer,{globals:py.toPy({})});
    const result=py.FS.readFile('report.md',{encoding:'utf8'});
    assert(!result.includes('СТАРЫЙ ОТЧЁТ'));
    if(!i)assert.equal(result.trim(),read(join(folder,mode,'report.md'),'utf8').trim());
    console.log(labels[i],mode,i?'transfer.csv':'orders.csv');
    writeFileSync(join(dest,labels[i]+'.md'),result);
  }
}
