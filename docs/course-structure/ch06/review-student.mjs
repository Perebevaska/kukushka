// node docs/course-structure/ch06/review-student.mjs /tmp/ds06/final.json /tmp/ds06/lessons
import {readFileSync as read, writeFileSync} from "node:fs"
import {loadPyodide} from "../../../site/assets/vendor/pyodide/pyodide.mjs"
import assert from "node:assert/strict"
const here = new URL(".", import.meta.url)
const get = x=>JSON.parse(read(new URL(x,here)))
const py = await loadPyodide({indexURL: process.cwd()+"/site/assets/vendor/pyodide/"})
await py.loadPackage(["numpy","pandas","scikit-learn","matplotlib"], {messageCallback(){}})
py.FS.writeFile("review_harness.py",read("site/assets/harness.py"))
const run = py.runPython("import review_harness; review_harness.run")
const ids = get("before.json").flatMap(t=>[...t.tasks,...t.questions].map(id=>t.lesson+"/"+id))
const journal = read(new URL("student/attempts.jsonl",here),"utf8").trim().split("\n").map(line=>JSON.parse(line))
const all = JSON.parse(read(process.argv[2])).filter(t=>t.lesson.startsWith("ch06/") && t.kind==="task")
const keys = {}
for (const {lesson,questions} of get("before.json")) {
    const source = read("content/ch06/"+lesson+".md","utf8")
    const correct = [...source.matchAll(/^- \[x\] (.*)$/gm)].map(m=>m[1])
    const visible = read(process.argv[3]+"/"+lesson+".md","utf8")
    const parts = visible.split(/^(?:c|q)\d+[\w-]* /gm).slice(1)
    assert.equal(questions.length,correct.length)
    assert.equal(questions.length,parts.length)
    keys[lesson] = {}
    for (const [i,id] of questions.entries()) {
        const match = [...parts[i].matchAll(/^(\d+)\) (.*)$/gm)].find(m=>m[2]===correct[i])
        assert.ok(match,lesson+"/"+id)
        keys[lesson][id] = Number(match[1])
    }
}
const orig = get("study-tasks.json")
const results = {pyodide:py.version, practice:0, predict:0, quiz:0, test:0, previous:[], withoutHints:0}
assert.equal(ids.length,146)
assert.equal(all.length,98)
assert.equal(journal.length,new Set(ids).size)
assert.deepEqual(new Set(ids),new Set(journal.map(t=>t.name+"/"+t.id)))
function submit(t,code) {
    for(const f of t.files) py.FS.writeFile(f,read("site/data/"+f))
    const result = run(code,t.check,t.setup,t.display)
    const got = result.toJs({dict_converter:Object.fromEntries})
    result.destroy()
    assert.equal(got.check?.passed,true,t.lesson+"/"+t.id+": "+(got.check?.msg || got.error?.text))
}
for (const item of journal){
    const t = all.find(t=>t.lesson==="ch06/"+item.name && t.id===item.id)
    assert.equal(item.passed,true)
    assert.equal(item.help,"без подсказки")
    results.withoutHints++
    if (t){
        submit(t,item.answer)
        results.practice++
        for(const prior of orig.filter(k=>k.lesson===t.lesson && k.id===item.id)){
            submit(prior,item.answer)
            results.previous.push(t.lesson+"/"+t.id)
        }
    } else {
        assert.equal(typeof item.answer,"number")
        assert.equal(item.answer,keys[item.name][item.id])
        results[item.name==="test"?"test":item.id.startsWith("q")?"predict":"quiz"]++
    }
}
console.log(results)
writeFileSync(new URL("review-student.json",here),JSON.stringify(results,null,2)+"\n")
