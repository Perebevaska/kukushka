import {resolve} from 'node:path';
const {loadPyodide}=await import(resolve('site/assets/vendor/pyodide/pyodide.mjs'));
import { readFile } from 'node:fs/promises';
const base=resolve('site/assets/vendor/pyodide')+'/';
const py=await loadPyodide({indexURL:base});
const harness=await readFile('./site/assets/harness.py','utf8');
py.FS.writeFile('/harness.py',harness); py.runPython("import sys; sys.path.insert(0, '/')\nimport harness");
const cards=JSON.parse(await readFile('build/luna-old-cards.json','utf8'));
const pick=(l,id)=>cards.find(x=>x.lesson.endsWith(l)&&x.id===id);
function test(label, code, check, setup='') {
  py.globals.set('code_js',code); py.globals.set('check_js',check); py.globals.set('setup_js',setup);
  const res=py.runPython(`harness.run(code_js, check_js, setup_js)`);
  console.log(label, JSON.stringify(res.toJs({dictConverter:Object.fromEntries})));
}
const cases=[
 ['04/queue solution',pick('04-lists','queue').solution,pick('04-lists','queue')],
 ['04/top3 solution',pick('04-lists','top3').solution,pick('04-lists','top3')],
 ['09/avg-zero solution',pick('09-functions','avg-zero').solution,pick('09-functions','avg-zero')],
 ['09/count-by solution',pick('09-functions','count-by').solution,pick('09-functions','count-by')],
 ['11/filter solution',pick('11-comprehensions','filter').solution,pick('11-comprehensions','filter')],
 ['11/top-key solution',pick('11-comprehensions','top-key').solution,pick('11-comprehensions','top-key')],
 ['09b/spaces solution',pick('09b-style','spaces').solution,pick('09b-style','spaces')],
 ['09b/tidy solution',pick('09b-style','tidy').solution,pick('09b-style','tidy')],
 ['13/write solution',pick('13-files','write').solution,pick('13-files','write')],
];
for(const [label,code,c] of cases) test(label,code,c.check,c.setup);
const f=pick('11-comprehensions','filter');
test('11/filter plausible wrong boundary',f.solution.replace('if c < 300','if c <= 300'),f.check,f.setup);
const spaces=pick('09b-style','spaces');
test('09b/spaces missing arithmetic padding',spaces.solution.replace('cups * price','cups*price'),spaces.check,spaces.setup);
const wrongTop=pick('11-comprehensions','top-key');
test('11/top-key wrong key',wrongTop.solution.replace('max(counts, key=counts.get)','max(counts)'),wrongTop.check,wrongTop.setup);
console.log('14 file check is a runtime check on generated report; starter contains only comments, no self-contained solution.');
