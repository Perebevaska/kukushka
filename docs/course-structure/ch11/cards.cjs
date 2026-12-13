// Проверки редактора. Исходные работы, затем ошибки по тем же условиям.
const assert = require('node:assert/strict');
const fs = require('node:fs');
module.exports = async function cards({page,go,profile}) {
  const read = file=>fs.readFileSync(__dirname+'/'+file,'utf8').trim().split('\n').map(JSON.parse);
  const programs=new Map(read('previous.jsonl').map(item=>[item.id,item.code]));
  const cases=[];
  const archivedLr=programs.get('02-backprop/lr');
  cases.push({id:'02-backprop/lr',code:archivedLr,expected:false});
  programs.set('02-backprop/lr',"metrics = {lr: train(lr, 2000) for lr in [0.05, 0.5, 5, 20]}\nbest_lr = min(metrics, key=lambda lr: metrics[lr][0])\nbroken = [lr for lr, (loss, acc) in metrics.items() if acc < 0.85]\nres = {lr: (round(loss, 3), round(acc, 3)) for lr, (loss, acc) in metrics.items()}\nprint(res, best_lr, broken)");
  const mistakes={
    '01-neuron/shapes':'real_forward = forward\ndef forward(X,Ws,bs): return real_forward(X.reshape(100,10),Ws,bs)',
    '02-backprop/backprop-check':'rel_err = -0.1',
    '02-backprop/lr':'best_lr = 0.05',
    '02-backprop/zero-init':'same_neurons = False',
    '02b-graph/he-layers':'shrink = 1',
    '03-mlp/first-mlp':'n_weights = 16',
    '04b-softmax/softmax-net':'W2 = W2 * 0',
    '04c-debug/smoke-test':"res['b'] = (1,)",
    '05-project/own-net':'W1 = W1.copy(); W1[0,0] += 0.01',
    '05-project/errors':"def operator_queue(phone_ids,digit_review):\n    return list(dict.fromkeys(str(int(i)) if str(i).isdigit() else i for i,v in zip(phone_ids,digit_review) if v))"
  };
  for(const [id,error] of Object.entries(mistakes)) {
    const code=programs.get(id);
    assert(code);
    cases.push({id,code:code+'\n'+error,expected:false},{id,code,expected:true});
  }
  if(process.env.STUDENT_CASES){
    const attempts=read('student/attempts.jsonl');
    for(const a of attempts.filter(a=>typeof a.answer==='string')){
      const id=a.name+'/'+a.id;
      if(id === '02-backprop/hidden-size' || id in mistakes ||
         attempts.some(x=>x.name===a.name&&x.id===a.id&&!x.passed)){
        cases.push({id,code:a.answer,expected:a.rechecked??a.passed});
      }
    }
  }
  let opened;
  for(const item of cases){
    const [lesson,id]=item.id.split('/');
    const key='ch11/'+item.id;
    if(opened!==key){
      await go('ch11/'+lesson+'.html#task-'+id);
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
