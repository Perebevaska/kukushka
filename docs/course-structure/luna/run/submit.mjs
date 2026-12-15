import {readFileSync as read} from 'node:fs';
import {resolve} from 'node:path';
import {loadPyodide} from '../../../../site/assets/vendor/pyodide/pyodide.mjs';
const [ch,name]=process.argv.slice(2);
const py=await loadPyodide({indexURL:resolve('site/assets/vendor/pyodide')+'/'});
py.FS.writeFile('_dsc_harness.py',read('site/assets/harness.py'));
const run=py.pyimport('_dsc_harness').run;
const answers=JSON.parse(read(0,'utf8'));
const results={};
for(const t of JSON.parse(read('build/tasks.json','utf8'))){
  if(t.lesson!==ch+'/'+name||t.kind!=='task'||!(t.id in answers)) continue;
  for(const file of t.files)py.FS.writeFile(file,read('site/data/'+file));
  const sources=[answers[t.id],t.check,t.setup].join('\n');
  await py.loadPackagesFromImports(sources+(/read_excel|to_excel|ExcelFile|ExcelWriter/.test(sources)?'\nimport openpyxl':''),{messageCallback(){},errorCallback(){}});
  const result=run(answers[t.id],t.check,t.setup||null,!!t.display);
  const r=result.toJs({dict_converter:Object.fromEntries});result.destroy();
  const message=[r.error?.text,r.check?.msg].filter(Boolean).join('\n');
  results[t.id]=[!!r.check?.passed,ch==='ch02'?message:message.slice(-650)];
}
console.log(JSON.stringify(results));
