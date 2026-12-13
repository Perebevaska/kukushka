// Проверки редактора. Исходные работы, затем ошибки по тем же условиям.
const assert = require('node:assert/strict');
const fs = require('node:fs');
module.exports = async function cards({page,go,profile}) {
  const read = file=>fs.readFileSync(__dirname+'/'+file,'utf8').trim().split('\n').map(JSON.parse);
  const cases=[];
  const observed=read('review-before.jsonl');
  const diary = ['keywords','adjust','bigrams','truncate','lemma-fix'];
  const keys = new Set([...diary, ...observed.filter(t=>t.passed!==t.expected).map(t=>t.id.split('/').at(-1))]);
  const lessonOrder = JSON.parse(fs.readFileSync(__dirname+'/before.json','utf8'));
  const programs = read('previous.jsonl');
  const old = programs.find(t=>t.id.endsWith('/char-search')).code;
  const adapted = old.replace("return r.text.iloc[np.argsort(-sim,kind='stable')[:k]].tolist()",
    "idx=np.argsort(-sim,kind='stable')\n    return r.text.iloc[idx[sim[idx]>0][:k]].tolist()");
  assert.notEqual(adapted,old);
  const attempts = process.env.STUDENT_CASES ? read('student/attempts.jsonl') : [];
  for(const row of lessonOrder){
    for(const name of row.tasks) {
      const id=row.lesson+'/'+name;
      const answers=attempts.filter(a=>a.name===row.lesson&&a.id===name);
      if(name==='lsa') {
        const code = programs.find(t=>t.id===id).code;
        cases.push({id,code:code+"\nneighbours=['R-40036','R-40184','R-41663']",expected:false});
        cases.push({id,code:code.replace('np.argsort(-sim)',"np.argsort(-sim, kind='stable')"),expected:true});
      }
      if(name==='cos') {
        const code = `import numpy as np
def cosine(a,b):
    return np.dot(a/np.linalg.norm(a), b/np.linalg.norm(b))
s_latte=cosine(vec['кофе'],vec['латте'])
s_late=cosine(vec['курьер'],vec['опоздал'])`;
        cases.push({id,code:"vec['латте']=vec['кофе']\n"+code,expected:false});
        cases.push({id,code,expected:true});
      }
      if(!keys.has(name)&&!answers.some(x=>!x.passed))continue;
      if(keys.has(name)){
        const tests=observed.filter(t=>t.id==='ch13/'+id&&!t.fixture);
        const misses=tests.filter(x=>x.expected!==x.passed);
        if(!misses.some(x=>!x.expected))misses.push(tests.find(x=>!x.expected));
        for(const t of misses)cases.push({id,code:t.code,expected:t.expected});
        if(name==='char-search')cases.push({id,code:old,expected:false});
        cases.push({id,code:name==='char-search'?adapted:programs.find(t=>t.id===id).code,expected:true});
      }
      for(const a of answers) cases.push({id,code:a.answer,expected:a.rechecked??a.passed});
    }
  }
  let opened;
  for(const item of cases){
    const [lesson,id]=item.id.split('/');
    const key='ch13/'+item.id;
    if(opened!==key){
      await go('ch13/'+lesson+'.html#task-'+id);
      opened=key;
    }
    const card=page.locator('#task-'+id);
    await card.locator('.CodeMirror').evaluate((node,code)=>node.CodeMirror.setValue(code),item.code);
    const prev=(await profile()).tasks[key]?.att||0;
    await card.getByRole('button',{name:'Проверить',exact:true}).click();
    await page.waitForFunction(([key,prev])=>window.DSC.Progress.state.tasks[key]?.att>prev,[key,prev],{timeout:240000});
    const result=card.locator('.verdict');
    await result.waitFor();
    const text=await result.innerText();
    console.log(item.id,item.expected,text.slice(0,170));
    assert(await result.evaluate((node,cls)=>node.classList.contains(cls),item.expected?'ok':'fail'),item.id+' '+text);
  }
  console.log('Программ в редакторе', cases.length);
};
