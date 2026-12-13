import {readFileSync as read} from 'node:fs'
import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
const base = '/tmp/ds15/'
const dir = resolve('site/assets/vendor/pyodide') + '/'
const {loadPyodide} = await import(pathToFileURL(dir + 'pyodide.mjs'))
const py = await loadPyodide({indexURL: dir})
py.FS.writeFile('_dsc_harness.py', read('site/assets/harness.py'))
const run = py.pyimport('_dsc_harness').run
const tasks = new Map(JSON.parse(read(base + 'final.json')).filter(t=>t.lesson==='ch15/06-final-project' && t.kind==='task').map(t=>[t.id,t]))
console.error(`Node ${process.version} Pyodide ${py.version}`)
for (const {task,id,name,expected,code,setup_extra} of JSON.parse(read(base + 'practice-cases.json'))) {
  const t = tasks.get(task)
  const location = `/tmp/case-${task}`
  try { py.FS.mkdir(location) } catch {}
  py.FS.chdir(location)
  for (const f of py.FS.readdir(location)) if (f !== '.' && f !== '..') py.FS.unlink(f)
  for (const f of t.files) py.FS.writeFile(f,read('site/data/' + f))
  const setup = `${t.setup}\n${setup_extra}`
  await py.loadPackagesFromImports([setup,code,t.check].join('\n'),{messageCallback(){},errorCallback(){}})
  const response = run(code,t.check,setup,!!t.display)
  const result = response.toJs({dict_converter:Object.fromEntries}); response.destroy()
  const passed = result.check?.passed
  console.log(JSON.stringify({task,name,expected,passed,ok:result.ok,msg:result.error?.text || result.check?.msg}))
  if (!result.ok || passed!==expected) process.exitCode = 1
}
