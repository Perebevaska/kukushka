// Из корня: node docs/course-structure/ch13/review.mjs [экспорт] > /tmp/ds13/review.jsonl
import {readFileSync as read} from "node:fs"
import {resolve} from "node:path"
import {pathToFileURL} from "node:url"
const here = name => new URL('./'+name, import.meta.url)
function index(file) {
  const tasks=JSON.parse(read(file)).filter(t=>t.lesson.startsWith('ch13/')&&t.kind==='task')
  const map=new Map(tasks.map(t=>[t.id,t]))
  if(map.size!==tasks.length) throw Error('Повторяются ID')
  return map
}
const base=index(here('before-export.json'))
const current=process.argv[2]?index(process.argv[2]):base
const cases=[]
const append=tail=>code=>code+'\n'+tail
const prefix=head=>code=>head+'\n'+code
const swap=(from,to)=>code=>code.replace(from,to)
function test(id,label,expected,modify,fixture) {
  const original=base.get(id).solution,code=modify(original)
  if(code===original) throw Error(id+' без изменения '+label)
  cases.push({id,label,expected,code,fixture})
}
function pair(id,label,good,bad,fixture){
  test(id,label,true,good,fixture)
  test(id,label,false,bad,fixture)
}
const shuffled=prefix("n=n.sample(frac=1,random_state=51)")
const dedup=prefix("n=n.drop_duplicates('text')")
pair("score","привязка к ID",append("n=n.iloc[::-1]"),append("n['review_id']=n.review_id.to_numpy()[::-1]"))
pair("score","сигнал 0 или 1",append("n['neg']=n.neg.astype(bool)"),append("n['neg']=n.neg+0.5"))
test("score","повторное обучение на инвертированной цели",false,prefix("sent.fit(_r.text,(_r.rating>3).astype(int))"))
pair("shops","повторные отзывы",shuffled,dedup)
pair("weekly","повторные отзывы",shuffled,dedup)
pair("why","все точки и оба периода",append("kzn=kzn.iloc[::-1]\nothers=others.iloc[::-1]"),swap("bad = n", "n=n[n.shop_id.isin([focus_shop,'TMN-1'])]\nbad = n"))
pair("llm-check","фильтр неизвестных ответов",append("recall_by_topic=recall_by_topic.iloc[::-1]"),prefix("m=pd.Series(llm_topic).isin(TOPICS)\ncheck=check[m].reset_index(drop=True)\nllm_topic=pd.Series(llm_topic)[m].tolist()"))
pair("keywords","выбор при ничьей и исходный корпус",swap('np.argsort(-row, kind="stable")','np.argsort(row, kind="stable")[::-1]'),prefix("r=r.iloc[:200]"))
pair("char-search","источник",swap('np.argsort(-sim, kind="stable")','np.argsort(-sim, kind="mergesort")'),prefix("r=r.drop_duplicates('text')"))

