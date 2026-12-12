// Проверка из корня проекта. Аргументы — исходная выдача, повторный экспорт и ключ конкретной перестановки вариантов (при наличии).
import assert from "node:assert/strict";
import { readFileSync as read } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
const [file,release,questions]=process.argv.slice(2);
const key=questions ? JSON.parse(read(questions)) : null;
const folder="docs/course-structure/ch04/";
const load=file=>read(folder+"student/"+file+"attempts.jsonl","utf8").trim().split("\n").map(JSON.parse);
const journal=load("");
const order=JSON.parse(read(folder+"before.json"));
const expected=order.flatMap(x=>[...x.tasks,...x.questions].map(id=>x.lesson+"/"+id));
const id=r=>r.name+"/"+r.id;
const routes=[...load("main/"),...load("deep/")];
const sort=items=>items.slice().sort((a,b)=>id(a).localeCompare(id(b)));
assert.deepEqual(sort(routes),sort(journal.map(({rechecked,...r})=>r)));
assert.deepEqual(new Set(journal.map(id)),new Set(expected));
const tasks=f=>new Map(JSON.parse(read(f)).filter(x=>x.kind==="task"&&x.lesson.startsWith("ch04/")).map(x=>[x.lesson.slice(5)+"/"+x.id,x]));
const a=tasks(file), b=tasks(release);
assert.deepEqual(new Set(a.keys()),new Set(b.keys()));
const dir=resolve("site/assets/vendor/pyodide")+"/";
const {loadPyodide}=await import(pathToFileURL(dir+"pyodide.mjs"));
const py=await loadPyodide({indexURL:dir});
py.FS.writeFile("_dsc_harness.py",read("site/assets/harness.py"));
const run=py.pyimport("_dsc_harness").run;
await py.loadPackage(["matplotlib","pandas","duckdb"], {messageCallback(){}});
const result={ids:new Set(expected).size, attempts:journal.length, code:0, closed:0, options:0, missing:[], rechecked:[]};
for(const r of journal) {
 const k=id(r), t=a.get(k), u=b.get(k);
 if(!t) {
  assert.equal(typeof r.answer,"number");
  if(key) assert.equal(r.answer,key[r.name][r.id],k);
  assert(r.passed);
  result.options++;
  continue;
 }
 for(const f of t.files) py.FS.writeFile(f,read("site/data/"+f));
 function check(v){
  const raw=run(r.answer,v.check,v.setup||null,!!v.display);
  const x=raw.toJs({dict_converter:Object.fromEntries});raw.destroy();
  return {pass:!!x.check?.passed,type:x.error?.type};
 }
 const original=check(t);
 assert.equal(original.pass,r.passed,k);
 const current=JSON.stringify(t)===JSON.stringify(u)? original: check(u);
 result.code++;
 if(original.type==="NameError"){
  const next=journal.find(i=>id(i)===k&&i.passed);
  assert.equal(next.answer.trim(),(t.starter.trim()+"\n"+r.answer.trim()).trim(),k);
  result.missing.push(k);
 }else {
  assert(current.pass,k);
  if(!original.pass) result.rechecked.push(k);
 }
}
result.closed=expected.filter(k=>journal.some(r=>id(r)===k&&r.passed)).length;
assert.equal(result.closed,result.ids);
console.log(JSON.stringify({...result,optionsChecked:!!key},null,2));
