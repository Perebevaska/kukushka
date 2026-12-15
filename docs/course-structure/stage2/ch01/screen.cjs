// Фиксируем ответы собранных карточек для текущей сборки. Запуск из корня через browser.cjs.
const fs=require('node:fs'),assert=require('node:assert/strict');
const cards=JSON.parse(fs.readFileSync('build/tasks.json','utf8'));
const cases=[
  ['exam-1','shift','денежный формат',s=>s.replace('print(revenue)', 'print(f"{revenue:,} ₽".replace(",", " "))'),false],
  ['exam-1','shift','целое',s=>s.replace('print(revenue)', 'print( revenue )'),true],
  ['exam-1','shift','валюта',s=>s.replace('print(revenue)', 'print(revenue, "₽")'),false],
  ['exam-1','shift','десятикратная сумма',s=>s.replace('print(revenue)', 'print(revenue * 10)'),false],
  ['14-project','file','разные ключи',s=>s+'\n# Два разных заказа',true,
    'order_id,date,city,drink,amount\nID-X,2027-06-02,Омск,Чай,90\nid-x,2027-06-02,Пермь,Кофе,90\nID-X,2027-06-02,Омск,Чай,105\nid-x,2027-06-02,Пермь,Кофе,105\n'],
  ['14-project','file','посторонний конфликт',s=>s.replace('journal.extend(conflict_notes)', 'journal.extend(conflict_notes)\njournal.append("- Конфликт ZZ-77: учтена первая сумма 500 ₽. Другая сумма 590 ₽. Запросить чек.")'),false],
  ['09-functions','clean-city','get',s=>s.split('    if key')[0]+'    return ALIASES.get(key, key.title())',true],
  ['09-functions','clean-city','пропущен мск',s=>s.replace('if key in ALIASES:', 'if key in ("екб", "спб"):'),false],
  ['09b-style','spaces','перенос',s=>s.replace(' * 100,','\n              * 100,'),true],
  ['09b-style','spaces','нет пробела',s=>s.replace('cups * price','cups*price'),false],
  ['09b-style','spaces','пробел перед запятой',s=>s.replace('revenue, share','revenue , share'),false],
  ['11-comprehensions','moving','комментарий',s=>s+'\n# Включение вместо цикла с append',true],
  ['11-comprehensions','moving','записаны ответы',s=>s.split('ma3 =')[0]+'ma3 = [41733, 41267, 45733, 51267, 57467]',false],
  ['11-comprehensions','moving','вместо генератора обычный цикл',s=>s.split('ma3 =')[0]+'ma3 = []\nfor i in range(2, len(revenue)):\n    ma3 += [round(sum(revenue[i-2:i+1])/3)]',false],
];
module.exports=async(browser,origin)=>{
  for (const [lesson,id,label,change,expected,data] of cases){
    const t=cards.find(t=>t.lesson==='ch01/'+lesson && t.id===id);
    const code=change(t.solution);
    assert.notEqual(code,t.solution);
    const context=await browser.newContext({serviceWorkers:'block'});
    try{
      const p=await context.newPage();
      let used=0;
      await context.route('**/*',r=>{
        const url=new URL(r.request().url());
        if(url.origin!==origin)return r.abort();
        if(data && url.pathname.endsWith('/orders.csv')){
          used++;
          return r.fulfill({contentType:'text/csv',body:data});
        }
        return r.continue();
      });
      await p.goto(origin+'/ch01/'+lesson+'.html#task-'+id);
      const box=p.locator('#task-'+id);
      await box.locator('.CodeMirror').first().evaluate((el,s)=>el.CodeMirror.setValue(s),code);
      await box.getByRole('button',{name:'Проверить',exact:true}).click();
      const v=box.locator('.verdict.ok,.verdict.fail');
      await v.waitFor({timeout:60000});
      const actual=(await v.getAttribute('class')).includes('ok');
      if(data)assert(used>0);
      console.log(lesson+'/'+id,label,'ожидание',expected,'факт',actual,(await v.innerText()).replaceAll('\n',' '));
    }finally{await context.close();}
  }
};
