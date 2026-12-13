// Проверка маршрутов и сдачи проекта в учебном профиле.
const assert = require('node:assert/strict');

module.exports = async function routes({page, rows, open, go, profile, toggle, shot}) {
  const project = 'ch06/09-project';
  const test = 'ch06/test';
  const transferId = 'после-проекта';
  const review = page.locator('#project-review');
  const check = id => review.locator('[data-project-check="'+id+'"]');
  const status = id => review.locator('[data-project-status="'+id+'"]').innerText();
  const forecast = page.locator('#churn-project-forecast');
  const notebook = 'a[href="../notebooks/ch06-project-template.ipynb"][download]';
  const tasks = rows.at(-2).tasks;
  assert.equal(tasks.length,10);
  assert.equal(tasks.at(-1),'quiet');
  await go('index.html');
  assert.equal(await page.locator('a[href="'+project+'.html#project-review"]').count(),0);
  await page.evaluate(({project,tasks})=>{
    const state = JSON.parse(localStorage.getItem('dsc.v2.state'));
    for (const id of tasks) {
      const key = project+'/'+id;
      state.tasks[key] = {...state.tasks[key],solved:state.t,t:state.t};
    }
    localStorage.setItem('dsc.v2.state',JSON.stringify(state));
  },{project,tasks:tasks.slice(0,-1)});
  await go(project+'.html#project-review');
  await review.waitFor();
  assert.match(await status('practice'),/9 из 9 обязательных/);
  assert.match(await status('preparedText'),/ещё не отмечена/);
  assert.match(await status('selfcheck'),/0 из 2/);
  assert.match(await status('review'),/Нет данных/);
  assert.equal(await check('prepared').isChecked(),false);
  assert.equal(await check('review').isVisible(),false);
  assert.equal(await review.locator(notebook).count(),1);
  const template = await page.request.get(await review.locator(notebook).evaluate(a=>a.href));
  assert.equal(template.status(),200);
  assert.equal((await template.json()).nbformat,4);
  await shot('project-before');

  await go('stats.html');
  await forecast.waitFor();
  assert.equal(await forecast.locator('a').getAttribute('href'),project+'.html#project-review');
  assert.match(await forecast.innerText(),/подготовка блокнота.*самопроверка \(2 из 2/);
  await forecast.locator('a').click();
  await check('prepared').check();
  await check('run').check();
  assert.match(await status('practice'),/9 из 9 обязательных/);
  assert.match(await status('preparedText'),/Отчёт подготовлен/);
  assert.match(await status('selfcheck'),/1 из 2/);
  assert.match(await status('review'),/Нет данных/);
  await go('stats.html');
  await forecast.waitFor();
  assert.match(await forecast.innerText(),/самопроверка \(1 из 2/);
  assert.doesNotMatch(await forecast.innerText(),/подготовка блокнота/);
  await forecast.locator('a').click();
  await check('conclusions').check();
  await page.reload();
  assert.match(await status('selfcheck'),/выполнена/);
  assert.match(await status('review'),/Нет данных/);
  const beforeReview = await profile();
  assert.equal(beforeReview.tasks[project+'/look'].code,'# вернуться к сверке');
  assert(!beforeReview.tasks[project+'/quiet']?.solved);
  assert(!beforeReview.projects[project+'/review']?.checked);
  await shot('project');
  await go('stats.html');
  await page.locator('#forecast[data-remaining]').waitFor();
  assert.equal(await forecast.isVisible(),false);
  await go(project+'.html#project-review');
  await review.getByText('Отзыв коллеги по желанию',{exact:true}).click();
  await check('review').check();
  await page.reload();
  assert.match(await status('review'),/Отмечено подтверждение коллеги/);
  assert.match(await status('selfcheck'),/выполнена/);
  assert.deepEqual((await profile()).tasks,beforeReview.tasks);

  await go(project+'.html#task-top');
  const top = page.locator('#task-top');
  const quiet = page.locator('#task-quiet');
  const transfer = page.locator('#'+transferId);
  const transferLink = top.locator('a[href="#'+transferId+'"]');
  const article = page.locator('article.theory').filter({has:transfer});
  const detail = title => article.locator('details').filter({has:page.getByText(title,{exact:true})});
  const scenario = detail('Новый срез');
  const answer = detail('Сверить после обеих попыток');
  const nav = id => page.locator('.lnav a[href="#'+id+'"]');
  assert.equal(await top.getAttribute('data-next-section'),transferId);
  assert.equal(await page.locator('.sec-pager a.next').getAttribute('href'),'#'+transferId);
  assert.equal(await top.isVisible(),true);
  assert.equal(await quiet.isVisible(),false);
  assert.equal(await nav('task-top').getAttribute('aria-current'),'step');
  await transferLink.click();
  await transfer.waitFor();
  assert.equal(await nav(transferId).getAttribute('aria-current'),'step');
  assert.equal(await top.isVisible(),false);
  for (const box of [scenario,answer]) assert.equal(await box.evaluate(el=>el.open),false);
  for (const file of ['churn_queue_history.csv','churn_queue_current.csv']) {
    const link = article.locator('a[href="../data/'+file+'"]').first();
    assert.equal(await link.count(),1);
    const data = await page.request.get(await link.evaluate(a=>a.href));
    assert.equal(data.status(),200);
    assert((await data.text()).trim().split('\n')[0].trim().split(',').includes('guest_id'));
  }
  await scenario.locator('summary').click();
  assert.equal(await scenario.evaluate(el=>el.open),true);
  assert.equal(await answer.evaluate(el=>el.open),false);
  await answer.locator('summary').click();
  assert.equal(await answer.evaluate(el=>el.open),true);
  await shot('transfer');
  await page.goBack();
  await top.waitFor();
  assert.equal(await nav('task-top').getAttribute('aria-current'),'step');
  await page.locator('.sec-pager a.next').click();
  await transfer.waitFor();
  await page.locator('.lnav-one').click();
  assert.equal(await top.isVisible(),true);
  assert.equal(await quiet.isVisible(),true);
  assert(await quiet.evaluate((el,id)=>!!(el.compareDocumentPosition(document.getElementById(id)) &
    Node.DOCUMENT_POSITION_FOLLOWING),transferId));
  await nav('task-quiet').click();
  assert.equal(await nav('task-quiet').getAttribute('aria-current'),'step');
  assert.equal(await nav('task-quiet').locator('.lnav-star').count(),1);
  await page.locator('.lnav-one').click();
  assert.equal(await quiet.isVisible(),true);
  assert.equal(await top.isVisible(),false);
  await nav(transferId).click();
  await go('index.html');
  const resume = page.locator('#resume-link');
  assert.equal(await resume.getAttribute('href'),project+'.html#'+transferId);
  await resume.click();
  await transfer.waitFor();
  assert.equal(await nav(transferId).getAttribute('aria-current'),'step');

  await open('test');
  const options = page.locator('.test-questions');
  const questions = options.locator('.quiz-c');
  const picked = () => questions.locator('.picked');
  assert.equal(await questions.count(),15);
  assert.equal(await options.evaluate(el=>el.open),true);
  await options.locator('[data-q="c1"] .picked').waitFor();
  assert.equal(await picked().count(),1);
  const quizKey = await page.evaluate(name=>window.DSC.testQuestionKey(name,'c1',1),test);
  const oldAnswer = (await profile()).quiz[quizKey];
  assert.equal(oldAnswer.a,0);
  const unanswered = await options.locator('.quiz-c:not([data-answered])').all();
  for (const q of unanswered.reverse()) await q.locator('.qopt').first().click();
  assert.equal(await picked().count(),15);
  assert.deepEqual((await profile()).quiz[quizKey],oldAnswer);
  for (const main of [true,false]) {
    await open('index');
    await toggle(main);
    assert.deepEqual(await page.locator('.ch-rows a:visible').evaluateAll(nodes=>nodes.map(a=>a.getAttribute('href'))),
      rows.map(row=>row.lesson+'.html'));
    for (const {lesson,pager} of rows) {
      await open(lesson);
      const links = await page.locator('nav.pager a:visible').evaluateAll(nodes=>nodes.map(a=>a.getAttribute('href')));
      assert.deepEqual(links,pager,lesson);
    }
    assert.equal(await picked().count(),15);
    await page.locator('nav.pager .prev').click();
    assert.equal(new URL(page.url()).pathname,'/'+project+'.html');
    console.log(main?'Основной':'Полный','11 уроков, 15 ответов, возврат к проекту');
  }

  await page.setViewportSize({width:390,height:844});
  for (const view of [project+'.html#project-review',project+'.html#'+transferId,'ch06/test.html','stats.html']) {
    await go(view);
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),view);
  }
  await go(project+'.html#'+transferId);
  await scenario.locator('summary').click();
  await answer.locator('summary').click();
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await shot('transfer-mobile');
  await page.setViewportSize({width:1200,height:840});
  console.log('Прежний зачёт 9 карточек, отчёт, самопроверка, отзыв, прогноз, файлы и проба на 390 px');
  await require('./cards.cjs')({page,go,profile});
};
