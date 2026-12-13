// Проверяем выдачу настоящего редактора и подписи интерактивного графика.
const assert = require('node:assert/strict');
const fs = require('node:fs');

module.exports = async function cards({page,go,profile}) {
  await go('ch07/03-threshold.html#widget-threshold');
  const chart = page.locator('#widget-threshold');
  const slider = chart.locator('input[type="range"]');
  await slider.waitFor({state:'attached'});
  const {p,y} = JSON.parse(await chart.locator('script.widget-data').textContent());
  assert.equal(p.length,y.length);
  for (let i=5;i<=95;i+=5) {
    await slider.evaluate((node,value)=>{
      node.value=value;
      node.dispatchEvent(new Event('input',{bubbles:true}));
    },i/100);
    const cells = [0,0,0,0];
    y.forEach((v,j)=>cells[(v?0:2)+(p[j]>=i/100?0:1)]++);
    assert.deepEqual((await chart.locator('.w-cell b').allTextContents()).map(Number),cells);
    const [tp,fn,fp] = cells;
    const label=await chart.locator('.w-info').textContent();
    assert(label.includes('Размер списка: '+(tp+fp)+' из '+p.length),label);
    assert(label.includes(tp+' из '+(tp+fn)),label);
    if(tp+fp) assert(label.includes(tp+' из '+(tp+fp)),label);
    else assert(label.includes('список пуст'),label);
  }
  console.log('Ползунок порога, 19 положений');
  const read = f=>fs.readFileSync(__dirname+'/'+f,'utf8').trim().split('\n').map(JSON.parse);
  const programs = new Map(read('previous.jsonl').map(item=>[item.id,item.code]));
  const cases=[];
  for(const [id,error] of [
    ['02-precision-recall/report','support1 += 0.5'],
    ['03-threshold/recall80','best_prec += 0.2'],
    ['03b-money-threshold/budget','n_bonus += 0.5'],
    ['06b-feature-check/rf-gain','rf_gain += 0.1'],
    ['07-pipeline/prep-shape','test_mean += 1'],
    ['08-tuning/cv-table','n_close += 1'],
    ['09-project/grid','grid.fit(X_test, y_test)'],
    ['09-project/final','model_ids = model_ids[::-1]']
  ]) {
    const code=programs.get(id);
    assert(code);
    cases.push({id,code:code+'\n'+error,expected:false},{id,code,expected:true});
  }
  if(process.env.STUDENT_CASES){
    const probes = JSON.parse(fs.readFileSync(__dirname+'/guest-before.json','utf8'));
    for (const {code,expected} of probes)
      cases.push({id:'07-pipeline/new-guests',code,expected});
    const attempts=read('student/attempts.jsonl');
    for(const a of attempts.filter(a=>typeof a.answer==='string')){
      const id=a.name+'/'+a.id;
      if(['07-pipeline/cv-models','09-project/pipe','09-project/final'].includes(id) ||
         attempts.some(x=>x.name===a.name&&x.id===a.id&&!x.passed)){
        cases.push({id,code:a.answer,expected:a.rechecked??a.passed});
      }
    }
  }
  let opened;
  for(const item of cases){
    const [lesson,id]=item.id.split('/');
    const key='ch07/'+item.id;
    if(opened!==key){
      await go('ch07/'+lesson+'.html#task-'+id);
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
    if (id==='new-guests' && item.code.includes('riskiest = int('))
      assert.match(await card.innerText(),/В идентификаторе буквы, дефисы/);
    if(id==='final' && item.expected)
      assert.equal(await result.locator('a.btn.primary').getAttribute('href'),'#после-проекта');
  }
  console.log('Программ в редакторе',cases.length);
};
