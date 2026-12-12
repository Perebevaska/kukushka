// Проверка двух сохранённых попыток и одиночных изменений на экспорте курса.
import { readFileSync as read } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
const dir = resolve("site/assets/vendor/pyodide") + "/";
const { loadPyodide } = await import(pathToFileURL(dir + "pyodide.mjs"));
const py = await loadPyodide({ indexURL: dir });
py.FS.writeFile("_dsc_harness.py", read("site/assets/harness.py"));
py.FS.writeFile("orders_3m.csv", read("site/data/orders_3m.csv"));
const run = py.pyimport("_dsc_harness").run;
await py.loadPackage(["matplotlib","pandas"], {messageCallback(){}});
const task = JSON.parse(read(process.argv[2])).find(t=>t.lesson==="ch04/07-readable" && t.id==="percent-axis");
const [first,second] = read("docs/course-structure/ch04/student/main/attempts.jsonl","utf8").trim().split("\n").map(JSON.parse)
  .filter(t=>t.name==="07-readable"&&t.id==="percent-axis").map(t=>t.answer);
const cases=[
  ["Первая попытка",true,first],
  ["Округлены только длины полос",true,first.replace("visual = pct.","visual = shares.")],
  ["Вторая попытка",true,second],
  ["Перепутанные каналы",false,second.replace("visual.index,","visual.index[::-1],")],
  ["Нет округления в shares",false,second.replace(".round(1)","")],
  ["Ошибка длины на один пункт",false,second.replace("visual.values","visual.values + [1,0,0]")],
  ["Самый большой канал внизу",false,first.replace("visual = pct.sort_values()","visual = shares.sort_values(ascending=False)")],
];
for(const [description,intended,code] of cases){
  const raw=run(code,task.check,task.setup||null,!!task.display);
  const x=raw.toJs({dict_converter:Object.fromEntries}); raw.destroy();
  if (!x.ok || !x.check) throw Error(description+" "+(x.error?.text || "нет вердикта"));
  console.log(JSON.stringify({description,intended,code,passed:x.check.passed,msg:x.check.msg}));
  if (intended!==x.check.passed) process.exitCode=1;
}
