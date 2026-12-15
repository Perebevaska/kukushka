import {loadPyodide} from '../../../../../site/assets/vendor/pyodide/pyodide.mjs';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {strict as assert} from 'node:assert';
const root = new URL('.',import.meta.url);
const read = file => readFileSync(new URL(file,root),'utf8');
const data = file => read('../../../../../site/data/'+file);
const py = await loadPyodide({indexURL:resolve('site/assets/vendor/pyodide')+'/'});
console.log('Pyodide',py.version,'Python',py.runPython('import sys; sys.version.split()[0]'));
py.FS.writeFile('harness.py',read('../../../../../site/assets/harness.py'));
py.runPython('import harness');
const run = py.pyimport('harness').run;
const tasks=JSON.parse(read('../../../../../build/tasks.json')).filter(t=>t.lesson.startsWith('ch01/')&&t.solution);
const task=(lesson,id)=>tasks.find(t=>t.lesson.startsWith('ch01/'+lesson)&&t.id===id);
const header=data('orders.csv').split('\n')[0]+'\n';
const trial=data('orders_conflicts.csv').trim().split('\n');
for(const profile of ['core','full']){
  const rows=read(profile+'/attempts.jsonl').trim().split('\n').map(JSON.parse);
  const code=(lesson,id)=>rows.find(r=>r.name===lesson&&r.id===id).answer;
  assert.equal(new Set(rows.map(r=>r.name+'/'+r.id)).size,219);
  assert(rows.every(r=>r.passed && !r.help));
  console.log(profile,rows.length,'все зачтены, без помощи');
  for(const t of tasks){
    for(const f of t.files??[]) py.FS.writeFile(f,data(f));
    const r=run(code(t.lesson.slice(5),t.id),t.check,t.setup??null,!!t.display);
    assert(r.toJs({dict_converter:Object.fromEntries}).check.passed,t.id);
    r.destroy();
  }
  console.log('Повторено программ:',tasks.length);
  for(const [fixture,input,expected] of [
    ['сентябрь',data('orders.csv'),['16 370 ₽','Казань (5 770 ₽)','среда (5 070 ₽)']],
    ['май',trial.join('\n')+'\n',['300 ₽','Пермь','Уфа','Омск (180 ₽)']],
    ['май A',[0,2,1,3,4].map(i=>trial[i]).join('\n')+'\n',['300 ₽','Уфа','Омск (180 ₽)']],
    ['май B',[0,1,2,4,3].map(i=>trial[i]).join('\n')+'\n',['380 ₽','Омск (260 ₽)']],
    ['март',read('expert/transfer.csv'),['2029-03','302 ₽','101 ₽','суббота (191 ₽)','Точных повторов: 1','Конфликтующих строк: 2','M-20']],
    ['пустой',header,['# Отчёт\nНет принятых заказов']],
    ['без принятых',header+'Q,2028-07-07,Томск,Раф,—\n',['# Отчёт за 2028-07\nНет принятых заказов','Нечитаемые суммы: Q']],
  ]){
    py.FS.writeFile('orders.csv',input);
    py.FS.writeFile('report.md','СТАРЫЙ');
    py.runPython('exec('+JSON.stringify(code('14-project','file'))+', {})');
    const file=py.FS.readFile('report.md',{encoding:'utf8'});
    assert(!file.includes('СТАРЫЙ'));
    assert.equal(py.FS.readFile('orders.csv',{encoding:'utf8'}),input);
    for(const s of expected) assert(file.includes(s),s);
    if(fixture==='сентябрь'||fixture==='май')assert.equal(file.trim(), read(profile+(fixture==='май'?'/trial.md':'/report.md')).trim());
    console.log(fixture,fixture==='март'?file:expected.join(' / '));
  }
  console.log('Пожертвования');
  py.runPython('exec('+JSON.stringify(read(profile+'/transfer.md').split('```python')[1].split('```')[0])+', {})');
}

