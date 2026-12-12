// Проверка двух сохранённых попыток и одиночных изменений на экспорте курса.
import { readFileSync as read } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
const dir = resolve("site/assets/vendor/pyodide") + "/";
const { loadPyodide } = await import(pathToFileURL(dir + "pyodide.mjs"));
const py = await loadPyodide({ indexURL: dir });
py.FS.writeFile("_dsc_harness.py", read("site/assets/harness.py"));
py.FS.writeFile("deliveries.csv", read("site/data/deliveries.csv"));
const run = py.pyimport("_dsc_harness").run;
await py.loadPackage(["matplotlib","pandas"], {messageCallback(){}});
const task = JSON.parse(read(process.argv[2])).find(t=>t.lesson==="ch04/09-project" && t.id==="factors");
const [first,second] = read("docs/course-structure/ch04/student/main/attempts.jsonl","utf8").trim().split("\n").map(JSON.parse)
  .filter(t=>t.name==="09-project"&&t.id==="factors").map(t=>t.answer);
const cases=[
  ["Первая попытка, проценты и счётчики",true,first],
  ["Вторая попытка, только доля",true,second],
  ["Процент с пробелами и счётчиками",true,first.replace('% ({row.late}/{row.n})',' % ({row.late} / {row.n})')],
  ["Доля с неверным процентом",false,first.replace("100*row.rate","100*row.rate + 1")],
  ["Верный процент, неверный числитель",false,first.replace("{row.late}","{row.late + 1}")],
  ["Верный процент, неверный знаменатель",false,first.replace("{row.n}","{row.n + 1}")],
  ["Та же доля, удвоенные счётчики",false,first.replace("{row.late}/{row.n}","{row.late * 2}/{row.n * 2}")],
  ["Подписи у чужих столбцов",false,first.replace("by_top.itertuples()","by_top.iloc[::-1].itertuples()")],
  ["Чужие категории при верных подписях",false,first.replace("by_top.index.astype(str)","by_top.index[::-1].astype(str)")],
];
for(const [description,intended,code] of cases){
  const raw=run(code,task.check,task.setup||null,!!task.display);
  const x=raw.toJs({dict_converter:Object.fromEntries}); raw.destroy();
  if (!x.ok || !x.check) throw Error(description+" "+(x.error?.text || "нет вердикта"));
  console.log(JSON.stringify({description,intended,code,passed:x.check.passed,msg:x.check.msg}));
  if (intended!==x.check.passed) process.exitCode=1;
}
