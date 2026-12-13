const assert = require('node:assert/strict');

module.exports = async function routes({page, rows, open, go, profile, toggle, shot}) {
  const home = 'index.html';
  const intro = 'ch14/index.html';
  const previousTest = 'ch13/test.html';
  const nextIntro = 'ch15/index.html';
  const handoff = 'ch15/01-artifact.html';
  const key = 'ch14/05-project';
  const project = key + '.html';
  const bookmark = project + '#task-alerts';
  const review = project + '#project-review';
  const transfer = project + '#после-проекта';
  const test = rows.at(-1);
  const testPage = 'ch14/test.html';
  const numQuestions = 15;
  const resume = page.locator('#resume-link');
  const returnToSpecialization = page.locator('#ch14-return-deep');
  const leaveSpecialization = page.locator('#ch14-leave-deep');
  const vision = page.locator('#specializations details')
    .filter({has: page.getByText('Нейросети и зрение', {exact:false})});
  const questions = page.locator('.test-questions');
  const quiz = questions.locator('.quiz-c');
  const forecast = page.locator('[data-project-forecast="' + key + '"]');
  const chapterMeter = page.locator('[data-route-progress="ch14"] [data-progress-route]');
  const hrefs = locator => locator.evaluateAll(links => links.map(a => a.getAttribute('href')));
  const saved = await profile();

  async function restore(state) {
    await go(home);
    await page.evaluate(state => {
      localStorage.clear();
      if (state) localStorage.setItem('dsc.v2.state', JSON.stringify(state));
    }, state);
    await page.reload();
  }

  async function mainProgress() {
    await go(home);
    await toggle(true);
    const shape = await page.locator('.core-path').getAttribute('data-core-keys');
    assert(!shape.split(' ').some(id => id.startsWith('ch14/')));
    const headline = await page.locator('#core-progress').innerText();
    await go('stats.html');
    const remaining = await page.locator('#forecast').getAttribute('data-remaining');
    assert.match(remaining, /^\d+$/);
    return {shape, headline, remaining};
  }

  for (const previous of [null, saved]) {
    await restore(previous);
    if (previous) {
      await page.evaluate(() => {
        const p = window.DSC.Progress;
        p.updateTask('ch14/04c-detection/iou-hand', {code:'# площадь пары',hints:1,help:1});
        p.updateTask('ch14/04c-detection/match', {code:'# список объектов'});
        p.save();
      });
    }
    const mainBefore = await mainProgress();
    for (const start of [home, 'ch08/test.html']) {
      await go(start + '#specializations');
      await vision.locator('summary').click();
      assert.match(await vision.innerText(), /Входные навыки[\s\S]*Результат/);
      assert.match(await vision.innerText(), /Выбор правила вызова пекаря/);
      await vision.locator('a[href$="' + intro + '"]').click();
      assert(page.url().endsWith(intro));
      assert.equal(await leaveSpecialization.getAttribute('href'), '../' + handoff);
      assert.match(await page.locator('.ch-facts').innerText(), /8\s*уроков[\s\S]*61\s*задач/);
      assert.deepEqual(await hrefs(page.locator('.ch-rows a:visible')), rows.map(row => row.lesson + '.html'));
      assert.match(await chapterMeter.innerText(), /Специализация · 0 из 8 уроков/);
      await page.getByRole('link', {name:'Начать с урока 1 →'}).click();
      assert(page.url().endsWith('ch14/01-pixels.html'));
    }

    await go('ch14/04c-detection.html#task-iou-hand');
    const ids = ['iou-hand','iou','box-format','mask-iou','match','nms'];
    const tasks = page.locator('section.task');
    assert.deepEqual(await tasks.evaluateAll(cards => cards.map(c => c.dataset.task)), ids);
    assert.deepEqual(await hrefs(page.locator('.practice-link a')), ids.map(id => '#task-'+id));
    await page.locator('#task-iou-hand .CodeMirror').first().waitFor({state:'attached'});
    if (previous) {
      for (const [id, code] of [['iou-hand','# площадь пары'],['match','# список объектов']]) {
        assert.equal(await page.locator('#task-'+id+' .CodeMirror').first().evaluate(n=>n.CodeMirror.getValue()),code);
      }
    }
    await shot('boxes');
    await go(previousTest);
    await page.waitForFunction(() => window.DSC?.Progress?.state?.last?.lesson === 'ch13/test');
    await page.locator('nav.pager a.next').click();
    assert(page.url().endsWith(intro));
    await page.locator('nav.pager a.prev').click();
    assert(page.url().endsWith(previousTest));

    await go(bookmark);
    await page.locator('#task-alerts .CodeMirror').first().waitFor({state:'attached'});
    await toggle(false);
    assert(!await leaveSpecialization.isVisible());
    await toggle(true);
    assert(page.url().endsWith(bookmark));
    await go(home);
    assert.equal(await resume.getAttribute('href'), bookmark);
    await resume.click();
    assert(page.url().endsWith(bookmark));
    await leaveSpecialization.click();
    assert(page.url().endsWith(handoff));
    await page.waitForFunction(() => window.DSC?.Progress?.state?.last?.lesson === 'ch15/01-artifact');
    await go(home);
    assert.equal(await resume.getAttribute('href'), handoff);
    assert.equal(await returnToSpecialization.getAttribute('href'), bookmark);
    assert.equal(await page.locator('#ch13-return-deep').getAttribute('href'), previousTest);
    await returnToSpecialization.click();
    assert(page.url().endsWith(bookmark));

    for (const coreOnly of [true, false]) {
      await open('index');
      await toggle(coreOnly);
      assert.deepEqual(await hrefs(page.locator('.ch-rows a:visible')), rows.map(row => row.lesson + '.html'));
      assert.equal(await page.locator('[data-chp="ch14"]').innerText(), '8');
      for (const {lesson,pager} of rows) {
        await open(lesson);
        assert.deepEqual(await hrefs(page.locator('nav.pager a:visible')), pager, lesson);
      }
    }
    await quiz.first().locator('.qopt').first().waitFor({state:'attached'});
    assert.equal(await questions.evaluate(node => node.open), Boolean(previous));
    assert.equal(await quiz.locator('.qopt:visible').count() > 0, Boolean(previous));
    const prompts = page.locator('.test-body > p:visible');
    assert.match(await prompts.first().innerText(), /До выбора вариантов/);
    assert.match(await prompts.first().innerText(), /Сколько сообщений/);
    assert.match(await questions.evaluate(node => node.previousElementSibling.textContent), /тёмные кадры/);
    assert.deepEqual(await quiz.evaluateAll(cards => cards.map(q => q.dataset.lesson)), test.sources);
    if (!previous) await questions.locator('summary').click();
    for (const q of await quiz.all()) {
      if (!await q.getAttribute('data-answered')) await q.locator('.qopt').first().click();
    }
    await toggle(true);
    assert.equal(await quiz.locator('.picked:visible').count(), numQuestions);
    assert.match(await page.locator('#test-result .exam-score').innerText(), /\d+ из 15/);
    await shot('test');
    await go(home);
    assert.equal(await resume.getAttribute('href'), testPage + '#c15');
    await resume.click();
    await page.locator('nav.pager a.prev').click();
    assert(page.url().endsWith(project));
    await page.locator('.lnav a[href="#recap"]').click();
    await page.locator('nav.pager a.next').click();
    assert(page.url().endsWith(testPage));
    await quiz.locator('.picked').first().waitFor();
    assert.equal(await quiz.locator('.picked:visible').count(), numQuestions);
    await page.locator('nav.pager a.next').click();
    assert(page.url().endsWith(nextIntro));
    await page.locator('nav.pager a.prev').click();
    assert(page.url().endsWith(testPage));
    await page.locator('a[href="../index.html#specializations"]').first().click();
    assert(page.url().endsWith('index.html#specializations'));
    await page.locator('#specializations').waitFor();
    const updated = await profile();
    for (const [id, answer] of Object.entries(previous?.quiz || {})) assert.deepEqual(updated.quiz[id], answer, id);
    for (const [id, entry] of Object.entries(previous?.tasks || {})) assert.deepEqual(updated.tasks[id], entry, id);

    await go(review);
    const box = page.locator('#project-review');
    const status = id => box.locator('[data-project-status="' + id + '"]:not(:empty)');
    const field = id => box.locator('[data-project-check="' + id + '"]');
    assert.match(await box.innerText(), /журнал вызовов второй смены/);
    assert.match(await status('practice').innerText(), /0 из 5 обязательных/);
    assert.match(await status('files').innerText(), /ещё не отмечена/);
    assert.match(await status('selfcheck').innerText(), /0 из 2/);
    assert.match(await status('review').innerText(), /Нет данных о ревью/);
    assert(!await field('review').isVisible());
    const download = box.locator('a[href="../notebooks/ch14-project-template.ipynb"][download]');
    const notebook = await page.request.get(await download.evaluate(a => a.href));
    assert.equal(notebook.status(), 200);
    assert.equal((await notebook.json()).nbformat, 4);
    await page.evaluate(key => {
      const progress = window.DSC.Progress;
      const lesson = window.DSC.lessonEntry(key).ls;
      for (const task of lesson.tasks.filter(task => task.level !== 'star')) {
        const id = key + '/' + task.id;
        if (!progress.isSolved(id)) progress.updateTask(id, {solved: progress.state.t});
      }
      for (const section of lesson.secs) progress.state.read[key + '#' + section] = {t: progress.state.t};
      progress.save();
    }, key);
    await page.reload();
    assert.match(await status('practice').innerText(), /5 из 5 обязательных/);
    assert.match(await status('files').innerText(), /ещё не отмечена/);
    assert.match(await status('selfcheck').innerText(), /0 из 2/);
    assert.match(await status('review').innerText(), /Нет данных о ревью/);
    assert.match(await box.innerText(), /письмо управляющей KZN-1/);
    await shot('project-before');

    await go('stats.html');
    assert.match(await chapterMeter.innerText(), /Специализация · 1 из 8 уроков/);
    assert.match(await forecast.innerText(), /специализация[\s\S]*самопроверка \(2 из 2/);
    assert.equal(await forecast.locator('a').getAttribute('href'), review);
    await forecast.locator('a').click();
    await field('prepared').check();
    await field('run').check();
    assert.match(await status('files').innerText(), /Файлы подготовлены/);
    assert.match(await status('selfcheck').innerText(), /1 из 2/);
    await go('stats.html');
    assert.match(await forecast.innerText(), /самопроверка \(1 из 2/);
    assert.doesNotMatch(await forecast.innerText(), /подготовка/);
    await forecast.locator('a').click();
    await field('conclusions').check();
    const practice = (await profile()).tasks;
    for (const id of ['restock']) assert(!practice[key + '/' + id]?.solved);
    await page.reload();
    assert.match(await status('selfcheck').innerText(), /выполнена/);
    assert.match(await status('review').innerText(), /Нет данных о ревью/);
    await shot('project');
    await go('stats.html');
    assert(!await forecast.isVisible());
    await go(review);
    await box.locator('details summary').click();
    await field('review').check();
    await page.reload();
    assert.match(await status('review').innerText(), /Отмечено подтверждение коллеги/);
    assert.deepEqual((await profile()).tasks, practice);

    await go(bookmark);
    const afterProject = page.locator('#после-проекта');
    await page.locator('#task-alerts a[href="#после-проекта"]').click();
    await afterProject.waitFor();
    assert.equal(await page.locator('.sec-pager a.next').getAttribute('href'), '#recap');
    assert(await afterProject.evaluate(heading => {
      const after = Node.DOCUMENT_POSITION_FOLLOWING;
      return (document.getElementById('practice').compareDocumentPosition(heading) & after) &&
        (heading.compareDocumentPosition(document.getElementById('recap')) & after);
    }));
    await afterProject.locator('..').locator('a[href="#task-restock"]').click();
    await page.locator('#task-restock').waitFor();
    await page.locator('.sec-pager a.next').click();
    await afterProject.waitFor();
    await go(home);
    assert.equal(decodeURI(await resume.getAttribute('href')), transfer);
    await resume.click();
    await page.locator('.sec-pager a.next').click();
    await page.locator('nav.pager a.next').click();
    assert(page.url().endsWith(testPage));
    await page.locator('nav.pager a.prev').click();
    assert(page.url().endsWith(project));
    assert.deepEqual(await mainProgress(), mainBefore);
    console.log(previous ? 'Прежний профиль' : 'Чистый профиль',
      '· входы с главной и из глав 8 и 13, переходы и 15 вопросов, готовность проекта, основной прогресс.');
  }

  await page.setViewportSize({width:390,height:844});
  for (const [path, name] of [
    [home + '#specializations', 'specializations-mobile'], [intro, 'mobile'],
    [review, 'project-mobile'], [transfer, 'transfer-mobile'],
    ['ch14/04c-detection.html#task-iou-hand', 'boxes-mobile'], [testPage, 'test-mobile'], ['stats.html', null]
  ]) {
    await go(path);
    if (path.endsWith('#specializations')) await vision.locator('summary').click();
    if (path === transfer) await page.locator('#после-проекта').waitFor();
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), path);
    if (name) await shot(name);
  }
  await page.setViewportSize({width:1200,height:840});
  console.log('Ширина 390 px · специализация, проект, разбор, рамки, тест и статистика.');
  await go(project + '#от-кадра-к-вызову');
  const q = page.locator('.quiz-c[data-q="c1"]');
  await q.locator('.qopt').filter({hasText:'Чтобы модель могла'}).click();
  assert.equal(await q.getAttribute('data-answered'), 'fail');
  const feedback = await q.locator('.quiz-why:visible').allTextContents();
  assert(feedback.some(t => t.includes('каждого кадра отдельно')));
  assert(feedback.some(t => t.includes('каждые 15 минут')));
  await go(project + '#task-restock');
  assert.match(await page.locator('#task-restock').innerText(), /Прочитайте из архива три массива/);
  await go('ch14/04c-detection.html#task-match');
  assert.match(await page.locator('#task-match').innerText(), /Оставьте оба списка/);
  if (!process.env.SKIP_CARDS) await require('./cards.cjs')({page,go,profile});
};
