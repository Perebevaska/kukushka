// Из корня проекта передать свежий экспорт и, при желании, исходный.
import { readFileSync as read } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
const dir = resolve("site/assets/vendor/pyodide") + "/";
const { loadPyodide } = await import(pathToFileURL(dir + "pyodide.mjs"));
const py = await loadPyodide({ indexURL: dir });
py.FS.writeFile("_dsc_harness.py", read("site/assets/harness.py"));
const run = py.pyimport("_dsc_harness").run;
await py.loadPackage(["matplotlib","pandas"], {messageCallback(){}});
const [file, initial="docs/course-structure/ch04/before-export.json"] = process.argv.slice(2);
function get(path) {
  return new Map(JSON.parse(read(path)).filter(t=>t.lesson.startsWith("ch04/")&&t.check)
    .map(t=>[t.lesson.slice(5,7)+"/"+t.id, t]));
}
const final = get(file), base = get(initial);
const cases = [];
function probe(id, intended, description, ...changes) {
  let code=final.get(id).solution;
  for (const [a,b] of changes) {
    if (!code.includes(a)) throw Error(id+" cannot find "+a);
    code=code.replace(a,b);
  }
  cases.push({id,intended,description,code});
}
probe("01/cities",true,"Периоды W",['pd.Grouper(key="datetime", freq="W")','df.datetime.dt.to_period("W")']);
probe("01/cities",false,"Подмена года",["pv.plot(","pv.index = pv.index - pd.Timedelta(weeks=52)\npv.plot("]);
probe("04/grouped",true,"Обратный порядок столбцов с легендой",["pv.plot","pv.iloc[:,::-1].plot"]);
probe("04/grouped",false,"Обратный порядок только в легенде",["ax.set_ylabel","ax.legend(list(pv.columns[::-1]))\nax.set_ylabel"]);
probe("04/heatmap",true,"Часы вида 09:00",["ax.set_xticklabels(pv.columns)",'ax.set_xticklabels([f"{h:02d}:00" for h in pv.columns])']);
probe("04/heatmap",false,"Подмена столбцов",["ax.set_xticklabels(pv.columns)",'ax.set_xticklabels(pv.columns[::-1])']);
probe("05/full-weeks",true,"Линия pandas",['ax.plot(weekly_late.index, weekly_late.values','weekly_late.plot(ax=ax']);
probe("05/full-weeks",false,"Сдвиг времени",['ax.plot(weekly_late.index','ax.plot(weekly_late.index + pd.Timedelta(hours=12)']);
probe("05/two-lines",true,"Сглаживание с седьмого дня",['daily.index, daily.rolling(7).mean().values','daily.index[6:], daily.rolling(7).mean().dropna()']);
probe("05/two-lines",false,"Перепутанные подписи",['ax.legend()','ax.legend(["7 дней","по дням"])']);
probe("05/twin",true,"Сглаживание с седьмого дня",['day.index, day["mean"].rolling(7).mean()', 'day.index[6:], day["mean"].rolling(7).mean().dropna()']);
probe("05/twin",false,"Два отдельных графика",['fig, ax = plt.subplots(figsize=(9, 3.5))','fig, (ax, ax2) = plt.subplots(2, 1, figsize=(9, 6))'],['ax2 = ax.twinx()', '']);
probe("05/index100",true,"Обратный порядок городов",["idx.plot","idx.iloc[:,::-1].plot"]);
probe("06/binned",true,"Сначала число, затем медиана",["bins_t = ok","bins_t = ok"],["fig, ax","bins_t = bins_t[['n','median_min']]\nfig, ax"]);
probe("06/binned",false,"Частоты вместо медиан",['bins_t["median_min"]','bins_t["n"]']);
probe("07/title",true,"Ось X в обратном порядке",['ax.bar(m.index, m.values)','ax.bar(m.index[::-1], m.values[::-1])\nax.invert_xaxis()']);
probe("07/title",false,"Высоты в обратном порядке",['m.values)','m.values[::-1])']);
probe("09/factors",true,"Доли с одним знаком",['.sort_values(ascending=False)\nfig, ax','.sort_values(ascending=False).round(1)\nfig, ax']);
probe("09/factors",false,"Потеря соответствия долей и названий",['ax.bar(t.index','ax.bar(t.index[::-1]']);
probe("09/weekly",true,"Обратная последовательность кривых",['weeks.rename','weeks.iloc[:, ::-1].rename']);
probe("09/weekly",false,"Перепутанная легенда",['    ax.set_ylabel','    ax.legend(["Снег", "Опоздания"])\n    ax.set_ylabel']);
probe("09/weekly",false,"Вместо воскресенья понедельник",['    weeks.rename','    weeks.shift(freq="D").rename']);
for(const [id, variable] of [["05/retention","ret"],["05/sticky","monthly"],["05/dau-max","dau"]]) {
 const code = final.get(id).solution;
 cases.push({id,intended:true,description:"Перестановка с датами",code:code+"\n"+variable+" = "+variable+".iloc[::-1]"});
 const index = variable+".index";
 cases.push({id,intended:false,description:"Подмена года",code:code+"\n"+index+" = "+index+'.astype(str).str.replace("2026", "2025")'});
}
for(const code of JSON.parse(read("docs/course-structure/ch04/expert-no-pie.json"))) {
 cases.push({id:"07/no-pie",intended:true,description:"Ноябрьская программа",code});
}
const period="2026-09-07/2026-09-20";
cases.push({id:"09/weekly",intended:true,description:period,code:final.get("09/weekly").solution});
cases.push({id:"09/weekly",intended:false,description:period,code:final.get("09/weekly").solution.replace("share.loc[days == 7]", "share.iloc[1:-1]")});
if (process.env.PREVIOUS) {
  await py.loadPackage("duckdb", {messageCallback(){}});
  cases.length = 0;
  for (const line of read(process.env.PREVIOUS, "utf8").trim().split("\n")) {
    const {id,code,passed} = JSON.parse(line);
    if(passed) cases.push({id:id.slice(0,2)+id.slice(id.indexOf("/")),intended:true,description:id,code});
  }
}
for(const {id,intended,description,code} of cases) {
 const result={id:final.get(id).lesson.slice(5)+"/"+final.get(id).id,intended,description};
 for(const [name,src] of [["base",base],["current",final]]) {
  const t=src.get(id);
  for(const path of t.files) py.FS.writeFile(path,read("site/data/"+path));
  if (description===period) {
    const rows=read("site/data/deliveries.csv","utf8").trim().split("\n");
    const subset=rows.filter((row,i)=>i===0||row.match(/2026-09-(0[789]|1[0-9]|20)/));
    if(subset.length<100 || subset.length>500) throw Error("Даты не найдены");
    py.FS.writeFile("deliveries.csv", subset.join("\n")+"\n");
  }
  const raw=run(code,t.check,t.setup||null,!!t.display);
  const x=raw.toJs({dict_converter:Object.fromEntries}); raw.destroy();
  if (!x.ok || !x.check) throw Error(description+" "+(x.error?.text || "нет вердикта"));
  result[name]=x.check.msg;
  result[name+"Pass"]=!!x.check?.passed;
 }
 console.log(JSON.stringify(result));
}
