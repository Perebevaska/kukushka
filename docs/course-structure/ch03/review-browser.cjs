// Из корня репозитория. Доступны только файлы site/, профиль временный.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve('site');
const origin = 'http://localhost';
const mime = { '.css': 'text/css', '.js': 'application/javascript', '.mjs': 'application/javascript',
  '.html': 'text/html; charset=utf-8', '.wasm': 'application/wasm', '.json': 'application/json' };

(async () => {
  const browser = await chromium.launch({headless:true});
  try {
    const page = await browser.newPage({serviceWorkers:'block'});
    await page.route('**/*', route => {
      const url = new URL(route.request().url());
      const file = path.resolve(root,'.'+decodeURIComponent(url.pathname));
      if (url.origin !== origin || !file.startsWith(root+'/') || !fs.existsSync(file) || !fs.statSync(file).isFile())
        return route.fulfill({status:404,body:''});
      return route.fulfill({path:file,contentType:mime[path.extname(file)]});
    });
    const go = (lesson, section) => page.goto(origin+'/ch03/'+lesson+'.html#'+encodeURIComponent(section));
    const status = () => page.locator('[data-project-status="selfcheck"]').innerText();
    const next = page.locator('.sec-pager a.next');
    console.log('Chromium',browser.version());
    await go('09-project','сдайте-проект-блокнотом');
    const fields = page.locator('#project-review [data-project-check]:visible');
    assert.equal(await fields.count(),3);
    const sequence = [await status()];
    for (const field of await fields.all()) {
      await field.check();
      sequence.push(await status());
    }
    assert.match(sequence[2], /1 из 2/);
    assert.match(sequence[3], /Самопроверка выполнена/);
    console.log('prepared, run, coverage', sequence);
    assert.match(await page.locator('[data-project-status="review"]').innerText(),/Нет данных/);
    const pathTaken = [];
    for (let i=0;i<12;i++) {
      const section = await page.locator('.lnav a[aria-current="step"]').getAttribute('data-pg');
      pathTaken.push(section);
      if (section==='recap') break;
      await next.click();
    }
    console.log(pathTaken.join(' → '));
    assert.deepEqual(pathTaken, ['сдайте-проект-блокнотом','task-clean','task-quality','task-age',
      'task-guests','task-sources','task-age-money','task-home','task-report','после-проекта','recap']);
    await go('03-types','текст-дата-to_datetime');
    const q = page.locator('.predict[data-q="q3"]');
    const answer = () => page.evaluate(() => JSON.parse(localStorage.getItem('dsc.v2.state')).quiz['ch03/03-types#q3']);
    const wrong = '2001-12-03 2001-12-03', right = '2001-03-12 2001-12-03';
    assert.equal(await q.locator('.predict-why').isVisible(),false);
    await q.getByRole('button',{name:wrong}).click();
    assert.equal(await q.locator('.predict-why').isVisible(),true);
    assert.equal(await q.locator('.right').innerText(),right);
    assert.equal(await q.locator('.popt:disabled').count(),3);
    const initial = await answer();
    assert.equal(initial.ok,false);
    await q.getByRole('button',{name:'Запустить и проверить'}).click();
    await q.locator('.out').getByText(right,{exact:false}).first().waitFor({timeout:40000});
    console.log(await q.locator('.predict-res').innerText(),await q.locator('.out').innerText());
    await page.reload();
    assert.equal(await q.locator('.picked').innerText(),wrong);
    assert.deepEqual(await answer(),initial);
    console.log('q3 после перезагрузки', initial.a,initial.ok);
    // У предыдущего проекта свои поля готовности. Оба проекта используют lesson.js.
    await page.goto(origin+'/ch02/09-project.html#project-review');
    const report = page.locator('[data-autumn-check="report"]');
    assert.equal(await report.isChecked(),false);
    await report.check();
    await page.reload();
    assert(await report.isChecked());
    await page.goto(origin+'/ch01/01-start.html#recap');
    await page.locator('#notes-text').fill('Вернуться к практике');
    await page.waitForFunction(()=>document.querySelector('#notes-state').textContent==='Сохранено');
    await page.reload();
    assert.equal(await page.locator('#notes-text').inputValue(),'Вернуться к практике');
    await go('09-project','project-review');
    assert.match(await status(),/Самопроверка выполнена/);
    assert.match(await page.locator('[data-project-status="review"]').innerText(),/Нет данных/);
    console.log('Заметка в главе 1 и независимые отметки проектов в главах 2 и 3 сохранены');
  } finally { await browser.close(); }
})().catch(err=>{console.error(err); process.exitCode=1;});
