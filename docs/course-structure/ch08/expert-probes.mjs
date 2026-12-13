import {readFileSync as read} from "node:fs"
import {pathToFileURL} from "node:url"
import {resolve} from "node:path"
const {current, trials} = JSON.parse(read(process.argv[2]))
const indexURL=resolve("site/assets/vendor/pyodide")+"/"
const {loadPyodide} = await import(pathToFileURL(indexURL+"pyodide.mjs").href)
const py = await loadPyodide({indexURL})
const quiet = {messageCallback(){}, errorCallback(){}}
for(const f of new Set(Object.values(current).flatMap(x=>x.files))) py.FS.writeFile(f,read("site/data/"+f))
py.FS.writeFile("harness.py",read("site/assets/harness.py"))
await py.loadPackagesFromImports("import sqlite3, sklearn, pandas, numpy",quiet)
py.runPython('import sys; sys.path.insert(0,"/home/pyodide"); import harness, numpy, pandas, sklearn')
if (trials.some(t=>t.code.includes("matplotlib"))) await py.loadPackagesFromImports("import matplotlib.pyplot",quiet)
const run=py.pyimport("harness").run
console.log(JSON.stringify({pyodide:py.version,python:py.runPython("sys.version.split()[0]"),numpy:py.runPython("numpy.__version__"),pandas:py.runPython("pandas.__version__"),sklearn:py.runPython("sklearn.__version__")}))
for(const {code,...test} of trials){
    const it=current[test.id]
    const r=run(code,it.check,it.setup,it.display)
    const {check,error,out}=r.toJs({dict_converter:Object.fromEntries})
    r.destroy()
    console.log(JSON.stringify({...test,...check,error,out}))
}