pair("bigrams","один голос от отзыва",swap("set(zip(tokens, tokens[1:]))","dict.fromkeys(zip(tokens,tokens[1:])).keys()"),swap("set(zip(tokens, tokens[1:]))","list(zip(tokens,tokens[1:]))"))
pair("bigrams","полный корпус",prefix("r=r.iloc[::-1]"),prefix("r=r.iloc[::2]"))
pair("lemma-fix","поправки и частота",swap(/c = Counter\(.+/, "c=lem.groupby(lem.lemma.replace(fixes))['count'].sum()"),swap("fixes.get(to_lemma[w], to_lemma[w])","fixes.get(w, to_lemma[w])"))
pair("lemma-fix","фильтр незнакомых слов",swap('lem["known"] == 0','~lem.known.astype(bool)'),swap('lem["known"] == 0','lem.score < 0.5'))
pair("keywords","нулевой вес",swap('if row[j] > 0','if row[j] != 0'),swap(" if row[j] > 0",""))
test("keywords","доля по исходным маркерам",false,prefix("MARKERS['кофе']=set()"))
pair("train-only","словарь train",swap("tf.fit_transform(text_train)","tf.fit(text_train).transform(text_train)"),swap("tf.fit_transform(text_train)","tf.fit(r.text).transform(text_train)"))
pair("truncate","сохранение SEP",swap("ids[:max_len - 1] + [SEP]","ids[:max_len - 1] + ids[-1:]"),swap("ids[:max_len - 1] + [SEP]","ids[:max_len]"))
pair("masked-pool","среднее по активным позициям",swap(/return \(H .+/, "return np.array([a[m.astype(bool)].mean(0) for a,m in zip(H,mask)])"),swap(/return \(H .+/, "return H.mean(1)"))
pair("recall95","очередь на тесте",swap("np.arange(0.05, 0.96, 0.01)","[i/100 for i in range(5,96)]"),append("test_flagged=n_flagged"))
pair("topics","пары тем",append("cm=cm.iloc[::-1,::-1]"),append("cm.columns=cm.columns[::-1]"))
pair("vote","индекс отзыва",append("vote=vote.iloc[::-1]"),append("vote.index=vote.index[::-1]"))
test("vote","потерянный ключ без большинства",false,append("vote=vote.rename(index={vote[vote.isna()].index[0]:'unknown'})"))
pair("nearest","сам запрос",swap("a @ b","np.dot(a,b)"),swap(' if w != "кофе"',''))
pair("char-search","выдача",swap("list(r[\"text\"].values[idx])","r.text.iloc[idx].tolist()"),append("top_words,top_chars=top_chars,top_words"))
pair("parse-llm","темы и индекс",append("parsed.index+=1"),swap("not in TOPICS","not in [t for t in TOPICS if t!='еда']"))
pair("llm-cost","повтор промпта",swap('sum((len(PROMPT) + len(t)) / 3 for t in new["text"])','(len(PROMPT)*len(new)+new.text.str.len().sum())/3'),swap('sum((len(PROMPT) + len(t)) / 3 for t in new["text"])','(len(PROMPT)+new.text.str.len().sum())/3'))
pair("llm-check","учёт неверной темы и невалидных ответов",swap("ok = valid & (ans == true)","ok = ans.eq(true)"),swap("ok = valid & (ans == true)","ok = valid"))
pair("llm-same","парная ошибка",swap("paired.sem()","paired.std()/len(paired)**.5"),swap("paired.sem()","((ok_llm.var()+ok_model.var())/len(paired))**.5"))
pair("models","повторы и уникальные тексты",append("text_quality=text_quality.iloc[::-1]\ngroup_test_ids=group_test_ids[::-1]"),append("text_quality.index=text_quality.index[::-1]"))
pair("rare","по всем темам",append("f1_by_topic=dict(reversed(f1_by_topic.items()))"),swap('average="macro"', 'average="weighted"'))
pair("weekly","метки недель",append("weekly=weekly.iloc[::-1,::-1]"),append("weekly.index=weekly.index[::-1]"))
const bars=(delta)=>swap(/ax = weekly.plot[\s\S]+/,'fig,ax=plt.subplots()\ny=weekly[focus_shop].to_numpy().copy()\ny[2]+='+delta+'\nax.bar(weekly.index.to_pydatetime(),y,width=4)\nax.set(ylabel="Доля сигналов",title=focus_shop)')
pair("weekly","столбцы и одна точка",bars(0),bars(.01))
pair("why","изменена точка и дата, сохранены связи",swap('change_date,focus_shop=_weeks.diff().stack().idxmax()', 'change_date,focus_shop=pd.Timestamp("2026-10-12"),"TMN-1"'),append("kzn.index=kzn.index[::-1]"))
pair("why","связь ID с цитатой",shuffled,append("quote_ids=quote_ids[::-1]"))
const byId=swap("n.merge(gold[['review_id','complaint']],on='review_id',validate='one_to_one')","n.join(gold.set_index('review_id')[['complaint']],on='review_id',how='inner',validate='one_to_one')")
pair("adjust","связь разметки с отзывом",byId,swap("n.merge(gold[['review_id','complaint']],on='review_id',validate='one_to_one')","n.assign(complaint=gold.complaint)"))
pair("adjust","доступная часть разметки",code=>byId(code)+"\nprint(audit)",append("audit['n']=n[n.shop_id=='KZN-2'].groupby('period').size()"),'partial')
pair("adjust","границы периодов",append("audit=audit.iloc[::-1]"),append("audit.index=audit.index[::-1]"))
pair("hapax","корпус",prefix("r=r.iloc[::-1]"),prefix("r=r.drop_duplicates('text')"))
for(const id of ['errors','unsure']) {
  pair(id,"все тестовые пары",prefix("X_test=X_test.copy()\ny_test=y_test.copy()"),prefix("X_test=X_test.drop_duplicates()\ny_test=y_test.loc[X_test.index]"))
}
test("adjust","индекс при чтении",true,code=>byId(code).replace("pd.read_csv('reviews_new_gold.csv')","pd.read_csv('reviews_new_gold.csv',index_col='review_id')").replace("gold.set_index('review_id')","gold"))
test("llm-same","обучение на части архива",false,prefix("r=r.drop_duplicates('text')"))
test("llm-same","подмена пропуска верной темой",false,prefix("llm_topic=pd.Series(llm_topic).fillna(check.topic).tolist()\nok_llm=pd.Series(llm_topic).eq(check.topic)"))
pair("nearest","полный словарь",prefix("vec={k:v/np.linalg.norm(v) for k,v in vec.items()}"),prefix("vec.pop('дорого')"))
pair("recall95","перестановка архива",append("print(n_flagged,test_flagged)"),append("print(n_flagged,test_flagged)\ntest_flagged=n_flagged"),'reverse')
test("recall95","вероятности валидации для теста",false,swap("p_test=model.predict_proba(X_test)[:,1]","p_test=p"))
test("llm-cost","удалён текст промпта",false,prefix("PROMPT=''"))
test("llm-check","ответ неизвестной темы как допустимый",false,prefix("TOPICS.append('сервис')"))
const dir=resolve('site/assets/vendor/pyodide')+'/'
const {loadPyodide}=await import(pathToFileURL(dir+'pyodide.mjs'))
const py=await loadPyodide({indexURL:dir})
py.FS.writeFile('_dsc_harness.py',read('site/assets/harness.py'))
const run=py.pyimport('_dsc_harness').run
const quiet={messageCallback(){},errorCallback(){}}
console.error("Node",process.version,"Pyodide",py.version)
for(const {id,label,expected,code,fixture} of cases) {
  const t=current.get(id)
  for(const f of t.files) {
    let source=read('site/data/'+f)
    if(f==='reviews_new_gold.csv'&&fixture==='partial') {
      const [header,...body]=String(source).trimEnd().split('\n')
      source=[header,...body.filter((_,i)=>i%3).reverse(),''].join('\n')
    }
    if(f==='reviews_text.csv'&&fixture==='reverse') {
      const [header,...body]=String(source).trimEnd().split('\n')
      source=[header,...body.reverse(),''].join('\n')
    }
    py.FS.writeFile(f,source)
  }
  await py.loadPackagesFromImports([code,t.setup||'',t.check].join('\n'),quiet)
  const x=run(code,t.check,t.setup||null,!!t.display)
  const r=x.toJs({dict_converter:Object.fromEntries}); x.destroy()
  const passed=r.check?.passed??null
  console.log(JSON.stringify({id:t.lesson+'/'+id,label,fixture,expected,passed,ok:r.ok,msg:r.error?.text||r.check?.msg,out:r.out,code}))
  if(!r.ok||passed!==expected) process.exitCode=1
}
