// Из корня: node docs/course-structure/ch15/review-extra.mjs /tmp/ds15/final.json
import {readFileSync as read} from "node:fs"
import {resolve} from "node:path"
import {pathToFileURL} from "node:url"
import assert from "node:assert/strict"
const source=JSON.parse(read(new URL("before-export.json",import.meta.url)))
const current=JSON.parse(read(process.argv[2])).filter(t=>t.lesson.startsWith('ch15/'))
const dir=resolve('site/assets/vendor/pyodide')+'/'
const {loadPyodide}=await import(pathToFileURL(dir+'pyodide.mjs'))
const py=await loadPyodide({indexURL:dir})
py.FS.writeFile('_dsc_harness.py',read('site/assets/harness.py'))
const run=py.pyimport('_dsc_harness').run
const quiet={messageCallback(){},errorCallback(){}}
console.log("Node",process.version,"Pyodide",py.version)
for(const [version,list] of [['А',source],['Д',current]]) {
  function card(id) {
    return list.find(t=>t.kind==='task'&&t.id===id)
  }
  async function check(id,description,change,expected) {
    const t=card(id), code=change(t.solution)
    for(const f of t.files) py.FS.writeFile(f,read('site/data/'+f))
    await py.loadPackagesFromImports([code,t.setup||'',t.check].join('\n'),quiet)
    const x=run(code,t.check,t.setup||null,!!t.display)
    const r=x.toJs({dict_converter:Object.fromEntries}); x.destroy()
    console.log(version,id,description,Boolean(r.check?.passed),r.error?.text||r.check?.msg||'OK')
    assert(r.ok)
    assert.equal(r.check?.passed,expected)
  }
  for(const f of card("versions").files) py.FS.writeFile(f,read("site/data/"+f))
  const prep=card('versions').setup+'\nv10.named_steps["prep"] is v11.named_steps["prep"]'
  await py.loadPackagesFromImports(prep,quiet)
  const shared=py.runPython(prep)
  console.log(version,'versions общий объект подготовки',shared)
  if(version==='Д') assert(!shared)
  await check('golden','строки вместе',s=>s.replace('golden.to_csv','golden.iloc[::-1].to_csv'),version==='Д')
  await check('golden','только прогнозы',s=>s.replace('golden.to_csv','golden["expected"]=golden.expected[::-1].to_numpy()\ngolden.to_csv'),false)
  await check('parse-log','строки вместе',s=>s+'\nlog=log.iloc[::-1].reset_index(drop=True)\npayload_df=payload_df.iloc[::-1].reset_index(drop=True)',version==='Д')
  await check('parse-log','только журнал',s=>s+'\nlog=log.iloc[::-1].reset_index(drop=True)',version==='А')
}
