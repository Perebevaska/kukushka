// Проверка двух режимов и результата этапа на изолированном учебном профиле.
const assert = require('node:assert/strict');

module.exports = async function routes({page, rows, open, go, profile, toggle, shot}) {
  const text = sel => page.locator(sel).innerText();
  const project = 'ch05/09-project';
  const delivery = 'ch04/09-project';
  const stage = '#stage-ii [data-stage-ii-status]';
  const check = id => page.locator('#project-review [data-project-check="'+id+'"]');
  const status = id => text('#project-review [data-project-status="'+id+'"]');
  await go('index.html');
  await page.locator('#resume-link').waitFor();
  await page.evaluate(({project,tasks})=>{
    const s = JSON.parse(localStorage.getItem('dsc.v2.state'));
    for (const id of tasks) s.tasks[project+'/'+id]={solved:s.t,t:s.t};
    s.quiz['ch05/test#c10-reviewed-v4']={ok:true,a:0,t:s.t};
    localStorage.setItem('dsc.v2.state',JSON.stringify(s));
  },{project,tasks:rows.at(-2).tasks.slice(0,7)});
  await go(project+'.html#project-review');
  await page.locator('#project-review').waitFor();
  assert.match(await status('practice'),/7 из 7/);
  assert.match(await status('selfcheck'),/0 из 2/);
  assert.match(await status('review'),/Нет данных/);
  assert(!(await check('prepared').isChecked()));
  await go('stats.html');
  await page.locator('#experiment-project-forecast').waitFor();
  await go('index.html#stage-ii');
  const start = await text(stage);
  assert.match(start,/в работе/);
  for (const id of [delivery,project])
    assert.equal(await page.locator('#stage-ii a[href="'+id+'.html#project-review"]').count(),1);
  await shot('stage-before');
  await go(project+'.html#project-review');
  await check('prepared').check();
  await check('run').check();
  assert.match(await status('selfcheck'),/1 из 2/);
  await check('conclusions').check();
  await page.reload();
  assert.match(await status('selfcheck'),/выполнена/);
  assert.match(await status('review'),/Нет данных/);
  assert(!(await profile()).tasks[project+'/decision']?.solved);
  await shot('project');
  await go('stats.html');
  await page.locator('#experiment-project-forecast').waitFor({state:'hidden'});
  await go('index.html#stage-ii');
  const partial = await text(stage);
  await go(delivery+'.html#project-review');
  for(const name of ['prepared','run','conclusions']) await check(name).check();
  await go('index.html#stage-ii');
  const final = await text(stage);
  assert.match(await text('#stage-ii'), /Отзыв коллеги можно получить по желанию/);
  console.log('Этап II',start,partial,final);
  assert.match(final,/Этап завершён/);
  assert.notEqual(start,final);
  assert.notEqual(partial,final);
  assert(!((await profile()).projects[project+'/review']?.checked));
  await page.locator('#stage-ii').evaluate(x=>x.scrollIntoView({block:'center',behavior:'instant'}));
  await shot('stage');
  await page.setViewportSize({width:390,height:844});
  await page.reload();
  assert.equal(await text(stage),final);
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await page.locator('#stage-ii').evaluate(x=>x.scrollIntoView({block:'center',behavior:'instant'}));
  await shot('stage-mobile');
  await page.setViewportSize({width:1200,height:840});
  await go(project+'.html#task-chart');
  assert.equal(await page.locator('.sec-pager a.next').getAttribute('href'),'#после-проекта');
  await page.locator('#task-chart a[href="#после-проекта"]').click();
  await page.locator('#после-проекта').waitFor();
  const details = page.locator('details').filter({has:page.getByText('Второй сценарий',{exact:true})});
  const solution = page.locator('details').filter({has:page.getByText('Сверить после обеих попыток',{exact:true})});
  for (const el of [details, solution]) assert.equal(await el.evaluate(x=>x.open),false);
  await details.locator('summary').click();
  assert.match(await details.innerText(),/15 ₽/);
  assert.equal(await solution.evaluate(x=>x.open),false);
  await solution.locator('summary').click();
  assert.match(await solution.innerText(),/−12/);
  await page.locator('.lnav-one').click();
  assert(await page.locator('#task-decision').isVisible());
  assert(await page.evaluate(()=>!!(document.querySelector('#task-decision')
    .compareDocumentPosition(document.querySelector('#после-проекта')) & Node.DOCUMENT_POSITION_FOLLOWING)));
  await page.locator('.lnav-one').click();
  await open('test');
  const detailsTest=page.locator('.test-questions');
  if(!await detailsTest.evaluate(x=>x.open)) await detailsTest.locator('summary').click();
  assert.equal(await page.locator('.quiz-c .picked').count(),1);
  const power = page.locator('.quiz-c[data-q="c10"]');
  assert.equal(await power.count(),1);
  assert.equal(await power.locator('.picked').count(),0);
  assert(!('ch05/test#c10-mde-power' in (await profile()).quiz));
  assert((await profile()).quiz['ch05/test#c10-reviewed-v4'].ok);
  for(const q of await page.locator('.quiz-c:not([data-answered])').all().then(nodes=>nodes.reverse()))
    await q.locator('.qopt').first().click();
  assert.equal(await page.locator('.quiz-c .picked').count(),13);
  assert.equal(await power.locator('.picked').count(),1);
  const saved = (await profile()).quiz;
  assert(saved['ch05/test#c10-reviewed-v4'].ok);
  assert('ch05/test#c10-mde-power' in saved);
  for(const main of [true,false]){
    await open('index');
    await toggle(main);
    assert.deepEqual(await page.locator('.ch-rows a:visible').evaluateAll(nodes=>nodes.map(a=>a.getAttribute('href'))),
      rows.map(row=>row.lesson+'.html'));
    for(const {lesson,pager} of rows){
      await open(lesson);
      const links=await page.locator('nav.pager a:visible').evaluateAll(nodes=>nodes.map(a=>a.getAttribute('href')));
      assert.deepEqual(links,pager,lesson);
    }
    assert.equal(await page.locator('.quiz-c .picked').count(),13);
    console.log(main?'Основной':'Полный','10 уроков, 13 ответов');
  }
  await require('./cards.cjs')({page,go,profile});
};
