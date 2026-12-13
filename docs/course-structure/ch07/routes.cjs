// Проверка маршрутов и сдачи проекта в учебном профиле.
const assert = require('node:assert/strict');

module.exports = async function routes({page, rows, open, go, profile, toggle, shot}) {
  const project = 'ch07/09-project';
  const test = 'ch07/test';
  const transferId = 'после-проекта';
  const review = page.locator('#project-review');
  const check = id => review.locator('[data-project-check="'+id+'"]');
  const status = id => review.locator('[data-project-status="'+id+'"]').innerText();
  const forecast = page.locator('#catering-project-forecast');
  const notebook = 'a[href="../notebooks/ch07-project-template.ipynb"][download]';
  const tasks = rows.at(-2).tasks;
  assert.equal(tasks.length,10);
  assert.equal(tasks.at(-1),'speed');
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
  assert(!beforeReview.tasks[project+'/speed']?.solved);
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

  await go(project+'.html#task-final');
  const top = page.locator('#task-final');
  const speed = page.locator('#task-speed');
  const transfer = page.locator('#'+transferId);
  const transferLink = top.locator('a[href="#'+transferId+'"]');
  const article = page.locator('article.theory').filter({has:transfer});
  const detail = title => article.locator('details').filter({has:page.getByText(title,{exact:true})});
  const scenario = detail('Теперь доступно 20 %');
  const answer = detail('Сверить после обеих попыток');
  const nav = id => page.locator('.lnav a[href="#'+id+'"]');
  assert.equal(await top.getAttribute('data-next-section'),transferId);
  assert.equal(await page.locator('.sec-pager a.next').getAttribute('href'),'#'+transferId);
  assert.equal(await top.isVisible(),true);
  assert.equal(await speed.isVisible(),false);
  assert.equal(await nav('task-final').getAttribute('aria-current'),'step');
  await transferLink.click();
  await transfer.waitFor();
  assert.equal(await nav(transferId).getAttribute('aria-current'),'step');
  assert.equal(await top.isVisible(),false);
  for (const box of [scenario,answer]) assert.equal(await box.evaluate(el=>el.open),false);
  for (const file of ['catering_shift.csv']) {
    const link = article.locator('a[href="../data/'+file+'"]').first();
    assert.equal(await link.count(),1);
    const data = await page.request.get(await link.evaluate(a=>a.href));
    assert.equal(data.status(),200);
    assert((await data.text()).trim().split('\n')[0].trim().split(',').includes('lead_id'));
  }
  await scenario.locator('summary').click();
  assert.equal(await scenario.evaluate(el=>el.open),true);
  assert.equal(await answer.evaluate(el=>el.open),false);
  await answer.locator('summary').click();
  assert.equal(await answer.evaluate(el=>el.open),true);
  await shot('transfer');
  await page.goBack();
  await top.waitFor();
  assert.equal(await nav('task-final').getAttribute('aria-current'),'step');
  await page.locator('.sec-pager a.next').click();
  await transfer.waitFor();
  await page.locator('.lnav-one').click();
  assert.equal(await top.isVisible(),true);
  assert.equal(await speed.isVisible(),true);
  assert(await speed.evaluate((el,id)=>!!(el.compareDocumentPosition(document.getElementById(id)) &
    Node.DOCUMENT_POSITION_FOLLOWING),transferId));
  await nav('task-speed').click();
  assert.equal(await nav('task-speed').getAttribute('aria-current'),'step');
  assert.equal(await nav('task-speed').locator('.lnav-star').count(),1);
  await page.locator('.lnav-one').click();
  assert.equal(await speed.isVisible(),true);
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
  assert.equal(await questions.count(),13);
  assert.equal(await options.evaluate(el=>el.open),true);
  await options.locator('[data-q="c1"] .picked').waitFor();
  assert.equal(await picked().count(),1);
  const quizKey = await page.evaluate(name=>window.DSC.testQuestionKey(name,'c1',1),test);
  const oldAnswer = (await profile()).quiz[quizKey];
  assert.equal(oldAnswer.a,0);
  const unanswered = await options.locator('.quiz-c:not([data-answered])').all();
  for (const q of unanswered.reverse()) await q.locator('.qopt').first().click();
  assert.equal(await picked().count(),13);
  assert.deepEqual((await profile()).quiz[quizKey],oldAnswer);
  for (const main of [true,false]) {
    await open('index');
    await toggle(main);
    assert.deepEqual(await page.locator('.ch-rows a:visible').evaluateAll(nodes=>nodes.map(a=>a.getAttribute('href'))),
      rows.filter(r=>!main||r.core).map(row=>row.lesson+'.html'));
    const facts = await page.locator('.ch-facts:visible').innerText();
    assert.match(facts,main?/12\s*уроков[\s\S]*87\s*задач/:/13\s*уроков[\s\S]*93\s*задач/);
    assert.match(await page.locator('.lesson-head .eyebrow').innerText(),main?/11 ч 40 мин/:/12 ч 50 мин/);
    const path = rows.filter(r=>!main||r.core);
    for (const [i,{lesson,pager}] of path.entries()) {
      await open(lesson);
      const links = await page.locator('nav.pager a:visible').evaluateAll(nodes=>nodes.map(a=>a.getAttribute('href')));
      const expected = !main || lesson==='test' ? pager : [
        (path[i-1]?.lesson||'index')+'.html',path[i+1].lesson+'.html'
      ];
      assert.deepEqual(links,expected,lesson);
    }
    assert.equal(await picked().count(),13);
    assert.equal(await page.locator('#test-result [data-route-score]').count(),1);
    await page.locator('nav.pager .prev').click();
    assert.equal(new URL(page.url()).pathname,'/'+project+'.html');
    console.log(main?'Основной':'Полный',path.length-1,'уроков, 13 ответов, возврат к проекту');
  }

  await go('ch07/07b-own-steps.html#task-group-ratio');
  await toggle(true);
  assert.equal(await page.locator('#ch07-leave-deep').getAttribute('href'),'08-tuning.html');
  await go('index.html');
  assert.equal(await page.locator('#resume-link').getAttribute('href'),'ch07/08-tuning.html');
  await page.locator('#resume-link').click();
  await toggle(false);
  await page.locator('#ch07-return-deep').click();
  assert.match(page.url(),/07b-own-steps\.html#task-group-ratio$/);
  console.log('Возврат к собственному шагу конвейера после смены пути');
  await page.setViewportSize({width:390,height:844});
  for (const view of [project+'.html#project-review',project+'.html#'+transferId,'ch07/test.html','stats.html']) {
    await go(view);
    if(view.endsWith("#project-review")) await shot("project-mobile");
    const overflow = await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
    if(overflow){
      await shot('overflow');
      console.log(view,overflow,await page.evaluate(()=>Array.from(document.querySelectorAll('body *')).filter(
        e=>e.getBoundingClientRect().right>innerWidth && e.getBoundingClientRect().height>0)
        .slice(0,12).map(e=>[e.tagName,e.className,e.getBoundingClientRect().right,e.textContent.trim().slice(0,48)])));
    }
    assert.equal(overflow,0,view);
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
