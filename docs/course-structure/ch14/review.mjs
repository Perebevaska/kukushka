// Из корня: node docs/course-structure/ch14/review.mjs [экспорт] [фильтр ID]
import {readFileSync as read} from "node:fs"
import {resolve} from "node:path"
import {pathToFileURL} from "node:url"
function index(file) {
  const tasks=JSON.parse(read(file)).filter(t=>t.lesson.startsWith('ch14/') && t.kind==='task')
  const map=new Map(tasks.map(t=>[t.lesson.slice(5)+'/'+t.id,t]))
  if(map.size!==tasks.length) throw Error('Повторяются ID')
  return map
}
const base=index(new URL('./before-export.json',import.meta.url))
const current=process.argv[2]?index(process.argv[2]):base
const match=new RegExp(process.argv[3]||'.')
const cases=[]
const append=tail=>code=>code+'\n'+tail
const prefix=head=>code=>head+'\n'+code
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
const p='05-project/', c='04-cnn/', d='04c-detection/', b='04b-transfer/'
pair(p+'day','вечер, точное число обнаруженных',swap('tm >= "18:00"','~(tm < "18:00")'),append('n_found_evening += 1'))
pair(p+'day','привязка прогнозов',append('pred_raw=pred_raw.tolist()'),append('pred_raw[:12]=np.roll(pred_raw[:12],1)'))
pair(p+'fix','точность и полнота',append('pred_norm=pred_norm.tolist()'),append('recall_empty=round(float((found-1)/((yD==0)&ev).sum()),3)'))
test(p+'fix','переставлены прогнозы',false,append('pred_norm[:12]=np.roll(pred_norm[:12],1)'))
const a=p+'alerts'
const calls=append('alerts=alerts.iloc[::-1]')
pair(a,'номер ячейки в списке',calls,append('alerts.slot+=0.1'))
const checkGap=code=>append(`trial=pd.DataFrame(dict(slot=[7]*4,time=["09:15","09:00","10:00","09:45"],pred=[0]*4))
print(alert_table(trial)[7].loc[lambda x:x].index.tolist())`)(code)
pair(a,'пропуск после сигнала',code=>checkGap(swap('confirmed &= empty.shift(lag, fill_value=False)','confirmed = confirmed & empty.shift(lag, fill_value=False)')(code)),code=>checkGap(swap('return confirmed & ~confirmed.shift(fill_value=False)',`observed = frame.pivot(index="time",columns="slot",values="pred").reindex(empty.index)
    result = confirmed.copy()
    for slot in observed:
        seen = False
        for t, value in observed[slot].items():
            if pd.notna(value) and value != 0:
                seen = False
            result.loc[t,slot] = confirmed.loc[t,slot] and not seen
            seen |= bool(result.loc[t,slot])
    return result`)(code)))
