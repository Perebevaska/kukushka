// node docs/course-structure/ch03/review-boundaries.mjs /tmp/tasks.json
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import assert from 'node:assert/strict';
import {loadPyodide} from '../../../site/assets/vendor/pyodide/pyodide.mjs';
const read = f => readFileSync(f, 'utf8');
const load = file => JSON.parse(read(file)).filter(x=>x.kind==='task' && x.lesson.startsWith('ch03/'));
const versions = {
  base: load(new URL('./before-export.json',import.meta.url)),
  intermediate: load(new URL('./review-intermediate.json',import.meta.url)),
  final: load(process.argv[2]),
};
const py = await loadPyodide({indexURL:resolve('site/assets/vendor/pyodide')+'/'});
await py.loadPackage('pandas',{messageCallback(){}});
py.FS.writeFile('_dsc_harness.py',read('site/assets/harness.py'));
const run = py.runPython('import pandas as pd\nfrom _dsc_harness import run\nrun');
const attempts = read(new URL('./student/attempts.jsonl',import.meta.url)).trim().split('\n').map(JSON.parse);
function check(id,label,code,verdict,fixture='') {
  for (const [version,expected] of Object.entries(verdict)) {
    const task = versions[version].find(x=>x.id===id);
    for(const f of task.files) py.FS.writeFile(f,readFileSync('site/data/'+f));
    if (fixture) py.runPython(fixture);
    const proxy=run(code,task.check,task.setup,false);
    const result=proxy.toJs({dict_converter:Object.fromEntries}); proxy.destroy();
    const row={version,id,label,expected,passed:result.check?.passed,
      msg:result.error?.text??result.check?.msg,out:result.out.trim()};
    console.log(JSON.stringify(row));
    assert(result.ok && row.passed===expected,JSON.stringify(row));
  }
}
const pos = 'import pandas as pd\npos=pd.read_csv("pos_december.csv",sep=";",decimal=",")\n';
const drink = pos+`
fix={"Каппучино":"Капучино","Флет уайт":"Флэт уайт","Амерекано":"Американо"}
items=pos.drink.map(lambda v: v.strip().capitalize())
pos["drink"]=items.map(lambda v:fix.get(v,v)).astype("category")
unknown=set(pos.drink).difference(pd.read_csv("menu.csv").drink)
print(len(pos), len(unknown))`;
check('drinks','category',drink,{base:false,intermediate:false,final:true});
for (const dtype of ['category','boolean']) {
  const flag=pos+`bad=pos.qty.map(lambda x:x==0 or x>10)
cost=pos.qty.mul(pos.price)
avg_with=round(cost.mean(),2)
avg_without=round(cost[~bad].mean(),2)
pos["suspicious"]=bad.astype("${dtype}")
print(len(pos),bad.sum(),avg_with,avg_without)`;
  check('flag-qty',dtype,flag,{base:true,intermediate:false,final:true});
  check('flag-qty',dtype+' неверная цена',flag+'\npos.loc[0,"price"]+=1',{base:true,intermediate:false,final:false});
}
const mechanism = `import pandas as pd
d=pd.read_csv("guests_churn.csv")
miss_by_app=1-d.groupby("app").avg_check.count()/d.groupby("app").size()
mechanism="not_applicable"`;
const pair = lost => `pd.DataFrame({"app":[1,1,1,0,0,0],"avg_check":[None,4,8,7,None,9],"visits_90d":[${lost},1,2,2,0,1]}).to_csv("guests_churn.csv",index=False)`;
const proof=mechanism+`
n=d.loc[d.avg_check.isna(),"visits_90d"].gt(0).sum()
print(n)
if n: mechanism="check_required"`;
const both={base:true,final:true}, neither={base:false,final:false};
check('mechanism','пропущен анализ визитов',mechanism,both,pair(0));
check('mechanism','визиты проверены',proof,both,pair(0));
check('mechanism','потерянный чек, верная диагностика вне условия',proof,neither,pair(1));
check('mechanism','потерянный чек, без анализа визитов',mechanism,neither,pair(1));
const student=attempts.find(a=>a.name==='02-missing' && a.id==='mechanism').answer;
check('mechanism','собственный assert',student,{final:true});
check('mechanism','собственный assert на другой таблице',student,{final:true},pair(0));
const home = `import pandas as pd
shop=orders.shop_id.map(pd.read_csv("shops.csv").set_index("shop_id").city)
city=orders.client_id.map(clients.set_index("client_id").city)
ok=shop.notna() & city.notna()
home_comparable=int(ok.sum())
home_matches=int(shop[ok].eq(city[ok]).sum())
home_excluded=len(orders)-home_comparable
home_pct=round(100*home_matches/home_comparable,1) if home_comparable else float("nan")
travelers=int(shop.groupby(orders.client_id).nunique().gt(1).sum())
print(home_matches,home_comparable,home_excluded,home_pct,travelers)`;
const orders=`o=pd.read_csv("orders_3m.csv").head(4).copy()
o["client_id"]=["A","A","B",None]
o["shop_id"]=["PRM-1","KZN-1","PRM-1","KZN-1"]
o.to_csv("orders_3m.csv",index=False)
c=pd.read_csv("clients_raw.csv").head(2).copy()
c["client_id"]=["A","B"]
c["city"]=["Пермь",None]
c["bonus"]=["12","—"]
c.to_csv("clients_raw.csv",index=False)`;
check('home','расчёт по кассе',home,both);
check('home','1 из 2, за пределами 2',home,both,orders);
const invalid=home+`
home_matches=int(shop.eq("Пермь").sum())
home_comparable=len(orders)
home_excluded=0
home_pct=round(100*home_matches/home_comparable,1)
print(home_matches,home_comparable,home_excluded,home_pct,travelers)`;
check('home','2 из 4, тот же процент',invalid,{base:true,final:false},orders);
check('home','неверный знаменатель с тем же результатом после округления',
      home+'\nhome_comparable+=1\nhome_pct=round(100*home_matches/home_comparable,1)\nprint(home_pct)',
      {base:true,final:false},
      'o=pd.read_csv("orders_3m.csv")\npd.concat([o]*5,ignore_index=True).assign(order_id=lambda x:x.index).to_csv("orders_3m.csv",index=False)');
const empty=orders+'\no["client_id"]=["B","B","B",None]\no.to_csv("orders_3m.csv",index=False)';
check('home','знаменатель 0, пропуск',home,{final:true},empty);
check('home','знаменатель 0, подстановка 0%',home+'\nhome_pct=0',{final:false},empty);
