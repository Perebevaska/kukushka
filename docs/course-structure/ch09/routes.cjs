const assert = require('node:assert/strict');

module.exports = async function routes({page, rows, open, go, profile, toggle, shot}) {
  const home = 'index.html';
  const intro = 'ch09/index.html';
  const test = rows.at(-1);
  const key = 'ch09/05-project';
  const project = key + '.html';
  const bookmark = project + '#task-new-member';
  const handoff = 'ch15/01-artifact.html';
  const resume = page.locator('#resume-link');
  const returnToSpecialization = page.locator('#ch09-return-deep');
  const leaveSpecialization = page.locator('#ch09-leave-deep');
  const tableModels = page.locator('#specializations details')
    .filter({has: page.getByText('Табличные модели', {exact: false})});
  const forecast = page.locator('[data-project-forecast="' + key + '"]');
  const questions = page.locator('.test-questions');
  const quiz = questions.locator('.quiz-c');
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
    assert(!shape.split(' ').some(id => id.startsWith('ch09/')));
    const headline = await page.locator('#core-progress').innerText();
    await go('stats.html');
    const remaining = await page.locator('#forecast').getAttribute('data-remaining');
    return {shape, headline, remaining};
  }

  for (const previous of [null, saved]) {
    await restore(previous);
    const mainBefore = await mainProgress();
    for (const start of [home, 'ch08/test.html']) {
      await go(start + '#specializations');
      await tableModels.locator('summary').click();
      assert.match(await tableModels.innerText(), /Входные навыки[\s\S]*Результат/);
      const step = tableModels.locator('a[href$="' + intro + '"]');
      await step.click();
      assert(page.url().endsWith(intro));
      assert.equal(await leaveSpecialization.getAttribute('href'), '../' + handoff);
      assert.match(await page.locator('.ch-facts').innerText(), /7\s*уроков[\s\S]*59\s*задач/);
      assert.deepEqual(await hrefs(page.locator('.ch-rows a:visible')), rows.map(row => row.lesson + '.html'));
      await page.getByRole('link', {name:'Начать с урока 1 →'}).click();
      assert(page.url().endsWith('ch09/01-vectors.html'));
    }

    await go(bookmark);
    await page.locator('#task-new-member .CodeMirror').first().waitFor({state:'attached'});
    await toggle(false);
    assert(!await leaveSpecialization.isVisible());
    await toggle(true);
    assert(page.url().endsWith(bookmark));
    const homeResume = async () => {
      await go(home);
      assert.equal(await resume.getAttribute('href'), bookmark);
      await resume.click();
      assert(page.url().endsWith(bookmark));
      await page.locator('#task-new-member .CodeMirror').first().waitFor({state:'attached'});
    };
    await homeResume();
    await leaveSpecialization.click();
    assert(page.url().endsWith(handoff));
    await page.locator('.lnav').waitFor();
    await page.waitForFunction(() => window.DSC.Progress.state?.last?.lesson === 'ch15/01-artifact');
    await go(home);
    assert.equal(await resume.getAttribute('href'), handoff);
    assert.equal(await returnToSpecialization.getAttribute('href'), bookmark);
    await returnToSpecialization.click();
    assert(page.url().endsWith(bookmark));

    for (const filtered of [true, false]) {
      await open('index');
      await toggle(filtered);
      for (const {lesson,pager} of rows) {
        await open(lesson);
        assert.deepEqual(await hrefs(page.locator('nav.pager a:visible')), pager, lesson);
      }
    }
    await quiz.first().locator('.qopt').first().waitFor({state:'attached'});
    assert.equal(await questions.evaluate(node => node.open), Boolean(previous));
    assert.equal(await questions.locator('.quiz-c:visible').count(), previous ? 16 : 0);
    assert(await questions.evaluate(node => {
      const before = [];
      for (let sibling = node.previousElementSibling; sibling; sibling = sibling.previousElementSibling) {
        before.push(sibling.textContent);
      }
      return before.join('\n').includes('R²');
    }));
    assert.deepEqual(await quiz.evaluateAll(cards => cards.map(q => q.dataset.lesson)), test.sources);
    if (!previous) await questions.locator('summary').click();
    for (const q of await quiz.all()) {
      if (!await q.getAttribute('data-answered')) await q.locator('.qopt').first().click();
    }
    await toggle(true);
    assert.equal(await quiz.locator('.picked:visible').count(), 16);
    assert.match(await page.locator('#test-result .exam-score').innerText(), /\d+ из 16/);
    await shot('test');
    await page.locator('nav.pager a.next').click();
    assert(page.url().endsWith('ch10/index.html'));
    const updated = await profile();
    for (const [id, answer] of Object.entries(previous?.quiz || {})) assert.deepEqual(updated.quiz[id], answer, id);
    for (const [id, entry] of Object.entries(previous?.tasks || {})) assert.deepEqual(updated.tasks[id], entry, id);

    await go(project + '#project-review');
    const box = page.locator('#project-review');
    assert.match(await box.innerText(), /10⁻⁸ тыс. ₽/);
    const status = id => box.locator('[data-project-status="' + id + '"]:not(:empty)');
    const field = id => box.locator('[data-project-check="' + id + '"]');
    assert.match(await status('practice').innerText(), /из 8 обязательных/);
    assert.match(await status('files').innerText(), /ещё не отмечена/);
    assert.match(await status('selfcheck').innerText(), /0 из 2/);
    assert.match(await status('review').innerText(), /Нет данных о ревью/);
    assert(!await field('review').isVisible());
    const download = box.locator('a[href="../notebooks/ch09-family-template.ipynb"][download]');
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
    assert.match(await status('practice').innerText(), /8 из 8 обязательных/);
    assert.match(await status('files').innerText(), /ещё не отмечена/);
    assert.match(await status('selfcheck').innerText(), /0 из 2/);
    assert.match(await status('review').innerText(), /Нет данных о ревью/);
    await shot('project-before');

    await go('stats.html');
    assert.match(await forecast.innerText(), /специализация[\s\S]*самопроверка \(2 из 2/);
    assert.equal(await forecast.locator('a').getAttribute('href'), project + '#project-review');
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
    assert(!practice[key + '/attack']?.solved);
    await page.reload();
    assert.match(await status('selfcheck').innerText(), /выполнена/);
    assert.match(await status('review').innerText(), /Нет данных о ревью/);
    await shot('project');
    await go('stats.html');
    assert(!await forecast.isVisible());
    await go(project + '#project-review');
    await box.locator('details summary').click();
    await field('review').check();
    await page.reload();
    assert.match(await status('review').innerText(), /Отмечено подтверждение коллеги/);
    assert.deepEqual((await profile()).tasks, practice);

    await go(project + '#task-tree-hidden');
    const transfer = page.locator('#после-проекта');
    await page.locator('#task-tree-hidden a[href="#после-проекта"]').click();
    await transfer.waitFor();
    assert.equal(await page.locator('.sec-pager a.next').getAttribute('href'), '#recap');
    assert(await transfer.evaluate(heading => {
      const after = Node.DOCUMENT_POSITION_FOLLOWING;
      return (document.getElementById('practice').compareDocumentPosition(heading) & after) &&
        (heading.compareDocumentPosition(document.getElementById('recap')) & after);
    }));
    await go(home);
    assert.equal(decodeURI(await resume.getAttribute('href')), project + '#после-проекта');
    assert.deepEqual(await mainProgress(), mainBefore);
    console.log(previous ? 'Прежний профиль' : 'Чистый профиль',
      '· входы с главной и из главы 8, все переходы и 16 вопросов, готовность проекта, основной прогресс без прибавки.');
  }

  await page.setViewportSize({width:390,height:844});
  for (const [path, name] of [
    [home + '#specializations', 'specializations-mobile'], [intro, 'mobile'],
    [project + '#project-review', 'project-mobile'], [project + '#после-проекта', 'transfer-mobile'],
    ['ch09/test.html', 'test-mobile'], ['stats.html', null]
  ]) {
    await go(path);
    if (path.endsWith('#specializations')) await tableModels.locator('summary').click();
    if (path.endsWith('#после-проекта')) {
      const article = page.locator('article.theory').filter({has: page.locator('#после-проекта')});
      for (const summary of await article.locator('summary').all()) await summary.click();
    }
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), path);
    if (name) await shot(name);
  }
  await page.setViewportSize({width:1200,height:840});
  console.log('Ширина 390 px · специализация, проект, разбор, тест и статистика.');
  if (!process.env.SKIP_CARDS) await require('./cards.cjs')({page,go,profile});
};
