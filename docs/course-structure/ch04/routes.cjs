// Проверки в изолированном контексте Playwright, вызываются из ../browser.cjs.
const assert = require('node:assert/strict');

module.exports = async function routes({page, rows, open, go, profile, toggle, shot}) {
  const ref = async (selector, href) =>
    assert.equal(await page.locator(selector).getAttribute('href'), href, page.url()+' '+selector);
  const text = sel => page.locator(sel).innerText();
  const project = 'ch04/09-project';
  const self = '[data-project-status="selfcheck"]';
  const review = '[data-project-status="review"]';
  await go('index.html');
  await page.locator('#resume-link').waitFor();
  await page.evaluate(({project,tasks})=>{
    const s = JSON.parse(localStorage.getItem('dsc.v2.state'));
    for (const id of tasks) s.tasks[project+'/'+id]={solved:s.t,t:s.t};
    s.quiz['ch04/test#c15-balanced-v3']={ok:true,a:0,t:s.t};
    localStorage.setItem('dsc.v2.state',JSON.stringify(s));
  },{project,tasks:rows.at(-2).tasks.slice(0,8)});
  await go(project+'.html#project-review');
  await page.locator('#project-review').waitFor();
  assert.match(await text('#project-review'),/8 из 8/);
  assert.match(await text(self),/0 из 2/);
  assert.match(await text(review),/Нет данных/);
  const fields = page.locator('#project-review [data-project-check]:visible');
  assert.equal(await fields.count(),3);
  for(const field of await fields.all()) await field.check();
  await page.reload();
  assert.match(await text(self),/выполнена/);
  assert.match(await text(review),/Нет данных/);
  assert(!(await profile()).tasks[project+'/report']?.solved);
  await shot('project');
  await go('stats.html');
  assert(await page.locator('#delivery-project-forecast').count());
  await open('index');
  for(const main of [true,false]){
    await open('index');
    await toggle(main);
    const ids=['index', ...rows.filter(r=>!main||r.core).map(r=>r.lesson)];
    assert.equal(await page.locator('.ch-rows a:visible').count(),ids.length-1);
    assert.match(await text('.ch-facts:visible'),main?/12\s*уроков[\s\S]*99\s*задач[\s\S]*90/:/14\s*уроков[\s\S]*112\s*задач[\s\S]*101/);
    assert.match(await text('.lesson-head .eyebrow'), main ? /11 ч 30 мин/ : /13 ч 25 мин/);
    for(const [i,id] of ids.entries()){
      if(i) await open(id);
      if(i>0) await ref('nav.pager a.prev:visible',ids[i-1]+'.html');
      if(i<ids.length-1) await ref('nav.pager a.next:visible',ids[i+1]+'.html');
    }
    console.log('Переходы в обе стороны',ids.length-2);
  }
  await go('ch04/05c-dau-mau.html#task-sticky');
  await toggle(true);
  await ref('#ch04-leave-deep','06-correlation.html');
  await go('index.html');
  await ref('#resume-link','ch04/06-correlation.html');
  await page.locator('#resume-link').click();
  await toggle(false);
  await page.locator('#ch04-return-deep').click();
  assert.match(page.url(),/05c-dau-mau\.html#task-sticky$/);
  for(const saved of [true,false]){
    if(!saved){
      await go('index.html');
      await page.evaluate(()=>localStorage.clear());
      await page.reload();
    }
    await open('test');
    await toggle(true);
    const details=page.locator('.test-questions');
    if(!await details.evaluate(x=>x.open)) await details.locator('summary').click();
    const ids=()=>page.locator('.quiz-c:visible').evaluateAll(nodes=>nodes.map(q=>q.dataset.q));
    const core=rows.at(-1).questions.filter((_,i)=>rows.some(x=>x.lesson===rows.at(-1).sources[i]&&x.core));
    assert.deepEqual(await ids(),core);
    const answer=async()=>{
      const todo = page.locator('.quiz-c:visible:not([data-answered])');
      for(let n=await todo.count(); n>0; n--){
        await todo.first().locator('.qopt').first().click();
        assert.equal(await todo.count(),n-1);
      }
    };
    assert.equal(await page.locator('.quiz-c:visible .picked').count(),Number(saved));
    if(saved){
      assert.equal(await page.locator('#c15 .picked').count(),0);
      assert((await profile()).quiz['ch04/test#c15-balanced-v3'].ok);
    }
    await answer();
    const score=await text('[data-route-score="core"]');
    assert.match(score,/верно \d+ из 13/);
    if(!saved){
      await page.locator('#test-result').scrollIntoViewIfNeeded();
      await shot('test-core');
    }
    const earlier=(await profile()).quiz;
    await toggle(false);
    assert.equal((await ids()).length,15);
    assert.match(await text('[data-route-score="full"]'),/13 из 15/);
    await answer();
    assert.match(await text('[data-route-score="full"]'),/верно \d+ из 15/);
    await toggle(true);
    assert.equal(await text('[data-route-score="core"]'),score);
    await toggle(false);
    await page.reload();
    assert.equal(await page.locator('.quiz-c:visible .picked').count(),15);
    const later=(await profile()).quiz;
    assert(later['ch04/test#c15-conclusion-v4']);
    for(const [k,v] of Object.entries(earlier))assert.deepEqual(later[k],v);
    console.log(saved?'Старый профиль':'Новый профиль','13 + 2, попытки сохранены');
  }
  if(process.env.CH04_CASES){
    const read = require('node:fs').readFileSync;
    const probes = JSON.parse(read(process.env.CH04_CASES,'utf8'));
    const attempts = read(__dirname+'/student/main/attempts.jsonl','utf8').trim().split('\n').map(JSON.parse);
    for (const task of ['07-readable/percent-axis', '09-project/factors']) {
      const tries = attempts.filter(a=>a.name+'/'+a.id===task);
      assert.deepEqual(tries.map(a=>a.passed),[false,true]);
      tries.forEach((a,i)=>probes.push({task,name:'attempt-'+(i+1),expected:true,fixture:{},code:a.answer}));
    }
    for (const [task, ...names] of [
      ['01-plots/cities','swap-legend','reverse-cities-with-labels'],
      ['05b-cohorts/retention','swap-cohort-labels','cohorts-reordered-with-keys'],
      ['05c-dau-mau/sticky','reverse-only-month-labels','reverse-months-preserve-keys'],
      ['07-readable/no-pie','largest-below','november-attempt-1','november-attempt-2'],
      ['07-readable/percent-axis','attempt-1','attempt-2'],
      ['09-project/factors','attempt-1','attempt-2'],
      ['09-project/weekly','shift-graph-dates','reordered-legend-with-lines']
    ]){
      const [lesson,id]=task.split('/');
      await go('ch04/'+lesson+'.html#task-'+id);
      const card=page.locator('#task-'+id);
      for (const name of names){
        const probe=probes.find(p=>p.task===task && p.name===name);
        assert.deepEqual(probe.fixture,{});
        await card.locator('.CodeMirror').evaluate((node,code)=>node.CodeMirror.setValue(code),probe.code);
        const button=card.getByRole('button',{name:'Проверить',exact:true});
        const key='ch04/'+task;
        const previous=(await profile()).tasks[key]?.att||0;
        await button.click();
        await page.waitForFunction(([key,prev])=>window.DSC.Progress.state.tasks[key]?.att>prev,
          [key,previous],{timeout:60000});
        await card.locator('.verdict.'+(probe.expected?'ok':'fail')).waitFor({timeout:60000});
        console.log(task, name, (await card.locator('.verdict').innerText()).slice(0,120));
      }
    }
  }
  // Сначала дать редактору сохранить последнюю попытку при выходе из урока.
  await go('index.html');
  await page.locator('#resume-link').waitFor();
};
