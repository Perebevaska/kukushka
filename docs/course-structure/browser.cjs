// Из корня проекта с установленными Playwright и локальным Chromium Headless Shell. Доступ только к статическим файлам site/.
const {chromium} = require('playwright');
const http = require('node:http'), fs = require('node:fs'), path = require('node:path');
const assert = require('node:assert/strict');
const base = path.resolve(process.env.DS_SITE||'site');
const types = {'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript',
  '.css':'text/css','.json':'application/json','.wasm':'application/wasm','.svg':'image/svg+xml'};
const server = http.createServer((req,res) => {
  const f = path.resolve(base, '.' + new URL(req.url,'http://localhost').pathname);
  if (!f.startsWith(base+'/') || !fs.existsSync(f) || !fs.statSync(f).isFile()) {
    res.writeHead(404); res.end(); return;
  }
  res.setHeader('content-type',types[path.extname(f)] || 'application/octet-stream');
  fs.createReadStream(f).pipe(res);
});
server.listen(0,'127.0.0.1',async () => {
  let browser;
  try {
    browser = await chromium.launch({headless:true});
    console.log('Chromium Playwright', browser.version());
    const page = await browser.newPage({viewport:{width:1200,height:840}});
    page.setDefaultTimeout(12000);
    const url = 'http://127.0.0.1:'+server.address().port+'/';
    const errors = [];
    page.on('pageerror',e=>errors.push(String(e)));
    const go = file => page.goto(url+file);
    const text = sel => page.locator(sel).innerText();
    const profile = () => page.evaluate(()=>JSON.parse(localStorage.getItem('dsc.v2.state')));
    const shot = async label => {
      if (process.env.SHOTS) await page.screenshot({path:path.join(process.env.SHOTS,label+'.png')});
    };
    const chapter=process.argv[2];
    assert.match(chapter,/^ch\d\d$/);
    const rows=JSON.parse(fs.readFileSync(path.join(__dirname,chapter,'before.json'),'utf8'));
    const open=async lesson=>{
      const response=await go(chapter+'/'+lesson+'.html'+(['index','test'].includes(lesson)?'':'#recap'));
      assert.equal(response.status(),200);
      await page.locator('main').waitFor();
    };
    const firstKey=chapter+'/'+rows[0].lesson;
    const project=chapter==='ch10'?rows.find(row=>row.lesson==='05-project'):rows.at(-2);
    const projectKey=chapter+'/'+project.lesson;
    const taskKey=firstKey+'/'+rows[0].tasks[0];
    const draftKey=projectKey+'/'+project.tasks[0];
    const t='2026-01-01T10:00:00Z';
    await open('index');
    const toggle=async checked=>{
      const cb=page.locator('[data-core-only]').first();
      if(!(await cb.isVisible()))await page.locator('.lnav .lnav-switch').click();
      await cb.setChecked(checked);
    };
    for(const mode of [true,false]){
      await toggle(mode);
      if(chapter==='ch04' && !process.env.SAVE_PROFILE){
        await page.waitForFunction(n=>document.querySelector('[data-chp="ch04"]').textContent===n,mode?'12':'14');
      }
      await shot(mode?'core':'full');
    }
    await open(rows[0].lesson);
    await toggle(true);
    await toggle(false);
    const old=process.env.OLD_PROFILE?JSON.parse(fs.readFileSync(process.env.OLD_PROFILE,'utf8')):await profile();
    old.tasks[taskKey]={t,solved:t,help:1,hints:1,code:'# освоено'};
    old.tasks[draftKey]={t,code:'# вернуться к сверке'};
    old.notes[firstKey]={text:'Вернуться к исходным данным',t};
    old.last={lesson:projectKey,anchor:'task-'+project.tasks[0],t};
    old.exam[chapter+'/test']={n:1,t,done:false};
    const quizKey=await page.evaluate(ch=>window.DSC.testQuestionKey(ch+'/test','c1',1),chapter);
    old.quiz[quizKey]={t,ok:false,a:0};
    await go('index.html');
    await page.evaluate(state=>localStorage.setItem('dsc.v2.state',JSON.stringify(state)),old);
    await page.reload();
    assert.equal(await page.locator('#resume-link').getAttribute('href'),projectKey+'.html#task-'+project.tasks[0]);
    await page.locator('#resume-link').click();
    await page.locator('#task-'+project.tasks[0]+' .CodeMirror').first().waitFor({state:'attached'});
    const restored=await profile();
    assert.equal(restored.tasks[taskKey].solved,t);
    assert.equal(restored.tasks[taskKey].hints,1);
    assert.equal(restored.tasks[draftKey].code,'# вернуться к сверке');
    assert.equal(restored.quiz[quizKey].a,0);
    assert.equal(restored.notes[firstKey].text,'Вернуться к исходным данным');
    console.log('Прежний профиль, решённая задача, подсказка, черновик, продолжение, заметка и тест');
    if(process.env.SAVE_PROFILE){
      fs.writeFileSync(process.env.SAVE_PROFILE,JSON.stringify(restored));
      return;
    }
    if(chapter==='ch15'){
      await require('./ch15/routes.cjs')({page,rows,open,go,profile,toggle,shot});
    }
    if(chapter==='ch14'){
      await require('./ch14/routes.cjs')({page,rows,open,go,profile,toggle,shot});
    }
    if(chapter==='ch13'){
      await require('./ch13/routes.cjs')({page,rows,open,go,profile,toggle,shot});
    }
    if(chapter==='ch12'){
      await require('./ch12/routes.cjs')({page,rows,open,go,profile,toggle,shot});
    }
    if(chapter==='ch11'){
      await require('./ch11/routes.cjs')({page,rows,open,go,profile,toggle,shot});
    }
    if(chapter==='ch10'){
      await require('./ch10/routes.cjs')({page,rows,open,go,profile,toggle,shot});
    }
    if(chapter==='ch09'){
      await require('./ch09/routes.cjs')({page,rows,open,go,profile,toggle,shot});
    }
    if(chapter==='ch08'){
      await require('./ch08/routes.cjs')({page,rows,open,go,profile,toggle,shot});
    }
    if(chapter==='ch07'){
      await require('./ch07/routes.cjs')({page,rows,open,go,profile,toggle,shot});
    }
    if(chapter==='ch06'){
      await require('./ch06/routes.cjs')({page,rows,open,go,profile,toggle,shot});
    }
    if(chapter==='ch05'){
      await require('./ch05/routes.cjs')({page,rows,open,go,profile,toggle,shot});
    }
    if(chapter==='ch04'){
      await require('./ch04/routes.cjs')({page,rows,open,go,profile,toggle,shot});
    }
    if(chapter==='ch03'){
      await go(projectKey+'.html#project-review');
      const box=page.locator('#project-review');
      await box.waitFor();
      const reviews=box.locator('[data-project-status="review"]');
      assert.match(await reviews.innerText(),/Нет данных о ревью/);
      const fields=box.locator('[data-project-check]:visible');
      assert.equal(await fields.count(),3);
      for(const field of await fields.all())await field.check();
      await page.reload();
      assert.match(await text('[data-project-status="selfcheck"]'),/Самопроверка выполнена/);
      assert.match(await reviews.innerText(),/Нет данных о ревью/);
      assert.equal((await profile()).tasks[draftKey].solved,undefined);
      assert.equal((await profile()).tasks[taskKey].solved,t);
      await shot('project');
      assert.equal(await page.locator('.sec-pager a.next').getAttribute('href'),'#task-clean');
      await go(projectKey+'.html#task-home');
      await page.locator('#task-home a[href="#после-проекта"]').click();
      await page.locator('#после-проекта').waitFor();
      const mode=page.locator('.lnav-one');
      await mode.click();
      assert(await page.locator('#task-report').isVisible());
      assert(await page.evaluate(()=>!!(document.querySelector('#task-report')
        .compareDocumentPosition(document.querySelector('#после-проекта')) & Node.DOCUMENT_POSITION_FOLLOWING)));
      await mode.click();
      const link=page.locator('a[href="../data/marketplace_events.csv"]');
      await link.waitFor();
      const data=await page.request.get(await link.evaluate(a=>a.href));
      assert.equal(data.status(),200);
      assert.equal((await data.text()).trim().split('\n').length,4);
      const check=page.locator('details').filter({has:page.getByText('Проверить после своей попытки',{exact:true})});
      assert.equal(await check.locator('table').isVisible(),false);
      await check.locator('summary').click();
      assert.equal(await check.locator('table').isVisible(),true);
      console.log('Разделены практика, самопроверка и отзыв. Файл маркетплейса и закрытая самопроверка доступны');
    }
    await page.evaluate(()=>localStorage.clear());
    await page.reload();
    await open('index');
    await shot('index');
    const first=rows[0].lesson;
    for(const {lesson,pager} of rows){
      await open(lesson);
      const links=await page.locator('nav.pager a:visible').evaluateAll(nodes=>nodes.map(a=>a.getAttribute('href')));
      assert.deepEqual(links,pager,lesson);
      if(lesson===first){
        await page.locator('#notes-text').fill('Вернуться к исходным данным');
        await page.waitForFunction(()=>document.querySelector('#notes-state').textContent==='Сохранено');
      }
    }
    console.log('Переходы',rows.length);
    const summary=page.locator('.test-questions summary');
    if(['ch06','ch07','ch08','ch09','ch10','ch11','ch12','ch13','ch14','ch15'].includes(chapter)) {
      assert.equal(await page.locator('.test-questions').evaluate(node=>node.open),false);
      assert.equal(await page.locator('.quiz-c .qopt:visible').count(),0);
    }
    if(await summary.count())await summary.click();
    const questions=page.locator('.quiz-c');
    const n=rows.at(-1).questions.length;
    assert.equal(await questions.count(),n);
    for(const q of await questions.all()){
      const target=chapter==='ch03'&&await q.getAttribute('data-lesson')==='04-duplicates';
      await (target?q.locator('.qopt').filter({hasText:'регистр и пробел'}):q.locator('.qopt').first()).click();
    }
    assert.equal(await page.locator('.quiz-c[data-answered]').count(),n);
    const errorsByLesson=await page.locator('.quiz-c[data-answered=fail]').evaluateAll(nodes=>nodes.map(q=>q.dataset.lesson));
    if(chapter==='ch03')assert(errorsByLesson.includes('04-duplicates'));
    for(const id of new Set(errorsByLesson)){
      assert(await page.locator('#test-result a[href="'+id+'.html"]').count(),id);
    }
    console.log('Вопросы',n,'ссылки на повторение',new Set(errorsByLesson).size);
    if(chapter==='ch15'){
      await go(projectKey+'.html#этап-1-договориться-о-решении');
      await page.locator('[data-project-check="stage-1"]').check();
      assert((await profile()).projects[projectKey+'/stage-1'].checked);
    }
    await go('index.html');
    const [download]=await Promise.all([page.waitForEvent('download'),page.locator('#export-btn').click()]);
    const backup=await download.path();
    const snapshot=await profile();
    await page.evaluate(()=>localStorage.clear());
    await page.reload();
    page.on('dialog',d=>d.accept());
    await page.locator('#import-file').setInputFiles(backup);
    await page.waitForFunction(()=>Object.keys(window.DSC.Progress.state.notes).length);
    assert.deepEqual((await profile()).quiz,snapshot.quiz);
    if(chapter==='ch15')assert.deepEqual((await profile()).projects,snapshot.projects);
    await open(first);
    assert.equal(await page.locator('#notes-text').inputValue(),'Вернуться к исходным данным');
    await open('test');
    assert.equal(await page.locator('.quiz-c .picked').count(),n);
    await page.setViewportSize({width:390,height:844});
    for(const lesson of ['index',first,project.lesson,'test']){
      await open(lesson);
      await page.waitForTimeout(200);
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),lesson);
      if(lesson==='index')await shot('mobile');
    }
    if(chapter==='ch03' && process.env.CHECK_CARDS){
      const rows=fs.readFileSync(path.join(__dirname,chapter,'student','attempts.jsonl'),'utf8').trim().split('\n').map(JSON.parse);
      for(const [id,col,dtype] of [['drinks','drink','category'],['flag-qty','suspicious','boolean']]){
        const sample=rows.find(a=>a.id===id&&a.passed);
        await go(chapter+'/'+sample.name+'.html#task-'+id);
        const card=page.locator('#task-'+id);
        const submit=async(code,verdict)=>{
          await card.locator('.CodeMirror').evaluate((node,code)=>node.CodeMirror.setValue(code),code);
          await card.getByRole('button',{name:'Проверить',exact:true}).click();
          await card.locator('.verdict.'+verdict).waitFor({timeout:60000});
        };
        await submit(sample.answer+'\npos=pos.drop(columns="qty")','fail');
        await submit(sample.answer+'\npos["'+col+'"]=pos["'+col+'"].astype("'+dtype+'")\npos=pos.iloc[::-1]','ok');
        console.log(id, 'потеря количества отклонена, перестановка с типом '+dtype+' принята');
      }
    }
    assert.deepEqual(errors,[]);
    console.log('Экспорт и восстановление заметки и ответов, ширина 390 px, ошибок страницы нет');
  } finally { await browser?.close(); server.close(); }
});
