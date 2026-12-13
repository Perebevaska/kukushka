// Проверки редактора. Исходные работы, затем ошибки по тем же условиям.
const assert = require('node:assert/strict');
const fs = require('node:fs');
module.exports = async function cards({page,go,profile}) {
  const read = file=>fs.readFileSync(__dirname+'/'+file,'utf8').trim().split('\n').map(JSON.parse);
  await go('ch10/01-gradient.html#widget-gd-lr');
  const widget=page.locator('#widget-gd-lr');
  const slider=widget.locator('input[type=range]');
  for(const [i,mode] of [[0,'ползёт'],[3,'приблизился'],[9,'качается'],[12,'расходится']]){
    await slider.evaluate((node,i)=>{
      node.value=String(i);
      node.dispatchEvent(new Event('input',{bubbles:true}));
    },i);
    const label=await widget.locator('.w-info').innerText();
    console.log(label);
    assert(label.includes(mode),label);
  }
  if(process.env.SHOTS)await widget.screenshot({path:process.env.SHOTS+'/gradient.png'});
  const programs=new Map(read('previous.jsonl').map(item=>[item.id,item.code]));
  const cases=[];
  for(const [id,error] of [
    ['01-gradient/stop-rule','descend = lambda lr, tol=1e-6, max_steps=10000: (0, 0)'],
    ['01b-numeric/promise-time','promise = {k:v+1 for k,v in promise.items()}'],
    ['02-gd-many/grad-vec','g = -g'],
    ['02-gd-many/decay','jitter["decay"] += 1'],
    ['02b-optimizers/adam-step','first_step = 0.1'],
    ['03-boosting/toy-boost','gap_left += 1'],
    ['04-tuning/early-stop','best_n = 193'],
    ['05-project/release-row','def baseline_at(sales,as_of,target,shop_id):\n    stamp=pd.Timestamp(target)-pd.Timedelta(days=14)\n    return stamp,float(sales.loc[(sales.date==stamp)&(sales.shop_id==shop_id),"revenue_k"].iloc[0])'],
    ['05-project/compare','table["fit_s"] = 0.0'],
    ['06-libraries/speed-table','table["predict_ms"] = 0.0']
  ]) {
    const code=programs.get(id);
    assert(code);
    cases.push({id,code:code+'\n'+error,expected:false},{id,code,expected:true});
  }
  if(process.env.STUDENT_CASES){
    const attempts=read('student/attempts.jsonl');
    for(const a of attempts.filter(a=>typeof a.answer==='string')){
      const id=a.name+'/'+a.id;
      if(['01-gradient/stop-rule','02-gd-many/decay','02b-optimizers/adam-step','03-boosting/toy-boost','04-tuning/early-stop','05-project/release-row','05-project/compare','06-libraries/speed-table'].includes(id) ||
         attempts.some(x=>x.name===a.name&&x.id===a.id&&!x.passed)){
        cases.push({id,code:a.answer,expected:a.rechecked??a.passed});
      }
    }
  }
  let opened;
  for(const item of cases){
    const [lesson,id]=item.id.split('/');
    const key='ch10/'+item.id;
    if(opened!==key){
      await go('ch10/'+lesson+'.html#task-'+id);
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
