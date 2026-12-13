// Основной и полный пути, оба проекта и специализации на временном профиле.
const assert = require('node:assert/strict');

module.exports = async function routes({page, rows, open, go, profile, toggle, shot}) {
  const stage = page.locator('#stage-iii');
  const stageStatus = stage.locator('[data-stage-iii-status]');
  const specializations = page.locator('#specializations');
  const next = page.locator('nav.pager a.next:visible');
  const resume = page.locator('#resume-link');
  const test = rows.at(-1);
  const mainLessons = new Set(rows.filter(row => row.core).map(row => row.lesson));
  const mainQuestions = test.questions.filter((_, i) => mainLessons.has(test.sources[i]));
  const hrefs = locator => locator.evaluateAll(links => links.map(a => a.getAttribute('href')));
  const solved = state => Object.keys(state.tasks).filter(key => state.tasks[key].solved).sort();
  const restore = async state => {
    await go('index.html');
    await page.evaluate(state => {
      localStorage.clear();
      if (state) localStorage.setItem('dsc.v2.state', JSON.stringify(state));
    }, state);
    await page.reload();
  };
  const saved = await profile();

  await restore(null);
  for (const main of [true, false]) {
    await open('index');
    await toggle(main);
    const path = rows.filter(row => !main || row.core);
    assert.deepEqual(await hrefs(page.locator('.ch-rows a:visible')), path.map(row => row.lesson + '.html'));
    assert.match(await page.locator('.ch-facts:visible').innerText(),
      main ? /7\s*уроков[\s\S]*60\s*задач, из них 54/ : /11\s*уроков[\s\S]*91\s*задач, из них 83/);
    assert.match(await page.locator('.lesson-head .eyebrow').innerText(), main ? /10 ч/ : /14 ч 10 мин/);
    for (const [i, row] of path.entries()) {
      await open(row.lesson);
      const expected = main && row.lesson !== 'test'
        ? [(path[i-1]?.lesson || 'index') + '.html', path[i+1].lesson + '.html']
        : row.pager;
      assert.deepEqual(await hrefs(page.locator('nav.pager a:visible')), expected, row.lesson);
    }
    console.log(main ? 'Основной путь' : 'Полный путь', path.length - 1, 'уроков. Ссылки в обе стороны из чистого профиля.');
  }

  await restore(saved);
  await go('ch08/01a-pilot.html#task-pilot-delta');
  await toggle(true);
  const recap = async () => {
    const recapLink = page.locator('.lnav a[href="#recap"]');
    if (!await recapLink.isVisible()) await page.locator('.side-course .lnav-switch').click();
    await recapLink.click();
  };
  await recap();
  await next.click();
  assert.match(page.url(), /\/ch08\/02-budget\.html/);
  await recap();
  await next.click();
  assert.match(page.url(), /\/ch08\/05-explain\.html/);
  await recap();
  await page.locator('nav.pager a.prev:visible').click();
  assert.match(page.url(), /\/ch08\/02-budget\.html/);
  await toggle(false);
  await recap();
  await next.click();
  assert.match(page.url(), /\/ch08\/03-risk\.html/);

  const bookmark = 'ch08/01b-metric-tree.html#task-order-swap';
  await go(bookmark);
  await toggle(true);
  assert.equal(await page.locator('#ch08-leave-deep').getAttribute('href'), '02-budget.html');
  await go('index.html');
  assert.equal(await resume.getAttribute('href'), 'ch08/02-budget.html');
  await resume.click();
  await toggle(false);
  await page.locator('#ch08-return-deep').click();
  assert(page.url().endsWith(bookmark));
  const afterRoutes = await profile();
  assert.deepEqual(solved(afterRoutes), solved(saved));
  for (const [key, task] of Object.entries(saved.tasks)) assert.deepEqual(afterRoutes.tasks[key], task, key);

  await open('test');
  await toggle(true);
  const options = page.locator('.test-questions');
  const questions = options.locator('.quiz-c');
  assert.deepEqual(await questions.evaluateAll(nodes => nodes.map(q => q.dataset.lesson)), test.sources);
  assert.equal(await options.evaluate(node => node.open), true);
  const pick = async () => {
    const ids = await options.locator('.quiz-c:not([data-answered]):visible').evaluateAll(nodes => nodes.map(q => q.dataset.q));
    for (const id of ids) {
      await options.locator('[data-q="'+id+'"] .qopt').first().click();
    }
  };
  const mainScore = page.locator('#test-result [data-route-score="core"]');
  const fullScore = page.locator('#test-result [data-route-score="full"]');
  const visibleQuestions = () => options.locator('.quiz-c:visible').evaluateAll(nodes => nodes.map(q => q.dataset.q));
  assert.deepEqual(await visibleQuestions(), mainQuestions);
  await pick();
  assert.equal(await questions.locator('.picked').count(), 9);
  assert.match(await mainScore.innerText(), /верно \d из 9/);
  assert.equal(await fullScore.count(), 0);
  const mainAnswers = (await profile()).quiz;
  for (const [key, answer] of Object.entries(saved.quiz)) assert.deepEqual(mainAnswers[key], answer, key);
  await shot('test-core');
  await toggle(false);
  assert.deepEqual(await visibleQuestions(), test.questions);
  assert.match(await fullScore.innerText(), /отвечено 9 из 15/);
  await pick();
  assert.match(await fullScore.innerText(), /верно \d+ из 15/);
  assert.equal(await questions.locator('.picked').count(), 15);
  const fullAnswers = (await profile()).quiz;
  for (const [key, answer] of Object.entries(mainAnswers)) assert.deepEqual(fullAnswers[key], answer, key);
  await shot('test-full');
  await toggle(true);
  assert(!mainQuestions.includes((await profile()).last.anchor));
  await go('index.html');
  assert.equal(await resume.getAttribute('href'), 'ch08/test.html');
  await resume.click();
  await options.locator('[data-q="c1"] .picked').waitFor();
  assert.deepEqual(await visibleQuestions(), mainQuestions);
  assert.equal(await options.locator('.quiz-c:visible .picked').count(), 9);
  await next.click();
  assert.match(page.url(), /\/ch15\/01-artifact\.html/);
  await recap();
  await next.click();
  assert.match(page.url(), /\/ch15\/06-final-project\.html/);
  console.log('Из прежнего профиля. Две развилки, продолжение, 9 и 15 вопросов по источникам, прежние ответы и выход к выпуску.');

  const choices = [
    ['Продуктовая аналитика', '4 ч 30 мин',
      ['ch02/07-duckdb', 'ch02/07s-subqueries-cte', 'ch02/07a-sql-python', 'ch04/05b-cohorts', 'ch04/05c-dau-mau', 'ch08/01b-metric-tree']],
    ['Табличные модели', '13 ч 25 мин', ['ch09/index', 'ch10/index']],
    ['Прогноз спроса', '4 ч 20 мин', ['ch12/index']],
    ['Обработка текстов', '6 ч', ['ch13/index']],
    ['Нейросети и зрение', '13 ч 50 мин', ['ch11/index', 'ch14/index']],
    ['Выпуск и сопровождение моделей', '8 ч 25 мин',
      ['ch08/04-monitoring', 'ch08/04b-segments', 'ch15/02-service', 'ch15/02b-service-run',
        'ch15/03-experiments', 'ch15/04-deploy', 'ch15/05-project']]
  ];
  for (const [location, prefix] of [['index.html', ''], ['ch08/test.html', '../']]) {
    await go(location + '#specializations');
    assert.equal(await specializations.locator('details').count(), choices.length);
    for (const [label, time, links] of choices) {
      const card = specializations.locator('details').filter({has: page.getByText(label, {exact: false})});
      const title = card.locator('summary');
      assert((await title.innerText()).includes(time), label);
      await title.click();
      assert.match(await card.innerText(), /Входные навыки[\s\S]*Результат/);
      assert.deepEqual(await hrefs(card.locator('ol a:visible')), links.map(link => prefix + link + '.html'));
    }
  }
  await go('index.html#specializations');
  const product = specializations.locator('details').first();
  await product.locator('summary').click();
  await product.locator('a').last().click();
  assert.match(page.url(), /01b-metric-tree\.html/);
  await page.locator('#ch08-leave-deep').click();
  assert.match(page.url(), /02-budget\.html/);
  await toggle(false);
  await page.locator('#ch08-return-deep').click();
  assert.match(page.url(), /01b-metric-tree\.html/);
  await page.waitForFunction(() => window.DSC.Progress.state?.last?.lesson === 'ch08/01b-metric-tree');
  await go('index.html');
  assert.match(await resume.getAttribute('href'), /^ch08\/01b-metric-tree\.html/);
  console.log('Шесть специализаций с маршрутом, входными навыками и результатом. Место в углублении восстанавливается.');

  const projects = [
    ['06-project', 'ch08-sites-template.ipynb', 8, 'profile', 'forest'],
    ['07-final-project', 'ch08-subscription-template.ipynb', 10, 'fp-honest', 'fp-groups']
  ];
  await go('index.html#stage-iii');
  assert.match(await stage.innerText(), /Аналитика с ML[\s\S]*34 ч 30 мин[\s\S]*дополнительной маржи/);
  assert.match(await stageStatus.innerText(), /ещё в работе/);
  assert.equal(await stage.locator('a[href="ch15/01-artifact.html"]').count(), 1);
  const templates = [];
  let first = true;
  for (const [lesson, template, required, transferTask, starred] of projects) {
    const key = 'ch08/' + lesson;
    const path = key + '.html';
    const box = page.locator('#project-review');
    const transfer = page.locator('#после-проекта');
    const status = id => box.locator('[data-project-status="'+id+'"]:not(:empty)');
    const check = id => box.locator('[data-project-check="'+id+'"]');
    const forecast = page.locator('[data-project-forecast="'+key+'"]');
    await go(path + '#ваш-план-перед-ориентиром');
    assert(await page.locator('#ваш-план-перед-ориентиром').isVisible());
    if (!first) {
      const step = await page.locator('h2[id^="шаг-5-"]').getAttribute('id');
      await go(path + '#' + step);
      const deferred = page.locator('details').filter({has: page.locator('.predict[data-q="q2"]')});
      assert.equal(await deferred.count(), 1);
      assert(!await deferred.locator('.predict').isVisible());
      await deferred.locator('summary').click();
      assert(await deferred.locator('.predict').isVisible());
      assert(await deferred.locator('[data-fig="cutoff-guest"]').isVisible());
    }
    await go(path + '#project-review');
    await box.waitFor();
    assert.match(await status('practice').innerText(), new RegExp('из ' + required + ' обязательных'));
    const notReadied = await profile();
    assert.equal(notReadied.projects[key+'/prepared']?.checked, undefined);
    await page.evaluate(key => {
      const progress = window.DSC.Progress;
      const lesson = window.DSC.lessonEntry(key).ls;
      for (const task of lesson.tasks.filter(task => task.level !== 'star')) {
        const id = key + '/' + task.id;
        progress.updateTask(id, {solved: progress.state.t});
      }
    }, key);
    await page.reload();
    assert.match(await status('practice').innerText(), new RegExp(required + ' из ' + required + ' обязательных'));
    assert.match(await status('files').innerText(), /ещё не отмечена/);
    assert.match(await status('selfcheck').innerText(), /0 из 2/);
    assert.match(await status('review').innerText(), /Нет данных о ревью/);
    assert.equal(await check('review').isVisible(), false);
    const download = box.locator('a[href="../notebooks/'+template+'"][download]');
    templates.push(await download.evaluate(a => a.href));
    await shot(lesson + '-before');

    await go('stats.html');
    assert.match(await forecast.innerText(), /подготовка блокнота.*самопроверка \(2 из 2/);
    assert.equal(await forecast.locator('a').getAttribute('href'), path + '#project-review');
    await forecast.locator('a').click();
    await check('prepared').check();
    await check('run').check();
    assert.match(await status('files').innerText(), /Файлы подготовлены/);
    assert.match(await status('selfcheck').innerText(), /1 из 2/);
    await go('stats.html');
    assert.match(await forecast.innerText(), /самопроверка \(1 из 2/);
    assert.doesNotMatch(await forecast.innerText(), /подготовка блокнота/);
    await forecast.locator('a').click();
    await check('conclusions').check();
    const pendingReview = await profile();
    assert(!pendingReview.tasks[key+'/'+starred]?.solved);
    await page.reload();
    assert.match(await status('selfcheck').innerText(), /выполнена/);
    assert.match(await status('review').innerText(), /Нет данных о ревью/);
    await shot(lesson);
    await go('index.html#stage-iii');
    assert.match(await stageStatus.innerText(), first ? /ещё в работе/ : /завершён/);
    const stageProject = stage.locator('[data-stage-project="'+key+'"]');
    assert.match(await stageProject.innerText(), /Практика проекта[\s\S]*Файлы подготовлены[\s\S]*Самопроверка выполнена[\s\S]*Нет данных о ревью/);
    await stageProject.locator('a').click();
    await box.locator('details summary').click();
    await check('review').check();
    await page.reload();
    assert.match(await status('review').innerText(), /Отмечено подтверждение коллеги/);
    assert.deepEqual(solved(await profile()), solved(pendingReview));
    await go('stats.html');
    assert.equal(await forecast.isVisible(), false);

    await go(path + '#task-' + transferTask);
    const task = page.locator('#task-' + transferTask);
    assert.equal(await task.getAttribute('data-next-section'), 'после-проекта');
    await task.locator('a[href="#после-проекта"]').click();
    await transfer.waitFor();
    assert.equal(await page.locator('.sec-pager a.next').getAttribute('href'), '#recap');
    assert(await transfer.evaluate(heading => {
      const after = Node.DOCUMENT_POSITION_FOLLOWING;
      return (document.getElementById('practice').compareDocumentPosition(heading) & after) &&
        (heading.compareDocumentPosition(document.getElementById('recap')) & after);
    }));
    const article = page.locator('article.theory').filter({has: transfer});
    const details = article.locator('details');
    assert.equal(await details.count(), first ? 1 : 2);
    for (const block of await details.all()) {
      assert.equal(await block.evaluate(element => element.open), false);
    }
    if (first) {
      assert(!await article.locator('[data-fig="city-rule"]').isVisible());
      await details.locator('summary').click();
      assert(await article.locator('[data-fig="city-rule"]').isVisible());
    } else {
      for (const file of ['audio_pilot.csv', 'audio_queue.csv']) {
        const link = article.locator('a[href="../data/'+file+'"]');
        const response = await page.request.get(await link.evaluate(a => a.href));
        assert.equal(response.status(), 200);
        assert.match((await response.text()).split('\n')[0], /^listener_id,/);
      }
    }
    await go('index.html');
    assert.equal(await resume.getAttribute('href'), path + '#после-проекта');
    first = false;
  }

  await go('stats.html');
  const routeLeft = () => page.locator('#forecast').getAttribute('data-remaining');
  const whole = page.locator('[data-ch08-progress] [data-progress-total]');
  const wholeText = await whole.innerText();
  const totalTiles = await page.locator('#tiles').innerText();
  await toggle(true);
  const onMain = Number(await routeLeft());
  assert.match(await page.locator('[data-ch08-progress] [data-progress-route]').innerText(), /Основной путь.*из 7 уроков.*из 54/);
  await toggle(false);
  assert(Number(await routeLeft()) > onMain);
  assert.match(await page.locator('[data-ch08-progress] [data-progress-route]').innerText(), /Полный путь.*из 11 уроков.*из 83/);
  assert.equal(await whole.innerText(), wholeText);
  assert.equal(await page.locator('#tiles').innerText(), totalTiles);

  await page.setViewportSize({width:390,height:844});
  for (const [path, name] of [
    ['index.html#stage-iii', 'stage-mobile'], ['index.html#specializations', 'specializations-mobile'],
    ['ch08/06-project.html#project-review', '06-project-mobile'],
    ['ch08/07-final-project.html#project-review', '07-final-project-mobile'],
    ['ch08/07-final-project.html#после-проекта', 'transfer-mobile'],
    ['ch08/test.html', null], ['stats.html', null]
  ]) {
    await go(path);
    if (path.endsWith('#specializations')) {
      for (const summary of await specializations.locator('summary').all()) await summary.click();
    }
    if (path.endsWith('#после-проекта')) {
      const article = page.locator('article.theory').filter({has: page.locator('#после-проекта')});
      for (const summary of await article.locator('summary').all()) await summary.click();
    }
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), path);
    if (name) await shot(name);
  }
  await page.setViewportSize({width:1200,height:840});
  await go('index.html#stage-iii');
  await stage.scrollIntoViewIfNeeded();
  await shot('stage');
  console.log('Два проекта. Практика, файлы, самопроверка, добровольный отзыв, прогноз, итог этапа и ширина 390 px.');
  for (const url of templates) {
    const notebook = await page.request.get(url);
    assert.equal(notebook.status(), 200, url);
    assert.equal((await notebook.json()).nbformat, 4, url);
  }
  if (!process.env.SKIP_CARDS) await require('./cards.cjs')({page,go,profile});
};
