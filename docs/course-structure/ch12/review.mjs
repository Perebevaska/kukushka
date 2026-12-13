// Из корня: node docs/course-structure/ch12/review.mjs [экспорт] > /tmp/ds12/review.jsonl
import {readFileSync as read} from "node:fs"
import {resolve} from "node:path"
import {pathToFileURL} from "node:url"
const here = name => new URL('./'+name, import.meta.url)
const tasks = JSON.parse(read(process.argv[2] || here("before-export.json"))).filter(t=>t.lesson.startsWith("ch12/") && t.kind==="task")
const byID = Object.fromEntries(tasks.map(t=>[t.id,t]))
// Изменение проверок не должно менять отправленные программы.
const initial = Object.fromEntries(JSON.parse(read(here("before-export.json")))
  .filter(t=>t.kind==="task").map(t=>[t.id,t]))
const cases = []
function pair(id, alt, err, label='', expectedSecond=false) {
  const source=initial[id].solution
  for (const [expected, transform] of [[true,alt],[expectedSecond,err]]) {
    const code = transform(source)
    if (code===source) throw Error(id+': не сделана замена')
    cases.push({id, label, expected, code})
  }
}
function swap(from,to) {return s=>s.replace(from,to)}
function append(tail) {return s=>s+'\n'+tail}
pair('select', append('fit_mask = fit_mask.iloc[::-1]\nvalid_score = valid_score.iloc[::-1]'),
    append('fit_mask.index = fit_mask.index[::-1]\nvalid_score.index = valid_score.index[::-1]'), 'порядок строк и метки масок')
pair('split', append('valid=pd.Series(valid,index=df.index).iloc[::-1]'),
    append('valid=pd.Series(valid,index=df.index[::-1])'),'маска')
pair('split', append("df=df.iloc[::-1]"),append("df.index=df.index[::-1]"),'df')
pair('split', append("X=X[X.columns[::-1]]"),append("X.index=X.index[::-1]"),'X')
pair('calendar',append('df=df.iloc[::-1]'),append('df.index=df.index[::-1]'),'порядок строк и метки')
pair('calendar',append("df['y']=df.y.astype('Int64')"),append("df['y']=df.y.astype('Int64')\ndf.iloc[0,0]=pd.NA"),'пропуск')
pair('check-order',swap('X_tr.index.max() < X_te.index.min()', 'max(X_tr.index) < min(X_te.index)'),
    swap('X_te_s.index.min()', 'X_te_s.index[0]'),'граница')
pair('check-order',append('n_later = float(n_later)'),append('n_later += 0.5'),'счётчик')
pair('noshuffle',swap('X_te.index.min()', 'X_te.index[0]'),append('test_start = str(test_start)'),'тип')
pair('noshuffle',swap('gap = round(time_error - shuffled_error, 3)', 'gap = round(time_error - shuffled_error, 3)\nprint(time_error,shuffled_error)'),
    append('gap = round(rmse_time-rmse_shuffled, 3)\nprint(gap,time_error,shuffled_error)'),'порядок округления, на этих данных числа совпадают',true)
