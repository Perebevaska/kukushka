// Проверки редактора. Исходные работы, затем ошибки по тем же условиям.
const assert = require('node:assert/strict');
const fs = require('node:fs');
module.exports = async function cards({page,go,profile}) {
  const read = file=>fs.readFileSync(__dirname+'/'+file,'utf8').trim().split('\n').map(JSON.parse);
  const cases=[];
  const observed=read('review-before.jsonl');
  const diary = ['quality', 'features', 'folders', 'match', 'formats'];
  const keys = new Set([...diary, 'iou-hand','05-project/light','05-project/fix',
    ...observed.filter(t=>t.passed!==t.expected).map(t=>t.id)]);
  const attempts = process.env.STUDENT_CASES ? read('student/attempts.jsonl') : [];
  const programs = read('previous.jsonl');
  for(const entry of programs){
    const {id} = entry;
    const [lesson,name] = id.split('/');
    const answers=attempts.filter(a=>a.name===lesson&&a.id===name);
    if(keys.has(name)||keys.has(id)){
      const tests=observed.filter(t=>t.id===id);
      const old=tests.filter(x=>x.expected!==x.passed);
      for(const expected of [false,true]){
        if(!old.some(x=>x.expected===expected)) old.push(tests.find(x=>x.expected===expected));
      }
      for(const t of old)cases.push({id,code:t.code,expected:t.expected});
      cases.push({id,code:entry.code,expected:true});
    }
    if(keys.has(name)||keys.has(id)||answers.some(x=>!x.passed)) {
      for(const a of answers) cases.push({id,code:a.answer,expected:a.rechecked??a.passed});
    }
  }
  let opened;
  for(const item of cases){
    const [lesson,id]=item.id.split('/');
    const key='ch14/'+item.id;
    if(opened!==key){
      await go('ch14/'+lesson+'.html#task-'+id);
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
