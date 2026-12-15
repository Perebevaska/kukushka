// Контрольные примеры в интерфейсе. Подменяем только учебный CSV в изолированном контексте.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
module.exports=async(browser,origin)=>{
  const tasks=JSON.parse(fs.readFileSync('build/tasks.json','utf8'));
  const base=fs.readFileSync(path.join(__dirname,'expert/transfer.csv'),'utf8');
  const short=base.replace('Какао,—','Какао');
  const valid=base.replace('Какао,—','Какао,');
  for(const [label,id,data,change,expected] of [
    ['Пустое последнее поле','file',valid,s=>s.replace('except ValueError:', 'except (ValueError, TypeError):'),true],
    ['Строка без последнего поля','file',short,s=>s.replace('except ValueError:', 'except (ValueError, TypeError):'),false],
    ['Одна запись для двух конфликтов','file',base,s=>s.replace('journal.extend(conflict_notes)','journal.extend(dict.fromkeys(conflict_notes))'),true],
    ['Чашки вместо заказов','report',null,s=>s.replace('по числу принятых заказов: {drink_line}', 'по числу чашек: {drink_line}'),true],
    ['Числа в комментарии','median',null,s=>s+'\n# Проверяю пару 45100 и 47600',false],
    ['Деление нацело','median',null,s=>s.replace(' + s[mid]) / 2',' + s[mid]) // 2'),true],
    ['Перенос деления','tidy',null,s=>s.replace('round(revenue / orders, ndigits=2)','round(\n        revenue\n        / orders,\n        ndigits=2,\n    )'),false],
    ['Без вызова count_by','count-by',null,s=>s.replace('count_by(orders)','{x: orders.count(x) for x in orders}').replace('count_by(order_cities)','{x: order_cities.count(x) for x in order_cities}'),true],
    ['Подсказка себе в комментарии','markup',null,s=>s+'\n# append здесь не используется',false],
    ['Отбрасывание копеек','markup',null,s=>s.replace('round(p * 1.1)','p * 110 // 100'),true],
  ]){
    const lesson=({markup:'11-comprehensions',median:'04-lists',tidy:'09b-style','count-by':'09-functions'})[id]||'14-project';
    const c=await browser.newContext({serviceWorkers:'block'});
    const p=await c.newPage();
    let used=0;
    await c.route('**/*',r=>{
      const url=new URL(r.request().url());
      if(url.origin!==origin)return r.abort();
      if(data&&url.pathname.endsWith('/orders.csv')){
        used++;
        return r.fulfill({contentType:'text/csv',body:data});
      }
      return r.continue();
    });
    const answer=tasks.find(t=>t.lesson==='ch01/'+lesson&&t.id===id).solution;
    assert.notEqual(change(answer),answer);
    await p.goto(origin+'/ch01/'+lesson+'.html#task-'+id);
    const card=p.locator('#task-'+id);
    await card.locator('.CodeMirror').first().evaluate((node,code)=>node.CodeMirror.setValue(code),change(answer));
    await card.getByRole('button',{name:'Проверить',exact:true}).click();
    const verdict=card.locator('.verdict.ok,.verdict.fail');
    await verdict.waitFor({timeout:60000});
    const ok=(await verdict.getAttribute('class')).includes('ok');
    console.log(label,used,ok,await verdict.innerText());
    if(data)assert(used>0);
    assert.equal(ok,expected,label);
    await c.close();
  }
};
