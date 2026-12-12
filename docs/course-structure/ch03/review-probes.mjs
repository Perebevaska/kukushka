// node docs/course-structure/ch03/review-probes.mjs /tmp/ds03/active.json
import { readFileSync } from 'node:fs';
import { loadPyodide } from '../../../site/assets/vendor/pyodide/pyodide.mjs';
import { resolve } from 'node:path';
const read = f => readFileSync(f, 'utf8');
let failures = 0;
const tasks = JSON.parse(read(process.argv[2])).filter(x => x.lesson.startsWith('ch03/') && x.solution);
const attempts = read(new URL('./preliminary/attempts.jsonl',import.meta.url)).trim().split('\n').map(JSON.parse);
const py = await loadPyodide({ indexURL: resolve('site/assets/vendor/pyodide')+'/' });
await py.loadPackage(['pandas', 'openpyxl'], {messageCallback(){}});
py.FS.writeFile('_dsc_harness.py',read('site/assets/harness.py'));
const run = py.runPython('from _dsc_harness import run\nrun');
console.error('Pyodide',py.version,'pandas',py.runPython('import pandas as pd\npd.__version__'));
function probe(id, label, expected, extra='', fixture='', variant='author') {
  const x = tasks.find(t => t.id===id && (id!=='age' || t.lesson==='ch03/09-project'));
  const a = attempts.findLast(t => t.name===x.lesson.slice(5) && t.id===id && t.passed);
  const src = variant==='author' ? x.solution : variant==='student' ? a?.answer : variant;
  if (!src) throw new Error('Нет программы '+id+' / '+variant);
  for (const f of x.files) py.FS.writeFile(f,readFileSync('site/data/'+f));
  if (fixture) py.runPython(fixture);
  const r = run(src+'\n'+extra,x.check,x.setup,false);
  const result = r.toJs({dict_converter:Object.fromEntries}); r.destroy();
  if (expected !== (result.check?.passed??false) || !result.ok) failures++;
  console.log(JSON.stringify({id,label,expected,passed:result.check?.passed??false,msg:result.error?.text??result.check?.msg,out:result.out.trim()}));
}
for (const id of ['spaces','mechanism','born','auto-header','keep-last','shared-phone','drinks','quartiles','flag-qty','full','january','clean','age','guests','home','report']) {
  probe(id,'автор',true);
  probe(id,'ученик',true,'','','student');
}
probe('spaces','коды и пустой столбец',true,'print(with_spaces)',"open('clients_raw.csv','w').write('name,code,empty,text\\n  ,123 ,,A B\\nA,456,,OK\\n')");
probe('mechanism','перестановка строк',true,'miss_by_app = miss_by_app.iloc[::-1]\nprint(miss_by_app)');
probe('mechanism','перестановка ключей',false,'miss_by_app.index = [1, 0]');
probe('mechanism','пропущен шаг с визитами, оба требуемых ответа верны',true,'','','import pandas as pd\nd = pd.read_csv("guests_churn.csv")\nmiss_by_app = d.avg_check.isna().groupby(d.app).mean()\nmechanism = "not_applicable"');
probe('mechanism','пропуск принят за MAR',false,'mechanism="MAR"');
probe('born','перестановка строк',true,'born = born.iloc[::-1]');
probe('born','перестановка ключей',false,'born.index = born.index[::-1]');
probe('born','эпоха вместо NaT',false,'born=born.fillna(pd.Timestamp(0))');
probe('auto-header','константы',false,'heads={"План":3,"Факт":4}');
for (const id of ['drinks','flag-qty']) {
  const col = id==='drinks'?'drink':'suspicious';
  probe(id,'перестановка целых строк',true,'pos=pos.iloc[::-1].reset_index(drop=True)');
  probe(id,'перестановка только ключей',false,'pos["id"]=pos.id.iloc[::-1].to_numpy()');
  probe(id,'потеря повтора',false,'pos=pos.drop_duplicates()');
  probe(id,'только часть полей',false,id==='drinks'?'pos=pos[["id","drink"]]':'pos=pos[["suspicious"]]');
  probe(id,'категории при тех же значениях',true,`pos["${col}"]=pos["${col}"].astype("category")`);
  probe(id,'сдвиг значений',false,`pos["${col}"]=pos["${col}"].shift(1,fill_value=pos["${col}"].iloc[-1])`);
  probe(id,'другой dtype при тех же значениях',true,`pos["${col}"]=pos["${col}"].astype("${id==='drinks'?'string':'boolean'}")`);
}
probe('drinks','удалён чай из меню',true,'print(unknown)',"m=pd.read_csv('menu.csv')\nm[m.drink!='Чай'].to_csv('menu.csv',index=False)");
probe('quartiles','до разделения покупки',true,'print(top_share)',"open('orders_3m.csv','w').write('client_id,amount\\nA,120\\nB,90\\nC,60\\nD,30\\n,200\\n')");
probe('quartiles','после разделения покупки',true,'print(top_share)',"open('orders_3m.csv','w').write('client_id,amount\\nA,60\\nB,90\\nC,60\\nD,30\\n,200\\nA,60\\n')");
for(const [id,table] of [['keep-last','clients'],['full','clients'],['clean','clients'],['age','clients'],['guests','guests']]) {
  probe(id,'перестановка целых строк',true,`${table}=${table}.iloc[::-1].reset_index(drop=True)`);
  probe(id,'перестановка только ключей',false,`${table}["client_id"]=${table}.client_id.iloc[::-1].to_numpy()`);
}
probe('home','исключены только анонимные',false,'home_excluded=orders.client_id.isna().sum()','','student');
probe('home','вместо знаменателя все заказы с картой',false,'home_comparable=orders.client_id.count()','','student');
probe('home','доля среди всех',false,'home_pct=round(100*home_matches/len(orders),1)','','student');
probe('home','путешествия только при известном городе анкеты',false,'travelers=(known.groupby("client_id").shop_city.nunique()>=2).sum()\nprint(travelers)');
probe('home','сопоставление через map',true,'','',`import pandas as pd
a = orders.shop_id.map(pd.read_csv("shops.csv").set_index("shop_id").city)
b = orders.client_id.map(clients.set_index("client_id").city)
known = a.notna() & b.notna()
home_comparable = known.sum()
home_matches = (a[known]==b[known]).sum()
home_excluded = (~known).sum()
home_pct = round(100*home_matches/home_comparable,1)
travelers=a.groupby(orders.client_id).nunique().ge(2).sum()
print(home_matches, home_comparable, home_excluded, home_pct, travelers)`);
probe('full','второй вход из CSV',true,`clients.to_csv("review.csv", index=False)
twice=clean_clients(pd.read_csv("review.csv",dtype={"phone":str,"client_id":str}))
pd.testing.assert_frame_equal(clients.sort_values("client_id").reset_index(drop=True),twice.sort_values("client_id").reset_index(drop=True),check_dtype=False)
print(len(twice),twice.bonus.sum())`);
probe('home','подмена совпадений при том же проценте',false,'home_matches+=1','','student');
for (const city of ['None','"Уфа"']) {
  const crm = `c = pd.read_csv("clients_raw.csv").iloc[:2].copy()
c["client_id"]=["A","B"]
c["city"]=["Пермь",${city}]
c["bonus"]=["10","—"]
c.to_csv("clients_raw.csv",index=False)
o = pd.read_csv("orders_3m.csv").iloc[:4].copy()
o["shop_id"]=["PRM-1","PRM-1","UFA-1","UFA-1"]
o["client_id"]=["A","B","B",None]
o.to_csv("orders_3m.csv",index=False)`;
  probe('home','город карты B = '+city,true,`print(home_matches,home_comparable,home_excluded,travelers)
assert (home_matches,home_comparable,home_excluded,travelers)==${city==='None'?'(1,1,3,1)':'(2,3,1,1)'}`,crm,'student');
}
console.error('Неожиданные результаты',failures);
process.exitCode=failures ? 1 : 0;
