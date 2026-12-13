// Проверки редактора. Исходные работы, затем ошибки по тем же условиям.
const assert = require('node:assert/strict');
const fs = require('node:fs');
module.exports = async function cards({page,go,profile}) {
  const read = file=>fs.readFileSync(__dirname+'/'+file,'utf8').trim().split('\n').map(JSON.parse);
  const programs=new Map(read('previous.jsonl').map(item=>[item.id,item.code]));
  const cases=[];
  const mistakes={
    "01-resample/daily": "best_week = daily.index[0]",
    "02-decompose/toy-trend": "seasonal_week.index = seasonal_week.index[::-1]",
    "03-features/calendar": "df['y'] = df.y.astype('Int64')\ndf.iloc[0, df.columns.get_loc('y')] = pd.NA",
    "03-features/leak-test": "leaking = []",
    "03b-time-split/noshuffle": "gap = round(rmse_shuffled - rmse_time,3)",
    "03b-time-split/check-order": "n_later = int((random[0].index > random[1].index[0]).sum())",
    "03b-time-split/same-period": "n_tail += 0.5",
    "05-project/baseline": "rmse_base = round(((y[valid]-X.loc[valid,\"mean4w\"])**2).mean()**0.5,3)",
    "05-project/select": "valid_score = pd.Series(valid_score,index=y.index)\nvalid_score.index = valid_score.index[::-1]",
    "05-project/staffing": "needed = np.zeros_like(needed)"
};
  for(const [id,error] of Object.entries(mistakes)) {
    const code=programs.get(id);
    assert(code);
    cases.push({id,code:code+'\n'+error,expected:false},{id,code,expected:true});
  }
  const id='05-project/select';
  cases.push({id,code:programs.get(id)+'\nvalid_score = pd.Series(valid_score,index=y.index).iloc[::-1]',expected:true});
  if(process.env.STUDENT_CASES){
    const attempts=read('student/attempts.jsonl');
    for(const a of attempts.filter(a=>typeof a.answer==='string')){
      const id=a.name+'/'+a.id;
      if(id === '04-forecast/horizon-gap' || id in mistakes ||
         attempts.some(x=>x.name===a.name&&x.id===a.id&&!x.passed)){
        cases.push({id,code:a.answer,expected:a.rechecked??a.passed});
      }
    }
  }
  let opened;
  for(const item of cases){
    const [lesson,id]=item.id.split('/');
    const key='ch12/'+item.id;
    if(opened!==key){
      await go('ch12/'+lesson+'.html#task-'+id);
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