pair('same-period',append('paired=paired.iloc[::-1]'),append('paired.index=paired.index[::-1]'),'пересечение')
pair('same-period',append('n_tail=float(n_tail)'),append('n_tail+=0.5'),'счётчик')
pair('daily',swap('full.idxmax()', 'full.iloc[::-1].idxmax()'),swap('full.idxmax()', 'weekly_mean.idxmax()'),'полные недели')
pair('daily',append("daily = daily.iloc[::-1]"),append('daily.index = daily.index[::-1]'),'ключи')
pair('zeros',append("zero_by_hour=zero_by_hour.iloc[::-1]"),append('zero_by_hour.index=zero_by_hour.index[::-1]'))
pair('toy-trend',swap('toy.rolling(7, center=True).mean()', 'toy.rolling(7).mean().shift(-3)'),s=>'toy[:] = 0\n'+s)
pair('acf-plot',swap('ax.bar(lags, acf_vals)','ax.bar(lags[::-1], acf_vals[::-1])'),swap('ax.bar(lags, acf_vals)','ax.bar(lags, [0.] + acf_vals[1:])'))
pair('leak-test',swap('1000+np.arange(int(tail.sum()))**2','2000+np.arange(int(tail.sum()))*5'),swap('in (1,-1)', 'in (1,)'))
pair('make-features',swap('s.shift(1).rolling(24).mean()', 's.rolling(24).mean().shift(1)'), swap('s = s.asfreq("h")', 's = s.sort_index()'))
pair('promo-feature',swap('return pd.Series(flags.astype(int), index=index)', 'return pd.Series(flags.astype(int), index=index).iloc[::-1]'),swap('2026-08-21','2026-08-22'))
pair('wape',swap('return np.nan','raise ValueError("нет заказов")'),swap('np.abs(fact - pred).sum()', 'np.abs(fact - pred)[fact>0].sum()'))
pair('horizon-gap',swap('res["day"] / res["hour"] - 1','(res["day"] - res["hour"]) / res["hour"]'),swap('(24, 48, 168), 24','(24, 48, 168), 1'))
pair('leak-horizon',swap('rmse_leak < rmse_fair','rmse_fair > rmse_leak'),swap('(24, 48, 168), 24','(24, 48, 168), 1'))
pair('baseline',swap('y[valid_score]', 'y.loc[valid_score]'),swap('valid_score = (valid & (y.index < "2026-07-31 20:00") & y.notna())','valid_score = valid'))
pair('final',append('pred_test=pd.Series(pred_test,index=X[test].index).iloc[::-1]'),append('pred_test=pd.Series(pred_test,index=X[test].index[::-1])'))
pair('staffing',append('needed=pd.Series(needed,index=y_test.index).iloc[::-1]'),append('needed=pd.Series(needed,index=y_test.index[::-1])'))
pair('staffing',swap('np.ceil(y_test.values / 6)', '(y_test.values + 5) // 6'),swap('np.ceil(y_test.values / 6)', 'y_test.values // 6 + 1'),'граница шести')
pair('quantile',swap('np.ceil(y_test.values / 6)', '(y_test.values + 5) // 6'),swap('y_test.values[open_hours]<=p[open_hours]', 'y_test.values<=p'))
pair('select',append('valid_score = valid_score.to_numpy()'),append('valid_score = valid_score.astype(int)'),'логический тип')
pair('baseline',append('print(rmse_base)'),s=>s.replaceAll('[valid_score', '[valid')+'\nprint(rmse_base)','применение маски')
pair('folds',swap('train_sizes, test_starts =', 's=s.sample(frac=1,random_state=0).sort_index()\ntrain_sizes, test_starts ='),
    swap('s.index[te[0]]', 's.index[te[1]]'))
pair('grid',swap('[0.05, 0.1]', '[0.1, 0.05]'),swap('gap=28', 'gap=27'))
// Две одинаково успешные полные недели, по краям более высокие, но неполные.
const tie=Array.from({length:16*24},(_,i)=>new Date(Date.UTC(2026,4,31,i)).toISOString().slice(0,19)+','+(i<24||i>=15*24?100:10))
for (const reverse of [false,true]) {
   const code=initial.daily.solution.replace('full.idxmax()',reverse?'full.iloc[::-1].idxmax()':'full.index[0]')
   cases.push({id:'daily',label:'два максимума, синтетика',expected:true,code,custom:'datetime,orders\n'+tie.join('\n')+'\n'})
}
const dir=resolve('site/assets/vendor/pyodide')+'/'
const {loadPyodide}=await import(pathToFileURL(dir+'pyodide.mjs'))
const py=await loadPyodide({indexURL:dir})
py.FS.writeFile('_dsc_harness.py',read('site/assets/harness.py'))
const run=py.pyimport('_dsc_harness').run
const quiet={messageCallback(){},errorCallback(){}}
for(const {id,label,expected,code,custom} of cases) {
  const t=byID[id]
  for(const f of t.files) py.FS.writeFile(f,custom??read('site/data/'+f))
  await py.loadPackagesFromImports([code,t.setup||'',t.check].join('\n'),quiet)
  const x=run(code,t.check,t.setup||null,!!t.display)
  const r=x.toJs({dict_converter:Object.fromEntries}); x.destroy()
  const passed=r.check?.passed??null
  console.log(JSON.stringify({id:t.lesson+'/'+id,label,expected,passed,ok:r.ok,msg:r.error?.text||r.check?.msg,out:r.out,code}))
  if(!r.ok||passed!==expected) process.exitCode=1
}

py.FS.writeFile('app_orders.csv',read('site/data/app_orders.csv'))
console.error('Pyodide',py.version)
py.setStdout({batched:line=>console.error(line)})
const functions = [byID['horizon-gap'].setup, 'hourly_make = make', byID.split.setup,
  byID.split.setup.replace('def make(', 'def earlier_make(').replace('shift(28)', 'shift(29)')].join('\n')
await py.runPythonAsync(functions+'\n'+read(here("review-issue.py"),'utf8'),{globals:py.runPython('dict()')})
