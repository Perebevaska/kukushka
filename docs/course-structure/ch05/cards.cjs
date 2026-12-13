// Проверяем пользовательский редактор на сохранённых и изменённых решениях.
const assert = require('node:assert/strict');
const fs = require('node:fs');
module.exports = async function cards({page,go,profile}) {
  const cases=fs.readFileSync(__dirname+'/previous.jsonl','utf8').trim().split('\n').map(JSON.parse);
  const old = id=>cases.find(r=>r.id===id&&r.name==='november');
  const probes=cases.filter(r=>r.name!=='november');
  for(const [id,error] of [
    ['01-probability/at-least','p_sim = 0.25'],
    ['05-hypotheses/many','p_any = p_formula'],
    ['08-pitfalls/holm-rescue','p_any_holm = .05'],
    ['09-project/money','rev_lo, rev_hi = round(rev_lo,1), round(rev_hi,1)']
  ]){
    const sample=old(id);
    probes.push({...sample,name:'wrong',expected:false,code:sample.code+'\n'+error},sample);
  }
  probes.push(old('09-project/chart'));
  const paired=fs.readFileSync(__dirname+'/review-pyodide.jsonl','utf8').trim().split('\n').map(JSON.parse);
  for (const r of paired.filter(r=>['design','decision'].includes(r.id) &&
    ['index retained','index only','far A only','far 2 to 5 only','far orders only','late defined on orders'].includes(r.label))){
    probes.push({id:'09-project/'+r.id,name:r.label,code:r.code,expected:r.expect});
  }
  if(process.env.STUDENT_CASES){
    const attempts=fs.readFileSync(__dirname+'/student/attempts.jsonl','utf8').trim().split('\n').map(JSON.parse);
    for(const a of attempts.filter(a=>typeof a.answer==='string')){
      const id=a.name+'/'+a.id;
      if(['09-project/design','09-project/money','09-project/decision'].includes(id) ||
         attempts.some(x=>x.name===a.name&&x.id===a.id&&!x.passed)){
        probes.push({id,name:'student',code:a.answer,expected:a.rechecked??a.passed});
      }
    }
  }
  let opened;
  for(const probe of probes){
    const [lesson,id]=probe.id.split('/');
    const key='ch05/'+probe.id;
    if(opened!==key){
      await go('ch05/'+lesson+'.html#task-'+id);
      opened=key;
    }
    const card=page.locator('#task-'+id);
    await card.locator('.CodeMirror').evaluate((node,code)=>node.CodeMirror.setValue(code),probe.code);
    const prev=(await profile()).tasks[key]?.att||0;
    await card.getByRole('button',{name:'Проверить',exact:true}).click();
    await page.waitForFunction(([key,prev])=>window.DSC.Progress.state.tasks[key]?.att>prev,[key,prev],{timeout:90000});
    const result=card.locator('.verdict');
    await result.waitFor();
    console.log(probe.id,probe.name,(await result.innerText()).slice(0,125));
    if(id==='chart' && probe.expected)
      assert.equal(await result.locator('a.btn.primary').getAttribute('href'),'#после-проекта');
    assert(await result.evaluate((node,cls)=>node.classList.contains(cls),probe.expected?'ok':'fail'),probe.id);
  }
  console.log('Программ в редакторе',probes.length);
};
