// Из корня: node docs/course-structure/ch15/review.mjs [экспорт] [фильтр ID]
import {readFileSync as read} from "node:fs"
import {resolve} from "node:path"
import {pathToFileURL} from "node:url"
function index(file) {
  const tasks=JSON.parse(read(file)).filter(t=>t.lesson.startsWith('ch15/') && t.kind==='task')
  const map=new Map(tasks.map(t=>[t.lesson.slice(5)+'/'+t.id,t]))
  if(map.size!==tasks.length) throw Error('Повторяются ID')
  return map
}
const base=index(new URL('./before-export.json',import.meta.url))
const current=process.argv[2]?index(process.argv[2]):base
const match=new RegExp(process.argv[3]||'.')
const cases=[]
const append=tail=>code=>code+'\n'+tail
const swap=(from,to)=>code=>code.replace(from,to)
function test(id,label,expected,modify){
  const original=base.get(id).solution,code=modify(original)
  if(code===original) throw Error(id+' без изменения '+label)
  cases.push({id,label,expected,code})
}
function pair(id,label,good,bad){
  test(id,label,true,good)
  test(id,label,false,bad)
}
const a='01-artifact/', s='02-service/', r='02b-service-run/', x='03-experiments/', d='04-deploy/', p='05-project/', f='06-final-project/'
pair(a+'contract','короткий текст и типы всех числовых полей', swap('значения {new}','значения'),swap('c not in KNOWN and','c == "avg_check" and'))
pair(a+'contract','набор категорий',swap('set(values)','set(map(str,values))'),swap('if new:', 'if new and c=="fav_category":'))
pair(a+'golden','идентичность прогнозов',swap('X_test.head(20)','X_test.iloc[:20]'),swap('golden.to_csv','golden.iloc[5, -1]+=0.01\ngolden.to_csv'))
pair(a+'release','путь к набору',swap('pd.read_csv(golden_path)','pd.read_csv(str(golden_path))'),swap('pd.read_csv(golden_path)','pd.read_csv("golden.csv")'))
pair(a+'release','контроль AUC на переданных метках',swap('auc >= card["auc_test"] - 0.01','auc + 0.01 >= card["auc_test"]'),code=>code.replace('X_test, y_test):','X_test, labels):'))
pair(s+'is-int','логические значения',swap('isinstance(x, int) and not isinstance(x, bool)','type(x) is int'),swap('isinstance(x, int) and not isinstance(x, bool)','isinstance(x, int)'))
pair(s+'is-int','нулевые значения',swap('isinstance(x, (int, float)) and not isinstance(x, bool)','type(x) in (int,float)'),swap('return isinstance(x, (int, float))','return bool(x) and isinstance(x, (int, float))'))
pair(r+'tests','верхняя граница давности',swap('v > hi','hi < v'),swap('3650','365'))
pair(r+'tests','проверка типа чека',swap('type(p["avg_check"]) not in (int, float)','type(p["avg_check"]) not in {int,float}'),swap('type(p["avg_check"]) not in (int, float) or ',''))
pair(r+"tests","принимает не кофе",swap("('кофе', 'не кофе', 'еда')","('еда','не кофе','кофе')"),swap(", 'не кофе'",""))
pair(r+'batch','запрос и ответ',append('res.index=range(5,5+len(res))'),append('res=res.iloc[::-1]'))
pair(x+'log-csv','имена полей',swap('pd.DataFrame([run]).reindex(columns=columns)','pd.DataFrame([run],columns=columns)'),swap('.reindex(columns=columns)',''))
pair(x+'reproduce','связь AUC с ID',append('check_df=check_df.iloc[::-1]'),append('check_df["reproduced"]=check_df.reproduced[::-1].to_numpy()'))
pair(x+'paired','попарная разность',swap('diff = rf - lr','diff = np.subtract(rf,lr)'),swap('diff = rf - lr','diff = rf - lr[::-1]'))
pair(d+'batch-job','ключи гостей',swap('out.to_csv','out.iloc[::-1].to_csv'),swap('out.to_csv','out.guest_id=out.guest_id[::-1].to_numpy()\n    out.to_csv'))
pair(d+'idempotent','результат двух записей',swap('int((allf["guest_id"].value_counts() > 1).sum())','allf.loc[allf.guest_id.duplicated(False),"guest_id"].nunique()'),append('allf["proba"]=allf.proba[::-1].to_numpy()\nallf.to_csv("out/all_scores.csv",index=False)'))
pair(p+'timeline','значения по датам',append('daily=daily.iloc[::-1]'),append('daily.index=daily.index[::-1]'))
pair(p+'kopecks','чеки по клиентам',append('check_by_client=check_by_client.iloc[::-1]'),append('check_by_client.index=check_by_client.index[::-1]'))
pair(p+'rollback','названия сценариев',append('campaign_share=campaign_share.iloc[:,::-1]'),append('campaign_share.columns=campaign_share.columns[::-1]'))
pair(p+'guard','границы среднего чека',swap('50 <= v <= 3000','3000 >= v >= 50'),swap('50 <= v <= 3000','50 < v < 3000'))
pair(p+'advice','решение об откате',swap('advice = 2','advice = int("2")'),swap('advice = 2','advice = 1'))
pair(d+'idempotent','повтор запуска',swap('rows_after_2 = len(pd.read_csv(path))','rows_after_2 = pd.read_csv(path).shape[0]'),swap('run_batch("export_14.csv", "out", "2026-12-14")\nrows_after_2','rows_after_2'))
pair(f+'audit','повторы обращений',swap('int(pd.read_sql("SELECT ticket_id FROM tickets", con)["ticket_id"].duplicated().sum())','q("SELECT COUNT(*)-COUNT(DISTINCT ticket_id) FROM tickets")'),swap('duplicated()','duplicated(keep=False)'))
pair(f+'target','рабочие офисы при неизвестном исходе',swap("index=active['client_id'].values","index=active['client_id'].tolist()"),swap("index=active['client_id'].values","index=active.index"))
pair(f+'target','граница квартала',swap('left.astype(int).values','left.to_numpy(dtype=int)'),swap('<= c + pd.offsets.MonthEnd','< c + pd.offsets.MonthEnd'))
pair(f+'features','порядок ID',swap('return f','return f.sort_index(ascending=False)'),swap('return f','f.index=f.index[::-1]\n    return f'))
pair(f+'features','пропуски',swap('.reindex(f.index, fill_value=0)','.reindex(f.index).fillna(0)'),swap('.reindex(f.index, fill_value=0)','.reindex(f.index).astype("Int64")'))
pair(f+'leak','порядок последнего заказа',swap('leaky.values','leaky.to_numpy()'),swap('leaky.values','leaky.to_numpy()[::-1]'))
pair(f+'models','прогнозы на общих фолдах',append('oof=pd.Series(oof,index=train.index).iloc[::-1]'),append('oof=pd.Series(oof,index=train.index[::-1])'))
pair(f+'profit','лимит три и правило',swap('call_limit = 150','call_limit = 3'),code=>code.replace('call_limit = 150','call_limit = 3').replace('index[:call_limit]\nprofit_rule','index[:150]\nprofit_rule'))
pair(f+'profit','лимит ноль',swap('call_limit = 150','call_limit = 0'),code=>code.replace('call_limit = 150','call_limit = 0').replace('index[:call_limit]\nprofit_rule','index[:150]\nprofit_rule'))
pair(f+'package','три и порядок офисов',swap('call_limit = 150','call_limit = 3'),code=>code.replace('call_limit = 150','call_limit = 3').replace('out.to_csv','out.iloc[::-1].to_csv'))
pair(f+'package','ноль и паспорт',swap('call_limit = 150','call_limit = 0'),code=>code.replace('call_limit = 150','call_limit = 0').replace('"n_calls": int(len(out))','"n_calls": 1'))
pair(f+'package','порядок golden и подмена прогноза',swap('golden.to_csv','golden.iloc[::-1].to_csv'),swap('golden.to_csv','golden.iloc[3,-1]+=0.01\ngolden.to_csv'))
pair(a+'versions','реальный размер акции',swap('round(float(np.sort(p11)[::-1][n10 - 1]), 3)','float(np.sort(p11)[-n10])\nprint(thr11, int((p11>=thr11).sum()))'),append('thr11=np.ceil(np.sort(p11)[-n10]*1000)/1000\nprint(thr11,int((p11>=thr11).sum()))'))
pair(f+'features','сохранённая июньская таблица',append('feat=feat.sort_index(ascending=False)'),append('feat.index=feat.index[::-1]'))
pair(f+'package','сохранённый классификатор',swap('type(model.steps[-1][1])','type(loaded.steps[-1][1])'),swap(/    "estimator_class":.*\n/,''))
pair(f+'package','обучающая панель',swap('full[CAT + NUM], full["churn"]','full.loc[:,CAT+NUM],full.churn'),swap('full[CAT + NUM], full["churn"]','train[CAT+NUM],train.churn'))
const dir=resolve('site/assets/vendor/pyodide')+'/'
const {loadPyodide}=await import(pathToFileURL(dir+'pyodide.mjs'))
const py=await loadPyodide({indexURL:dir})
py.FS.writeFile('_dsc_harness.py',read('site/assets/harness.py'))
const run=py.pyimport('_dsc_harness').run
const quiet={messageCallback(){},errorCallback(){}}
console.error("Node",process.version,"Pyodide",py.version)
for(const {id,label,expected,code} of cases.filter(t=>match.test(t.id) && new RegExp(process.argv[4]||".").test(t.label))){
  const t=current.get(id)
  for(const f of t.files) py.FS.writeFile(f,read('site/data/'+f))
  await py.loadPackagesFromImports([code,t.setup||'',t.check].join('\n'),quiet)
  const x=run(code,t.check,t.setup||null,!!t.display)
  const r=x.toJs({dict_converter:Object.fromEntries}); x.destroy()
  const passed=r.check?.passed??null
  console.log(JSON.stringify({id,label,expected,passed,ok:r.ok,msg:r.error?.text||r.check?.msg,out:r.out,code}))
  if(!r.ok||passed!==expected) process.exitCode=1
}
