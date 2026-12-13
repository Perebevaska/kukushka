// Проверки редактора. Исходные работы, затем ошибки по тем же условиям.
const assert = require('node:assert/strict');
const fs = require('node:fs');
module.exports = async function cards({page,go,profile}) {
  const read = file=>fs.readFileSync(__dirname+'/'+file,'utf8').trim().split('\n').map(JSON.parse);
  const programs = new Map(read('previous.jsonl').map(item=>[item.id,item.code]));
  const cases=[];
  for(const [id,error] of [
    ['01-vectors/neighbors-scale','near_raw[0] = 0'],
    ['02-matrices/gram','cov = np.cov(X, rowvar=False, ddof=0)'],
    ['02b-vectorize/nearest-shop','def nearest_vec(orders, shops):\n    D = np.abs(orders[:,None,:] - shops[None,:,:]).sum(axis=2)\n    return len(shops) - 1 - D[:, ::-1].argmin(axis=1)'],
    ['03-normal-equation/gd-preview','km_total = round(w_noisy[1]+w_noisy[-1], 2)'],
    ['03b-own-model/group-mean','walk_mean += 1'],
    ['03b-own-model/class-cv','pipe = make_pipeline(MyLinearRegression()).fit(X,y)'],
    ['04-transform/same-quality','model_p = LinearRegression().fit(X,y)'],
    ['05-project/hidden-quality','def quality_equal(base, hidden, tol=1e-9): return round(base,4)==round(hidden,4)'],
    ['05-project/hidden-quality','same = quality_equal(round(r2_base,4), round(r2_full,4))'],
    ['05-project/bad-key','loss = round(round(r2_base,4) - raw,4)'],
    ['05-project/bad-key','loss = round(r2_base - r2_bad,4)'],
    ['05-project/bad-key','bad_rank = 4'],
    ['05-project/attack','def check_package(actual, allowed): return [], []']
  ]) {
    const code=programs.get(id);
    assert(code);
    cases.push({id,code:code+'\n'+error,expected:false},{id,code,expected:true});
  }
  if(process.env.STUDENT_CASES){
    const attempts=read('student/attempts.jsonl');
    for(const a of attempts.filter(a=>typeof a.answer==='string')){
      const id=a.name+'/'+a.id;
      if(['03b-own-model/group-mean','04-transform/weights','05-project/weights','05-project/new-member'].includes(id) ||
         attempts.some(x=>x.name===a.name&&x.id===a.id&&!x.passed)){
        cases.push({id,code:a.answer,expected:a.rechecked??a.passed});
      }
    }
  }
  let opened;
  for(const item of cases){
    const [lesson,id]=item.id.split('/');
    const key='ch09/'+item.id;
    if(opened!==key){
      await go('ch09/'+lesson+'.html#task-'+id);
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
    if(!item.expected && id==='nearest-shop') assert.match(text,/выберите меньший номер/);
    if(!item.expected && id==='gd-preview') assert.match(text,/затем округлите сумму/);
  }
  console.log('Программ в редакторе', cases.length);
};
