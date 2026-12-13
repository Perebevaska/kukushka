// Проверяем выдачу настоящего редактора и подписи интерактивного графика.
const assert = require('node:assert/strict');
const fs = require('node:fs');

module.exports = async function cards({page,go,profile}) {
  await go('ch06/02-split.html#widget-tree-depth');
  const chart = page.locator('#widget-tree-depth');
  const slider = chart.locator('input[type="range"]');
  await slider.waitFor({state:'attached'});
  const data = JSON.parse(await chart.locator('script.widget-data').textContent());
  assert.equal(data.rows.length,15);
  for (const row of data.rows) {
    await slider.evaluate((node,value)=>{
      node.value=value;
      node.dispatchEvent(new Event('input',{bubbles:true}));
    },row.depth);
    const label=await chart.locator('.w-info').textContent();
    assert(label.includes('Глубина '+row.depth+':'),label);
    assert(label.includes('при глубине 5 '),label);
    assert(label.includes('валидация '+(100*row.validation).toFixed(1).replace('.',',')),label);
    if(row.validation===data.base)assert(label.includes('одинаковую'),label);
    if(row.validation<data.base)assert(label.includes('хуже'),label);
  }
  console.log('График глубины, положений',data.rows.length);
  const read = f=>fs.readFileSync(__dirname+'/'+f,'utf8').trim().split('\n').map(JSON.parse);
  const programs = new Map(read('previous.jsonl').map(item=>[item.id,item.code]));
  const cases=[];
  for(const [id,error] of [
    ['02-split/depth-curve','best_depth = 10'],
    ['04-categorical/dummies','n_walk += 1'],
    ['05-forest/vote','tree_accs = [round(x,3) for x in tree_accs]'],
    ['05-forest/avg-proba','manual = forest.predict_proba(X_test)[:, 1]\nmax_diff = 0.0'],
    ['06b-probabilities/calib','cal["n"] = cal["n"] + 0.1'],
    ['07-regression/residuals','res["pred"] = res["pred"].iloc[::-1].to_numpy()'],
    ['08b-groups-speed/group-split','common = common_plain'],
    ['09-project/final','model.fit(X_train, y_train * 0)'],
    ['09-project/top','current_ids = current_ids[::-1]']
  ]) {
    const code=programs.get(id);
    assert(code);
    cases.push({id,code:code+'\n'+error,expected:false},{id,code,expected:true});
    if(id==='07-regression/residuals'){
      cases.push({id,code:code+'\nres.index = pd.read_csv("deliveries.csv").loc[res.index,"delivery_id"]',expected:true});
    }
  }
  if(process.env.STUDENT_CASES){
    const attempts=read('student/attempts.jsonl');
    for(const a of attempts.filter(a=>typeof a.answer==='string')){
      const id=a.name+'/'+a.id;
      if(['05-forest/avg-proba','09-project/top'].includes(id) ||
         attempts.some(x=>x.name===a.name&&x.id===a.id&&!x.passed)){
        cases.push({id,code:a.answer,expected:a.rechecked??a.passed});
      }
    }
  }
  let opened;
  for(const item of cases){
    const [lesson,id]=item.id.split('/');
    const key='ch06/'+item.id;
    if(opened!==key){
      await go('ch06/'+lesson+'.html#task-'+id);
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
    if(id==='top' && item.expected)
      assert.equal(await result.locator('a.btn.primary').getAttribute('href'),'#после-проекта');
  }
  console.log('Программ в редакторе',cases.length);
};