let probes=0, mismatches=0;
function submit(t,caseName,code,wanted,csv=data('orders.csv')){
  py.FS.writeFile('orders.csv',csv);
  py.FS.writeFile('report.md','СТАРЫЙ');
  const raw=run(code,t.check,t.setup??null,!!t.display);
  const r=raw.toJs({dict_converter:Object.fromEntries});raw.destroy();
  const ok=r.check?.passed??false;
  probes++;
  if(wanted!==ok) mismatches++;
  console.log(t.id,caseName,'ожидание',wanted,'получено',ok,r.check?.msg??'',r.error?.text??'');
  return py.FS.readFile('report.md',{encoding:'utf8'});
}
function change(s,from,to){
  assert(s.includes(from),from);
  return s.replace(from,to);
}
const file=task('14','file');
const full=read('full/attempts.jsonl').trim().split('\n').map(JSON.parse).find(r=>r.name==='14-project'&&r.id==='file').answer;
const april=header+'X,2027-04-04,Омск,Чай,90\nY,2027-04-04,Омск,Чай,110\nP,2027-04-04,Омск,Раф,\nQ,2027-04-05,Омск,Раф';
const robust=change(full,'csv.DictReader(csv_file)','csv.DictReader(csv_file, restval="")');
const wide=submit(file,'Э01 пустая сумма',robust,true,april+',\n');
const narrow=submit(file,'Э01 нет поля',robust,true,april+'\n');
assert.equal(wide,narrow);
console.log(narrow);
submit(file,'Э01 автор, нет поля',file.solution,true,april+'\n');
const agree=header+['—',90,110,110].map(a=>'Z,2029-01-02,Омск,Чай,'+a+'\n').join('');
const dedup=change(full,'journal.extend(conflicts)','journal.extend(dict.fromkeys(conflicts))');
submit(file,'Э06 два конфликта',full,true,agree);
const omitted=submit(file,'Э06 скрыт один конфликт',dedup,false,agree);
console.log(omitted);
for(const t of [task('14','report'),file]){
 submit(t,'Э05 заказы',change(t.solution,'по числу принятых заказов','по количеству заказов'),true);
 submit(t,'Э05 чашки',change(t.solution,'по числу принятых заказов','по числу чашек'),false);
}
const median=task('04','median'), markup=task('11','markup'), tidy=task('09b','tidy'), count=task('09-','count-by');
for(const [t,label,c,from,to] of [
 [median,'Э02/Э07','# Для сверки 45100 и 47600',' / 2',' // 2'],
 [markup,'А01/А02','# Без append','round(p * 1.1)','p * 110 // 100']
]){
 submit(t,label+' чистый',t.solution,true);
 submit(t,label+' комментарий',t.solution+'\n'+c,true);
 submit(t,label+' деление нацело',change(t.solution,from,to),false);
}
console.log('Э08 длина',Math.max(...task('09b','long-line').starter.split('\n').map(x=>x.length)));
for(const [divider,ok] of [[' / ',true],['\n        / ',true],['/',false]])
 submit(tidy,'Э03 '+JSON.stringify(divider),change(tidy.solution,'round(revenue / orders, ndigits=2)','round(\n        revenue'+divider+'orders,\n        ndigits=2,\n    )'),ok);
for(const [variant,ok] of [['by = count_by\ndrinks, cities = map(by, [orders, order_cities])',true],['from collections import Counter\ndrinks, cities = map(Counter, [orders, order_cities])',false]])
 submit(count,'Э04 '+variant.split('\n')[0],change(count.solution,'drinks = count_by(orders)\ncities = count_by(order_cities)',variant),ok);
for(const id of ['parse','revenue-by']){
 const t=task('exam',id);
 const code=id==='parse'?
  'def parse_line(line):\n    c, n, p = line.split(";")\n    return [c, int(n), int(p)]\n'+t.starter.split('\n').find(x=>x.startsWith('text ='))+'\ntotal = sum(n*p for c,n,p in map(parse_line,filter(bool,text.splitlines())))':
  'def revenue_by(orders, field):\n    return {k:sum(r["amount"] for r in orders if r[field]==k) for k in {row[field] for row in orders}}';
 submit(t,'иной способ',code,true);
 submit(t,'ошибка',id==='parse'?change(code,'n*p','n+p'):code.replaceAll('[field]','["city"]'),false);
}
console.log('Диагностические сдачи',probes,'расхождения с ожиданиями',mismatches);
py.runPython(`
print('Медиана', (45100+47601)/2, (45100+47601)//2)
print('Наценка',round(199*1.1),199*110//100)
print('М01',sum(300 <= s < 600 for s in [299,300,599.5,600]))
print('c8',end=' ')
counts={'чай':2}
for d in ['чай','кофе']:
    counts[d]=counts.get(d,0)+1
print(counts)
def rub(amount,decimals=0):
    return amount,decimals
print('c9',rub(1500))
print('c12',[round(p*1.1) for p in [190,200,201] if p>200])
from pathlib import Path
p=Path("test-review.txt")
for mode in ('a','w'):
    p.write_text("старый текст")
    with p.open(mode):
        print('c14',mode,repr(p.read_text()))
`);
