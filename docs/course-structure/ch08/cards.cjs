// Ошибка и допустимая программа в обычном редакторе опубликованного урока.
const assert = require('node:assert/strict');
const fs = require('node:fs');
module.exports = async function cards({page,go,profile}) {
  const read = file=>fs.readFileSync(__dirname+'/'+file,'utf8').trim().split('\n').map(JSON.parse);
  const programs = new Map(read('previous.jsonl').map(item=>[item.id,item.code]));
  const cases=[];
  for(const [id,error] of [
    ['01-value/cost-matrix','profit -= 200*tp'],
    ['01a-pilot/pilot-delta','online = 128'],
    ['01b-metric-tree/order-swap','total += 1'],
    ['02-budget/budget-cap','saved = -saved'],
    ['04-monitoring/monthly-auc','quality["month"] = quality.month.to_numpy()[::-1]'],
    ['05-explain/what-if-app','drop_pp += 0.1'],
    ['06-project/boot','risk["mean"] += 500'],
    ['07-final-project/fp-honest','honest_profit = naive_profit']
  ]) {
    const code=programs.get(id);
    assert(code);
    const good = id.endsWith('monthly-auc') ? code+'\nquality = quality.iloc[::-1]' : code;
    cases.push({id,code:code+'\n'+error,expected:false},{id,code:good,expected:true});
  }
  if(process.env.STUDENT_CASES){
    const attempts=read('student/attempts.jsonl');
    for(const a of attempts.filter(a=>typeof a.answer==='string')){
      const id=a.name+'/'+a.id;
      if(['06-project/decision','07-final-project/fp-features','07-final-project/fp-money'].includes(id) ||
         attempts.some(x=>x.name===a.name&&x.id===a.id&&!x.passed)){
        cases.push({id,code:a.answer,expected:a.rechecked??a.passed});
      }
    }
  }
  let opened;
  for(const item of cases){
    const [lesson,id]=item.id.split('/');
    const key='ch08/'+item.id;
    if(opened!==key){
      await go('ch08/'+lesson+'.html#task-'+id);
      opened=key;
    }
    const card=page.locator('#task-'+id);
    await card.locator('.CodeMirror').evaluate((node,code)=>node.CodeMirror.setValue(code),item.code);
    const prev=(await profile()).tasks[key]?.att||0;
    await card.getByRole('button',{name:'Проверить',exact:true}).click();
    await page.waitForFunction(([key,prev])=>window.DSC.Progress.state.tasks[key]?.att>prev,[key,prev],{timeout:120000});
    const result=card.locator('.verdict');
    await result.waitFor();
    const text=await result.innerText();
    console.log(item.id,item.expected,text.slice(0,170));
    assert(await result.evaluate((node,cls)=>node.classList.contains(cls),item.expected?'ok':'fail'),item.id+' '+text);
  }
  console.log('Программ в редакторе', cases.length);
};