pair(a,'два дня по ключам',swap('next_df = predict_next_day()', 'next_df = predict_next_day().sample(frac=1,random_state=92)'),append('next_df.slot=next_df.slot.shift(1,fill_value=0)'))
pair(a,'пересчёт эпизодов',append('next_metrics=dict(reversed(next_metrics.items()))'),append('next_metrics=episode_metrics(df,alert_table(df,chosen_k))'))
pair(a,'бюджет',swap('m["delay_total"]','sum([m["delay_total"]])'),append('policy_table["cost"]+=policy_table.delay_minutes-policy_table.delay_total'))
pair(a,'ключи флагов',prefix('df=df.sample(frac=1,random_state=90)'),append('P.columns=P.columns[::-1]'))
pair(p+'hours','порядок столбцов',append('empty_hours=empty_hours.iloc[::-1,::-1]'),append('empty_hours.columns=empty_hours.columns[::-1]'))
pair(p+'hours','состав строк',append('df=df.iloc[::-1]'),append('empty_hours.loc["итого"]=empty_hours.sum()'))
pair(p+'hours','строки журнала',append('df=df.sample(frac=1,random_state=90)'),append('df.slot=df.slot[::-1].to_numpy()'))
const scatter=delta=>swap(/ax = bright.plot[\s\S]+/,'fig,ax=plt.subplots()\ny=bright.to_numpy().copy()\ny[15]+='+delta+'\nax.scatter(bright.index,y)')
pair(p+'light','точки',scatter(0),scatter(.01))
pair(p+'light','шкала',prefix("XD=np.load('showcase_day.npz')['X']"),swap('ax = bright.plot','ax = (bright*255).plot'))
pair(p+'restock','длительность',append('schedule_scenarios=schedule_scenarios.iloc[::-1,::-1]'),swap('[:60]','[:]'))
pair(p+'restock','наблюдаемые часы',append('observed_by_product=observed_by_product.iloc[::-1]'),prefix('df=df[df.time!="12:45"]'))
pair('01-pixels/crop','центр кадра',swap('8:24, 8:24','8:-8,8:-8'),swap('8:24, 8:24','9:25,8:24'))
pair('01-pixels/overflow','предел яркости',swap('astype(float)','astype(np.float32)'),swap('np.round(img.astype(float) * k)','np.round(img.astype(float) * k).astype(np.uint8)'))
for(const id of ['formats','quality']) pair('01b-files/'+id,'разность яркостей',swap(/astype\(int\)/g,'astype(np.int16)'),swap(/.astype\(int\)/g,''))
pair('01b-files/quality','доля до округления',code=>swap('round(size / raw, 3)','size / raw')(code).replace('print(table)','table=table.round({"share":3})\nprint(table)'),swap('q_half = max','q_half = min'))
pair('02-filters/conv','окно и ядро',swap('(img[i:i + k, j:j + k] * kernel).sum()','np.sum(img[i:i+k,j:j+k]*kernel)'),swap('* kernel','* kernel[::-1,::-1]'))
pair('02-filters/features','знак четвёртого отклика',swap('if i < 3:', 'if i != 3:'),swap('if i < 3:', 'if i <= 3:'))
pair('03-classic/augment','сдвиг на фоне',swap('cropped[:, 4:] = frame[:, :-4]','cropped[:,4:]=wrapped[:,4:]'),swap('cropped[:, 4:] = frame[:, :-4]','cropped=wrapped.copy()'))
pair('03-classic/light','знак нормировки',swap('(A - A.mean(axis=1, keepdims=True))','(A - A.mean(axis=1)[:,None])'),swap('(A - A.mean(axis=1, keepdims=True))','(A.mean(axis=1,keepdims=True) - A)'))
pair(c+'layer','другой вход',swap('zip(W, b)','zip(W, b, strict=True)'),swap('zip(W, b)','zip(W1, b1)'))
pair(c+'layer','форма карт',swap('.max(axis=(2, 4))','.max(axis=4).max(axis=2)'),swap('c, h, w = maps.shape','c,h,w=6,32,32'))
pair(c+'out-size','свёртка с шагом',swap('(n + 2 * pad - k) // stride + 1','1+(n-k+pad+pad)//stride'),swap('(n + 2 * pad - k) // stride + 1','(n+2*pad-k+1)//stride'))
pair(b+'head','новая голова',swap('n_in * n_classes + n_classes','(n_in+1)*n_classes'),swap('n_in * n_classes + n_classes','n_in*n_classes+4'))
pair(b+'frozen-bug','размороженные блоки',swap('if grad and k != "fc"','if k!="fc" and grad'),swap('if grad and k != "fc"','if grad'))
pair(b+'folders','метка и изображение',append('X,y=X[::-1], y[::-1]'),append('y=y[::-1]'))
test(b+'folders','лишняя метка',false,append('y=np.append(y,0)'))
test(b+'folders','дробная метка',false,append('y=y.astype(float)\ny[0]+=.1'))
pair(d+'iou-hand','объединение',swap('round(inter / union, 3)','round(inter * (1 / union),3)'),swap(' - inter',''))
pair(d+'iou','двойной разрыв',swap('iou(p, t)','iou(t,p)'),swap('max(0, w) * max(0, h)','max(0,w*h)'))
pair(d+'match','порог совпадения',swap('best_iou >= 0.5','2*best_iou>=1'),swap('best_iou >= 0.5','best_iou > 0.5'))
pair(d+'match','свободная цель',swap('sorted(dets, key=lambda d: -d[1])','sorted(dets,key=lambda d:d[1],reverse=True)'),swap(' if j not in used',''))
test(d+'match','по порядку входа',false,swap('sorted(dets, key=lambda d: -d[1])','dets'))
pair(d+'nms','порог подавления',swap('iou(box, kb) <= thr','thr >= iou(box,kb)'),swap('iou(box, kb) <= thr','iou(box, kb) < thr'))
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
