// Проверка локальной копии с синтетическим профилем до пересборки.
const assert = require('node:assert/strict');

module.exports = async function routes({page, rows, open, go, profile, toggle, shot}) {
  const saved = await profile();
  const project = 'ch15/06-final-project.html';
  const review = page.locator('#project-review');
  const next = page.locator('nav.pager a.next:visible');
  const hrefs = links => links.evaluateAll(nodes => nodes.map(a => a.getAttribute('href')));
  await go('ch08/test.html');
  await toggle(true);
  await next.click();
  await page.waitForURL('**/ch15/01-artifact.html');
  assert.match(page.url(), /ch15\/01-artifact\.html/);
  await go('ch15/01-artifact.html#recap');
  await next.click();
  await page.waitForURL('**/'+project);
  assert(page.url().endsWith(project));
  await go(project+'#recap');
  assert.deepEqual(await hrefs(page.locator('nav.pager a:visible')), ['01-artifact.html','test.html']);
  await next.click();
  await page.locator('.test-questions .picked').first().waitFor();
  const options = page.locator('.test-questions');
  const visible = () => options.locator('.quiz-c:visible').evaluateAll(nodes => nodes.map(q => q.dataset.q));
  const pick = async () => {
    for (const id of await visible()) {
      const q = options.locator('[data-q="'+id+'"]');
      if(await q.getAttribute('data-answered'))continue;
      await q.locator('.qopt').first().click();
    }
  };
  assert.deepEqual(await visible(),['c1','c2','c3','c16','c17']);
  assert.equal(await options.locator('.picked').count(),1);
  await pick();
  const mainScore = page.locator('#test-result [data-route-score="core"]');
  const fullScore = page.locator('#test-result [data-route-score="full"]');
  const score = await mainScore.innerText();
  assert.match(score,/верно \d из 5/);
  const main = (await profile()).quiz;
  await shot('test-core');
  await toggle(false);
  assert.deepEqual(await visible(), rows.at(-1).questions);
  assert.match(await fullScore.innerText(),/отвечено 5 из 17/);
  await pick();
  assert.match(await fullScore.innerText(),/верно \d+ из 17/);
  await shot('test-full');
  await toggle(true);
  await page.reload();
  assert.equal(await mainScore.innerText(),score);
  const after = await profile();
  for (const q of [saved.quiz,main]) for (const [k,v] of Object.entries(q)) assert.deepEqual(after.quiz[k],v);
  for (const [k,v] of Object.entries(saved.tasks)) assert.deepEqual(after.tasks[k],v,k);
  assert.deepEqual(after.notes,saved.notes);
  for (const mode of [true,false]) {
    await open('index');
    await toggle(mode);
    const path = rows.filter(r=>!mode||r.core||r.lesson==='test');
    assert.deepEqual(await hrefs(page.locator('.ch-rows a:visible')),path.map(r=>r.lesson+'.html'));
    assert.match(await page.locator('.ch-facts:visible').innerText(),mode?/17\s*задач/:/57\s*задач/);
    await go('ch15/01-artifact.html#recap');
    assert.equal(await next.getAttribute('href'),mode?'06-final-project.html':'02-service.html');
  }
  console.log('Два маршрута, тест 5/17, заметка, решение и черновик сохранены');
  await go(project+'#project-review');
  const links = await hrefs(review.locator('a[href^="#этап-"]'));
  assert.equal(links.length,5);
  for (const [i,link] of links.entries()) {
    await review.locator('a[href="'+link+'"]').click();
    const box=page.locator('[data-project-check="stage-'+(i+1)+'"]');
    await box.check();
    await page.reload();
    assert(await box.isChecked());
    if (i===2) {
      await go('index.html');
      const resume=page.locator('#resume-link');
      assert.equal(decodeURIComponent(await resume.getAttribute('href')),project+link);
      await resume.click();
      assert(await box.isVisible());
    }
    await go(project+'#project-review');
    assert.match(await review.locator('[data-stage-mark]').nth(i).innerText(),/Готово/);
    assert.match(await review.locator('[data-project-status="review"]').innerText(),/Нет данных о ревью/);
  }
  assert.match(await review.locator('[data-project-status="selfcheck"]').innerText(),/Самопроверка выполнена/);
  assert.equal((await profile()).tasks['ch15/06-final-project/audit'].solved,undefined);
  const stage = page.locator('#stage-iv');
  const status = stage.locator('[data-stage-iv-status]');
  const forecast = page.locator('[data-project-forecast="ch15/06-final-project"]');
  await go('index.html#stage-iv');
  assert.match(await stage.innerText(),/13 ч 25 мин/);
  assert.match(await status.innerText(),/ещё в работе/);
  assert.match(await stage.innerText(),/Самопроверка выполнена/);
  await go('stats.html');
  assert.match(await forecast.innerText(),/подготовка комплекта/);
  await forecast.locator('a').click();
  await review.locator('[data-project-check="prepared"]').check();
  await go('stats.html');
  assert.equal(await forecast.count(),1);
  assert(await forecast.isHidden());
  await go('index.html#stage-iv');
  assert.match(await status.innerText(),/Этап завершён/);
  assert.match(await stage.innerText(),/Нет данных о ревью/);
  assert.match(await stage.innerText(),/0 из 6 обязательных/);
  await shot('stage-iv');
  await stage.locator('a[href$="#project-review"]').click();
  await review.waitFor();
  await shot('stages');
  await review.locator('summary').click();
  const external=review.locator('[data-project-check="review"]');
  await external.check();
  assert.match(await review.locator('[data-project-status="review"]').innerText(),/подтверждение коллеги/);
  await external.uncheck();
  await go(project+'#перенос-на-выездной-сервис');
  await page.locator('#перенос-на-выездной-сервис').waitFor();
  const width=page.viewportSize();
  await page.setViewportSize({width:390,height:844});
  for (const hash of ['#project-review',...links]) {
    await go(project+hash);
    await page.locator(hash).waitFor();
    await page.keyboard.press('Escape');
    await page.waitForTimeout(300);
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),hash);
    if(hash===links[0])await shot('mobile-stage');
  }
  await page.setViewportSize(width);
  console.log('5 этапов, перезапуск, продолжение с этапа 3, независимый отзыв, ширина 390');
  await go('ch15/05-project.html#task-advice');
  const choice = page.locator('#task-advice details').filter({hasText:'Открыть варианты'});
  assert.equal(await choice.locator('li:visible').count(),0);
  await choice.locator('summary').click();
  assert.equal(await choice.locator('li:visible').count(),4);
  if (!process.env.SKIP_CARDS) await require('./cards.cjs')({page,go,profile});
  // Закрываем редактор до очистки профиля, чтобы сработало сохранение черновика.
  await go('index.html');
  // Старый профиль с зачётом карточек, без данных о файлах или внешнем отзыве.
  const onlyCards = await profile();
  onlyCards.projects = {};
  for(const id of rows.at(-2).tasks){
    const t='2026-01-01T10:00:00Z';
    onlyCards.tasks['ch15/06-final-project/'+id] = {solved:t,t};
  }
  await page.evaluate(state=>localStorage.setItem('dsc.v2.state',JSON.stringify(state)),onlyCards);
  await page.reload();
  assert.match(await stage.innerText(),/6 из 6 обязательных/);
  assert.match(await stage.innerText(),/Готовность файлов ещё не отмечена/);
  assert.match(await stage.innerText(),/Нет данных о ревью/);
  assert.match(await status.innerText(),/ещё в работе/);
  console.log('Готовность комплекта, практика и внешний отзыв независимы');
};
